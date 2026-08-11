# 架构说明

本文档服务面试讲解与后续演进，对应代码以 `app/` 为准。

## 1. 系统上下文

```mermaid
flowchart LR
  User[User_Browser]
  API[KB_RAG_API]
  EmbAPI[Embedding_Provider]
  ChatAPI[Chat_Provider]
  Disk[Local_Uploads]
  DB[(SQLite)]

  User -->|HTTPS_JSON| API
  API --> EmbAPI
  API --> ChatAPI
  API --> Disk
  API --> DB
```

调用方通过同域前端或 OpenAPI 使用本服务。向量与对话走 OpenAI 兼容 HTTP API（默认 SiliconFlow），文件落本地磁盘，元数据与向量存在 SQLite。

## 2. 分层与依赖方向

```mermaid
flowchart TB
  subgraph presentation [Presentation]
    Routers[api_v1_routers]
    Deps[api_deps]
  end
  subgraph application [Application]
    Services[services]
  end
  subgraph domain_layer [Domain]
    Ports[ports_Protocol]
    Chunking[chunking]
    Answering[answering]
    Exceptions[exceptions]
  end
  subgraph infra [Infrastructure]
    Models[SQLAlchemy_models]
    EmbedImpl[openai_embedding]
    ChatImpl[openai_chat]
    VectorImpl[sqlite_vector_store]
    StorageImpl[local_storage]
  end

  Routers --> Deps --> Services
  Services --> Ports
  Services --> Chunking
  Services --> Answering
  Services --> Models
  EmbedImpl -.implements.-> Ports
  ChatImpl -.implements.-> Ports
  VectorImpl -.implements.-> Ports
  StorageImpl -.implements.-> Ports
  Deps --> EmbedImpl
  Deps --> ChatImpl
  Deps --> VectorImpl
  Deps --> StorageImpl
```

**原则：** 领域层只声明 Port（`EmbeddingClient`、`ChatClient`、`VectorStore`、`FileStorage`、`TextExtractor`），基础设施实现这些接口；服务编排用例。测试里用 Fake 替换真实 HTTP，因此 CI / 本地 pytest 不依赖外网与付费 key。

## 3. 文档处理状态机

```mermaid
stateDiagram-v2
  [*] --> uploaded
  uploaded --> parsing: process_start
  parsing --> chunking: text_ok
  chunking --> embedding: chunks_ok
  embedding --> ready: vectors_ok
  parsing --> failed: error
  chunking --> failed: error
  embedding --> failed: error
  failed --> uploaded: retry
  ready --> uploaded: retry
```

实现位置：`DocumentProcessingService.process`。失败时写入 `error_message`。  
`retry` 目前把状态打回 `uploaded`；**删除旧 chunk/向量发生在后续 process 的 chunking 阶段**，因此存在短暂窗口旧内容仍可能被检索（见 `docs/senior-review.md` C1/C2）。演进：reset 同事务清理，或读路径强制 `status==ready`。

上传接口立即返回 `202`，真正流水线挂在 FastAPI `BackgroundTasks`——进程内异步，适合演示；多 worker / 重启会丢任务，演进见第 6 节。

## 4. 问答数据流（RAG）

```mermaid
sequenceDiagram
  participant C as Client
  participant Chat as ChatService
  participant Ret as RetrievalService
  participant Emb as EmbeddingClient
  participant Vec as VectorStore
  participant LLM as ChatClient

  C->>Chat: ask(question)
  Chat->>Ret: search(query)
  Ret->>Emb: embed(query)
  Ret->>Vec: search(kb_id, vector, top_k)
  Ret-->>Chat: RetrievedChunk_list
  alt no_hits
    Chat-->>C: NO_CONTENT_ANSWER_no_LLM
  else has_hits
    Chat->>Chat: build_user_prompt_with_budget
    Chat->>LLM: complete(system, user)
    Chat-->>C: answer_plus_citations_used
  end
```

要点：

1. **无命中不调 LLM**：空知识库或分数全被 `search_min_score` 滤掉时，直接返回固定拒答文案，避免幻觉与浪费。
2. **上下文预算**：`build_user_prompt` 按 `chat_max_context_chars` 截断；返回的 `citations` 必须是真正塞进 prompt 的 `used` 列表，保证编号可核对。
3. **温度偏低**：默认 `chat_temperature=0.2`，偏向忠实于资料而非创意发挥。

## 5. 权限与错误模型

- 所有知识库 / 文档 / 检索 / 问答操作都校验 `owner_id`。
- 资源不存在 **或** 非所有者：统一 `404 NotFoundError`，避免用 403 泄露「这个 id 存在但你无权」。
- 领域异常经 `main.py` 映射：`404 / 403 / 422 / 502`；外部模型失败归 `ExternalServiceError` → 502。

## 6. 演进路径（面试常问）

| 组件 | 当前 | 替换方式 |
|------|------|----------|
| 向量库 | `SqliteVectorStore` | 新实现 `PgvectorStore` 满足 `VectorStore`，改 `deps` 装配 |
| 任务队列 | `BackgroundTasks` | 入队 document_id，Worker 调同一 `DocumentProcessingService` |
| 对象存储 | 本地 `uploads/` | S3 兼容实现 `FileStorage` |
| 鉴权 | 单机 JWT | 可加 refresh token / OAuth；密码哈希已独立 |

## 7. 与测试的对应关系

- 切分：`tests/test_chunking.py`、`tests/test_answering.py`（含预算与「不能只返回第一条」）
- 鉴权与越权：`tests/test_auth.py`、`tests/test_knowledge_bases.py`、`tests/test_documents.py`
- 检索：`tests/test_search.py`
- 问答：`tests/test_chat.py`（含 `fake_chat.call_count == 0` 断言）
