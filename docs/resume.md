# 个人简历（实习投递稿）

> 使用说明：把剩余 `【】` 换成真实信息；删除本说明与「待补信息」后再导出 PDF。  
> 建议：一页纸 · 中文 · 投 **Python 后端 / AI 应用** 实习。  
> 配套口述：`docs/interview.md` · 语音平台：`project1/GPT-SoVITS-`

---

## 陶攀

**求职意向：** Python 后端开发实习生 / AI 应用开发实习生  

| | |
|---|---|
| 手机 | 18327766870 |
| 邮箱 | 【name@example.com】 |
| GitHub | 【https://github.com/你的用户名】（语音平台：https://github.com/phuozi-pn/GPT-SoVITS-） |
| 所在地 | 【城市】（可实习：【最早到岗月份】起，每周可【4/5】天） |

---

## 教育背景

**华中科技大学** · 【软件工程 / 请确认专业】 · 本科  
**2023.09 – 2027.06**（大三在读）  

- 主修：【数据结构 / 操作系统 / 计算机网络 / 数据库，挑 3～4 门】  
- 成绩：【GPA 或专业排名，没有可删】  

---

## 专业技能

- **语言：** Python（熟练）；了解 SQL；【Java/C++ 若课设用过可写「了解」】  
- **后端：** FastAPI、Pydantic、SQLAlchemy、JWT 鉴权、RESTful API；Redis 任务队列与 Worker  
- **工程：** pytest、Docker / Docker Compose、Git、uv；结构化日志与领域分层  
- **AI 应用：** RAG（切分、Embedding、向量检索、带引用生成）；语音克隆流水线编排（训练/合成 Job）；OpenAI 兼容 API  
- **AI 工程协作：** Cursor；项目宪章（Charter）与 Agent Skills / Rules；多 Agent 并行（探索 / 实现 / 评审）；人机协同验收  
- **前端与数据：** Vue 3 工作台；PostgreSQL / SQLite；云端 GPU 训练编排  
- **深度学习：** 了解 PyTorch（Dataset/DataLoader、训练循环、CNN）；有 MNIST 小模型训练与学习率对照实验；了解 scikit-learn 经典模型流程  

---

## 项目经历

### 1. GPT-SoVITS 语音克隆及合成平台 · 个人主导（Cursor 多 Agent 协作）  
**2026.06 – 2026.06** · [GitHub](https://github.com/phuozi-pn/GPT-SoVITS-)  

**项目简介：**  
面向 AI 短剧的多角色语音克隆工作台：覆盖授权确认 → 训练/权重导入 → 单条与批量合成 → 合规导出；本机平台与云端 GPU 微调编排分离，Docker 可本地复现。以 Cursor + 宪章 / Skills + 多 Agent 加速交付，本人负责目标拆解、架构取舍与验收。

**技术栈：** Python · FastAPI · Vue 3 · PostgreSQL · Redis · Docker · Job Worker · GPT-SoVITS · Cursor / Agent Skills  

**工作与成果：**

1. **平台全链路：** 实现鉴权与配额、音色素材上传与质检、训练/合成 Job 投递与 Worker 消费，形成可演示的 Studio → Library → Projects 闭环。  
2. **异步任务与引擎解耦：** 训练/推理 Worker 消费 Redis 队列；本机合成与云端 GPU 微调分路径，权重导入后试听与批量配音。  
3. **业务与合规：** 授权书、敏感词与合规导出（ZIP + manifest）；音色馆与跨用户 VoiceGrant 第一切片。  
4. **AI Agent 工程方法：** 用项目宪章约束边界与优先级；编写 Skills/Rules 固化编码与文档规范；多 Agent 并行推进架构探索、模块实现与评审，本人做需求拆解、关键决策与冒烟/演示验收；Monorepo + Docker Compose 可复现交付。  

---

### 2. 个人知识库问答 API（RAG）· 独立开发  
**【起止年月，如 2026.06 – 至今】** · [GitHub]【链接】  

**项目简介：**  
面向个人/小团队的知识库问答后端：用户鉴权、知识库与文档管理、异步解析切分向量化，以及 RAG 带引用问答；同域简易前端与 Docker 一键启动。

**技术栈：** Python · FastAPI · SQLAlchemy · SQLite · NumPy · JWT/Argon2 · httpx · pytest · Docker  

**工作与成果：**

1. **鉴权与多用户隔离：** 注册登录（Argon2 + JWT）；知识库/文档/检索/问答均校验归属，非所有者统一 404。  
2. **文档处理流水线：** 上传 202，后台解析 → 切分 → Embedding → 向量落库；状态机 `uploaded → … → ready/failed`，失败可重试。  
3. **RAG 问答：** 向量检索 + 分数阈值；无命中不调大模型；答案返回 filename/score/content 引用片段。  
4. **可扩展与可测：** Protocol 抽象 Embedding / Chat / VectorStore；pytest 覆盖鉴权、越权、流水线与「无上下文不调 LLM」等路径（约 53 条）。  

---

### 3. MNIST 手写数字识别（CNN）· 独立完成  
**【起止年月】**  

**项目简介：**  
基于 PyTorch 实现轻量 CNN，完成 MNIST 训练、评估与单图预测；做过学习率对照实验。

**技术栈：** Python · PyTorch · torchvision · Matplotlib  

**工作与成果：**

1. **训练闭环：** 实现 Dataset/DataLoader、两层卷积 CNN、CrossEntropy + Adam 训练循环，保存 checkpoint 并做测试集评估与错分分析。  
2. **调参实践：** 固定 epoch/batch 对比学习率，记录最优约 **99.03%** 测试准确率（lr=1e-3），理解步长对收敛速度与精度的影响。  

---

## 自我评价

华中科技大学软件工程大三，方向 Python 后端与 AI 应用工程。主导语音克隆平台全链路并实践 Cursor / 宪章 / Skills / 多 Agent 协作交付；独立完成知识库 RAG API 与 MNIST CNN 小模型训练。能讲清异步 Job、鉴权隔离、检索增强与人机协同工程方法；希望在实习中深入业务后端或 LLM/Agent 应用落地。

---

## 待补信息（回复即可定稿）

1. 邮箱  
2. 专业是否为「软件工程」（是/否，否请写全称）  
3. GPA 或排名（可写「无」）  
4. GitHub 主页；RAG 仓库链接（语音平台已有）  
5. 目标城市 + 最早实习时间 + 每周出勤天数  
6. ~~语音平台角色~~：已确认 — 个人主导（AI Coding 协作）  
7. RAG 项目起止年月  
8. 四六级或其他证书（可写「无」）  
9. 投递偏：**后端** / **AI 应用** / **双投同一份**（默认双投）  

---

## 排版建议（导出 PDF）

1. 用 Word / 飞书 / Typora 打开「正式正文」（从姓名到自我评价）  
2. 字体：微软雅黑或思源黑体；正文 10.5～11 pt  
3. **严格一页**；文件名建议：`陶攀-Python后端实习-华中科技大学.pdf`  
4. 投递前检查：无虚假经历、链接可打开、无「精通微服务/Agent」堆砌  
