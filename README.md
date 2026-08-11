# KB RAG API

个人 / 团队知识库问答 API：JWT 鉴权、文档异步解析切分向量化、RAG 检索与**带引用**回答。配套同域简易前端，适合演示与面试讲解。

## 能力一览

- 注册 / 登录（JWT + Argon2 密码哈希）
- 知识库与文档 CRUD；上传后后台流水线：`uploaded → parsing → chunking → embedding → ready/failed`
- 语义检索（SQLite + cosine）与 `POST .../ask` 生成答案，返回 `citations`
- Ports & Adapters：`EmbeddingClient` / `ChatClient` / `VectorStore` 可替换、可单测
- `pytest` 覆盖鉴权、越权、切分、检索、以及「无上下文不调 LLM」等路径
- 前端：`http://127.0.0.1:8000/` ；OpenAPI：`/docs`

## 架构（简图）

```mermaid
flowchart TB
  UI[Frontend_or_OpenAPI]
  API[API_Routers]
  Svc[Services]
  Domain[Domain_Ports]
  Emb[Embedding_Adapter]
  Chat[Chat_Adapter]
  Vec[SqliteVectorStore]
  Store[LocalFileStorage]
  DB[(SQLite)]

  UI --> API --> Svc
  Svc --> Domain
  Domain --> Emb
  Domain --> Chat
  Domain --> Vec
  Domain --> Store
  Svc --> DB
  Vec --> DB
```

更细的状态机、权限与演进见 [docs/architecture.md](docs/architecture.md)。面试话术见 [docs/interview.md](docs/interview.md)。

## 刻意限制（会主动说清）

| 现状 | 原因 | 下一步 |
|------|------|--------|
| SQLite 存向量（JSON + NumPy） | MVP 零运维、接口已抽象 | 换成 pgvector，业务层不动 |
| `BackgroundTasks` 做文档处理 | 实现简单、演示够用 | 队列 + Worker（Celery / RQ） |
| 同域静态前端 | 求职演示够用 | 需要时可拆独立 SPA |

## 本地启动

需要 Python 3.10+ 与 [uv](https://github.com/astral-sh/uv)。

```powershell
cd kb-rag-api   # 本仓库目录
uv sync
copy .env.example .env
```

编辑 `.env`：

1. 生成并填写足够长的 `SECRET_KEY`：

```powershell
uv run python -c "import secrets; print(secrets.token_urlsafe(48))"
```

2. 填写 `EMBEDDING_API_KEY` 与 `CHAT_API_KEY`（例如 [SiliconFlow](https://cloud.siliconflow.cn/account/ak)，两行可用同一把 key）。

```powershell
uv run pytest
uv run fastapi dev app/main.py
```

浏览器打开：

- 前端：<http://127.0.0.1:8000/>
- API 文档：<http://127.0.0.1:8000/docs>

### 推荐演示路径（约 2 分钟）

逐步口令与旁白见 [docs/demo-script.md](docs/demo-script.md)。摘要：

1. 注册并登录  
2. 新建知识库  
3. 上传仓库内示例文档 [`samples/fastapi_notes.txt`](samples/fastapi_notes.txt)  
4. 等到文档状态变为 `ready`  
5. 提问：`FastAPI 的依赖注入怎么用？` → 应看到答案与 `citations`  
6. 再问：`明天北京天气怎么样？` → 应拒答或明确「根据现有资料无法回答」

## Docker 启动

先准备好 `.env`（至少含 `SECRET_KEY`、`EMBEDDING_API_KEY`、`CHAT_API_KEY`），然后：

```powershell
docker compose up --build
```

服务默认映射 <http://127.0.0.1:8000/> 。SQLite 与上传文件写入命名卷 `kb-data`（容器内 `/data`），详见 [`docker-compose.yml`](docker-compose.yml)。

## 项目结构

```text
app/
  api/           # 路由与依赖注入
  core/          # 配置、安全
  domain/        # 纯领域逻辑与 Port 接口
  infrastructure/# ORM、存储、embedding、LLM、向量库实现
  services/      # 用例编排
  schemas/       # Pydantic 入出参
frontend/        # 同域静态页
tests/           # pytest
samples/         # 演示用样例文档
docs/            # 架构与面试笔记
```

## 许可证

学习与作品集用途；第三方模型 API 费用与密钥请自行保管。
