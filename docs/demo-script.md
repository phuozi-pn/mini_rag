# 固定演示脚本（60–90 秒）

录屏或现场演示时按此顺序，避免临场翻车。

## 准备

1. `.env` 已填 `SECRET_KEY`、`EMBEDDING_API_KEY`、`CHAT_API_KEY`
2. 启动：`uv run fastapi dev app/main.py` 或 `docker compose up --build`
3. 打开 <http://127.0.0.1:8000/>

## 脚本

| 步 | 操作 | 期望画面 |
|----|------|----------|
| 1 | 注册新邮箱并登录 | 进入「我的知识库」 |
| 2 | 创建知识库，名称如「FastAPI笔记」 | 列表出现该库 |
| 3 | 进入知识库，上传 `samples/fastapi_notes.txt` | 状态从 uploaded/processing → **ready** |
| 4 | 提问：`FastAPI 的依赖注入怎么用？` | 有答案 + citations（含 filename / score） |
| 5 | 提问：`明天北京天气怎么样？` | 拒答或「根据现有资料无法回答」 |
| 6 | （可选）另开无痕窗口注册第二账号，尝试打开同一 kb id | 404 / 看不到该库 |

## 口头旁白（可选）

- 「上传后立刻 202，解析和向量化在后台跑。」
- 「答案带来源片段，不是裸调大模型。」
- 「没检索到就不调用 LLM，减少幻觉。」
