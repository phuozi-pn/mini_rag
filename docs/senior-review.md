# 资深视角：项目评估与深挖清单

> 评审标准：实习可讲清 / 真实可用 / 12 个月成长空间  
> 结论先行：**工程意识强于多数同龄作品，但一致性与可靠性尚未闭环；优先还 P0 债，不要再堆框架。**

---

## 1. 总评（资深口径）

**强在哪里（真·加分，不是装饰）：**

- 实用分层 + `Protocol` 端口，而不是一锅路由写完  
- JWT + Argon2；资源级鉴权且非 owner **统一 404**（防枚举）  
- 文档状态机意识；无命中 **跳过 LLM**；`citations` 对齐真实注入片段  
- Fake Embedding/Chat + pytest 覆盖越权与「不调模型」——证明你懂可测性  

**弱在哪里（一追问就露馅）：**

- 状态机**没有真正约束读路径**（非 ready / retry 窗口仍可能被检索）  
- 流水线**多次 commit + 外部 IO 夹中间** → 失败半成品  
- `BackgroundTasks` 无持久化、无租约、无恢复  
- 向量检索 O(N) 全表加载；同步阻塞外部调用  
- 开放注册 + 服务端付费 Key → 滥用与费用面  
- 部分文档话术若写成「retry 已先删向量」会与代码不一致——**以代码为准**  

**定位：** 实习面试桌 **中上**；真多人使用 **中下**；成长潜力 **高**（前提是啃一致性与评测，而不是微服务长文）。

诚实表述建议：  
> 「应用服务 + Ports 的实用分层，不是完整 DDD；SQLite 向量与 BackgroundTasks 是刻意 MVP，已知检索面与任务可靠性债，演进是 Worker + 发布面约束。」

---

## 2. 完善优先级总表

| ID | 级 | 问题 | 深挖应搞透的概念 | 建议改动 | 体量 |
|----|----|------|------------------|----------|------|------|
| C1 | P0 | search/ask 不要求 `Document.status==READY` | 发布面 / 读不变量 | join 过滤 READY | 小 |
| C2 | P0 | retry 不删旧 chunk/向量，窗口期脏读 | 状态机约束两侧（写+读） | reset 同事务清理 | 小 |
| C3 | P0 | 流水线阶段 commit，失败半成品 | 事务边界、外部 IO 不进半截事务 | 可见版本切换或失败回干净态 | 中 |
| C4 | P0 | 开放注册可刷付费 API | 信任边界、配额 | 限流/关注册/日配额 | 小 |
| C5 | P0 | 本地路径未 jail | 路径规范化 | resolve + 前缀校验 | 小 |
| R1 | P1 | BackgroundTasks 丢任务/卡死 | at-least-once、lease、幂等 | Worker+队列或启动对账 | 中 |
| R2 | P1 | 向量全表 JSON+NumPy | ANN、复杂度 | 缓存矩阵或 pgvector | 小→中 |
| R3 | P1 | 每次新建 httpx；依赖声明 httpx2 vs import httpx | 连接池、依赖即真相 | 复用 client；对齐依赖 | 小 |
| R4 | P1 | 删文档跨存储补偿弱 | 对账、最佳努力删除 | 显式删向量+文件 | 小 |
| R5 | P1 | `/health` 假健康 | liveness/readiness | DB probe | 小 |
| Q1 | P2 | 切分 strip 破坏 overlap；测试未覆盖 | chunking 对召回 | 段落优先；补单测 | 中 |
| Q2 | P2 | 间接 prompt injection | 数据无指令权 | delimiter+角色；引用校验 | 小→中 |
| Q3 | P2 | 无 RAG 评测 | hit@k、金标集 | 20 条问答回归 | 中 |
| Q4 | P2 | 换 embedding 模型后旧向量混用 | 模型版本 | search 按 model 过滤 | 小 |
| F1 | P3 | KB 无删除/分页/审计 | 数据生命周期 | DELETE KB | 小 |
| F2 | P3 | 无 Alembic | 迁移纪律 | 可后置 | 中 |
| F3 | P3 | 文档多过还债 | 信号在代码 | 先改 P0 再改话术 | — |

---

## 3. 深挖专题（按职业 ROI 排序）

### 深挖 #1：发布面与状态不变量（先做）

**要理解透：**  
状态字段若只影响 UI、不影响 search/ask，就不是状态机，只是标签。正确不变量：

> 用户可检索集合 ⊆ status==READY 的文档产生的向量。

**对着看：**  
`retrieval_service.py`（缺过滤）· `document_service.reset_for_retry` · `document_processing_service`（删除时机）

**动手：** C1+C2 + 测试「retry 后立即 search 不得命中旧内容」。

**L5 前瞻：** 版本化索引（processing 写旁路，ready 原子切换）。

---

### 深挖 #2：事务边界 × 外部 IO

**要理解透：**  
本地 DB commit 与付费 HTTP 不能交织成「半截成功」。模式：

1. 准备（本地可回滚）  
2. 调外部（可能失败、可能成功但本地未确认）  
3. 确认可见（幂等）  

**对着看：** `_set_status` 的多次 commit；embedding 夹在中间。

**动手：** 失败后保证「FAILED 且不可被检索」；`chunk_count` 与真实行一致。

**L5：** Outbox、saga、idempotency key。

---

### 深挖 #3：任务可靠性（你的「微服务第一步」）

**要理解透：** at-least-once、幂等 consumer、visibility timeout、死信。

**不要：** 先拆 Auth/Chat 多仓库。

**动手：** API 入队 `document_id`；Worker 调现有 `process`；Compose 三容器。

---

### 深挖 #4：RAG 质量闭环

**要理解透：** chunk / top_k / min_score 是旋钮；没有金标集就无法知道改动变好还是变差。

**动手：** 20 条「问题 → 应命中的句」；算 hit@k；固定 `samples/fastapi_notes.txt`。

**L5：** rerank、混合检索、忠实度抽检。

---

### 深挖 #5：AI 后端安全与成本面

**要理解透：** 认证≠鉴权≠预算；prompt injection；路径 jail；公网演示 = 暴露 Key。

**动手：** 限流/配额；storage jail；资料区「无指令权」prompt 加固。

---

## 4. 明确不要打磨（此阶段）

- 拆微服务 / 再写微服务长文  
- LangChain 重写（你已有 Port，重写掉优势）  
- React 重做前端  
- K8s / 服务网格  
- 自研向量库、训练大模型  

---

## 5. 建议的完善路线（6 周内）

| 周 | 动作 | 验收 |
|----|------|------|
| W1 | C1+C2+测试；修正任何与代码不符的文档表述 | retry 窗口 search 为空或仅 READY |
| W2 | C3 失败态干净；C5 路径 jail；C4 基础限流或关开放注册开关 | FAILED 不可检索 |
| W3 | R3 依赖与 httpx 复用；R5 readiness；R4 显式删向量 | compose 健康检查真探 DB |
| W4–5 | R1 Worker 原型 **或** R2 pgvector（二选一） | 能演示重启不丢任务 **或** 检索不再全表扫 |
| W6 | Q3 评测集 20 条；模拟面试专攻一致性追问 | 能讲清不变量与演进 |

---

## 6. 面试时怎么讲短板（加分话术）

> 「最大技术债是检索发布面与流水线事务边界：retry 和中间 commit 会让非 ready 数据仍可能被搜到。我会先在读路径强制 READY、在 reset 时同步清理索引，再把 BackgroundTasks 换成带租约的 Worker。质量上缺金标 hit@k，下一步用固定问答集回归，而不是先上框架。」

这段比「打算上微服务」可信一个数量级。
