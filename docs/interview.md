# 面试话术（自用）

目标岗位：Python 后端 + AI 应用（RAG）。开场 30 秒 + 两条追问线。

Python 语言八股提纲见 [python-interview.md](./python-interview.md)。  
微服务概念（对照本单体如何演进）见 [microservices.md](./microservices.md)。  
**专属求职总计划**见 [career-plan.md](./career-plan.md)。  
**深度标准与前瞻跑道**见 [career-depth-map.md](./career-depth-map.md)。  
**资深评审与完善清单**见 [senior-review.md](./senior-review.md)。

## 30 秒开场

> 这是一个个人知识库问答 API。用户注册登录后创建知识库、上传 PDF/Markdown/文本；服务在后台做解析、切分、向量化；提问时先语义检索再生成答案，并返回引用来源。工程上用 FastAPI 分层和 Ports & Adapters，pytest 用 Fake Embedding/Chat，不依赖外网。刻意用 SQLite 存向量和 BackgroundTasks，换 pgvector 或队列时业务层不用重写。

## 后端线

### JWT 与密码

- 密码：`pwdlib` + Argon2，库里只存 hash  
- 登录发 JWT（`sub` = user id）；受保护路由 `OAuth2PasswordBearer`  
- `SECRET_KEY` 过短会告警；生产用 `secrets.token_urlsafe(48)`

### 分层与依赖注入

- Router 很薄 → Service 编排 → Domain Port → Infrastructure 实现  
- FastAPI `Depends` 组装；测试 `dependency_overrides` 换 Fake  
- 面试可指：`app/domain/ports.py` 与 `tests/conftest.py`

### 文档流水线与事务

- 上传 `202` + `BackgroundTasks`  
- 状态机：`uploaded → parsing → chunking → embedding → ready/failed`  
- 失败落 `error_message`；retry 当前只重置状态，**旧向量清理发生在 process 内**（已知债：窗口期可能脏读；演进应在 reset 同事务清理）  
- **主动讲短板：** BackgroundTasks 进程内、重启丢任务 → 下一步队列

### 权限与测试

- 非 owner 统一 404，防枚举  
- 用例覆盖：重复注册、短密码、越权读删、空库搜索、无命中不调 LLM  
- 数字：仓库内 **50+** pytest（以本地 `uv run pytest` 为准）

## AI / RAG 线

### 切分与检索

- `split_text`：chunk_size + overlap；纯函数易测  
- Embedding：批处理 + 429/5xx 重试  
- 向量：SQLite JSON + NumPy cosine；`search_min_score` 过滤噪声

### 生成与防幻觉

- 系统提示：只依据参考资料；找不到就拒答  
- **无检索命中 → 不调用 Chat API**（省钱 + 降幻觉）  
- 上下文预算：`build_user_prompt`；`citations` = 真正进 prompt 的片段  
- 温度 0.2，偏忠实

### 为什么不用 LangChain？

> 学习阶段要可控、可测。自己抽 Port，依赖倒置更清楚；框架适合以后加速，不是简历上的「唯一正确答案」。

### 为什么 SQLite 存向量？

> MVP 零运维，接口已是 `VectorStore`。上线量上来换成 pgvector，Service 几乎不动。

## 常见追问速答

| 问题 | 答法 |
|------|------|
| 并发上传？ | 现在 BackgroundTasks，同进程抢资源；要稳上队列 + 限流 |
| 多租户？ | 现按 user 隔离知识库；表级已有 owner_id |
| 检索质量怎么评？ | 现测管道正确性；质量需问答金标集与 hit@k，未做自动化评测 |
| 前端为什么这么简？ | 作品集重点在 API/RAG；同域静态页够演示 |

## 简历项目描述（可直接粘贴）

> 独立完成个人知识库问答 API（FastAPI）：JWT 鉴权与资源级权限控制；文档异步解析 / 切分 / 向量化流水线；基于 OpenAI 兼容接口的 RAG 检索与带引用生成；Ports & Adapters 便于替换向量库与模型；pytest 覆盖鉴权、越权、检索与「无上下文不调 LLM」等 50+ 用例；提供同域简易前端与 Docker Compose 一键启动。

英文版（可选）：

> Built a personal knowledge-base Q&A API with FastAPI: JWT auth, async document ingest (parse → chunk → embed), citation-backed RAG over an OpenAI-compatible provider, Ports & Adapters for swappable vector/LLM backends, 50+ pytest cases including tenancy checks and “skip LLM when no context”, plus a minimal same-origin UI and Docker Compose.
