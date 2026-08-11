# Python 八股（后端 + AI 应用向）

目标：校招 / 实习面试能答清，并尽量挂到本仓库（FastAPI RAG）上的真实代码。  
原则：**先会讲清机制与取舍，再背名词**。

建议节奏（约 7–10 天）：

| 天 | 主题 | 自测方式 |
|----|------|----------|
| 1–2 | 对象模型、可变/不可变、作用域 | 口述 + 手写小例子 |
| 3 | 迭代器/生成器/装饰器 | 手写 `@timer`、生成器读大文件 |
| 4 | GIL、线程/进程/协程 | 对比三种并发，结合 FastAPI |
| 5 | 内存与 GC、深浅拷贝 | 画引用图 |
| 6 | 常用标准库 + 类型提示 | 结合 pydantic / Protocol |
| 7 | 综合：项目里哪些地方用到了这些点 | 对照本仓库讲 10 分钟 |

---

## 1. 对象、可变性、赋值

**Q：`a = b` 发生了什么？**  
A：让名字 `a` 绑定到 `b` 已指向的对象，不是复制对象。

**Q：可变 vs 不可变？**  
- 不可变：`int`、`float`、`str`、`tuple`、`frozenset`（“改”会得到新对象）  
- 可变：`list`、`dict`、`set`、自定义对象（多数）

**Q：为什么默认参数不要写 `def f(x=[])`？**  
默认参数在**定义时求值一次**，可变默认参数会被所有调用共享。应写 `None`，函数内再 `x = []`。

**项目挂钩：** Pydantic / dataclass 入参、缓存、依赖注入里避免可变单例被意外改写；`lru_cache` 的客户端实例是有意共享。

---

## 2. 作用域与闭包

**LEGB：** Local → Enclosing → Global → Built-in。

**闭包：** 内层函数引用外层变量，外层返回后仍持有该变量。

**晚绑定经典坑：**

```python
funcs = [lambda: i for i in range(3)]
# funcs[0]() == 2，因为 i 是同一个变量，调用时才取值
funcs = [lambda i=i: i for i in range(3)]  # 默认参数绑当时值
```

**项目挂钩：** 后台任务、`dependency_overrides` 里的 `lambda: _fake_chat` 要理解「捕获的是对象引用」。

---

## 3. 迭代器、生成器、推导式

| 概念 | 要点 |
|------|------|
| 可迭代 | 有 `__iter__` 或 `__getitem__` |
| 迭代器 | `__iter__` + `__next__`，一次性 |
| 生成器 | `yield` 的函数；惰性、省内存 |
| 生成器表达式 | `(x for x in xs)` vs 列表推导 |

**Q：为什么读大文件用生成器/逐行读？**  
A：避免一次性 `read()` 占满内存。本项目上传有大小限制，但「惰性处理流」是同一思路。

**Q：`yield from`？**  
把子生成器的产出委托出去，并传递 send/throw。

---

## 4. 装饰器

本质：**用函数（或类）包装另一个可调用对象**。

```python
def log_call(fn):
    def wrapper(*args, **kwargs):
        return fn(*args, **kwargs)
    return wrapper

@log_call
def f(): ...
# 等价于 f = log_call(f)
```

要点：

- 带参装饰器是「三层」：外层收参 → 中层收函数 → 内层 wrapper  
- `functools.wraps` 保留 `__name__` / `__doc__`  
- 类装饰器、`@property` / `@classmethod` / `@staticmethod`

**项目挂钩：** FastAPI 的依赖、路由注册可以理解为框架级「装饰/注册」；`@lru_cache` 用在 `deps` 里缓存 Embedding/Chat 客户端。

---

## 5. GIL 与并发

**GIL（CPython）：** 同一时刻一个进程里只有一个线程执行 Python 字节码。

| 场景 | 更合适 |
|------|--------|
| CPU 密集（大量纯 Python 计算） | `multiprocessing` / 多进程；或把重计算放到 C/NumPy（本项目 cosine 用 NumPy） |
| IO 密集（HTTP、磁盘、DB） | 多线程或 `asyncio` |
| FastAPI 请求 | 默认线程池跑同步路由；`async def` 适合高并发 IO |

**结合本项目如实说：**

- 路由与 Service 大多是**同步**的；Embedding/Chat 用同步 `httpx.Client`  
- 文档处理用 `BackgroundTasks`（同进程，不是分布式队列）  
- 向量相似度用 NumPy，矩阵运算多在 C 层，受 GIL 影响小于纯 Python 循环  
- **短板：** 同步阻塞 LLM 会占住 worker；演进可 `httpx.AsyncClient` + `async` 路由，或把重任务丢给独立 Worker

**Q：线程安全？**  
共享可变状态需要锁；本项目 DB session **按请求/按任务创建**，不要跨线程共用同一个 Session。

---

## 6. 面向对象（够用即可）

- **新式类**统一继承 `object`；实例属性在 `__dict__`（除非 `__slots__`）  
- **MRO：** `C.__mro__`，C3 线性化；`super()` 按 MRO 找下一实现  
- **鸭子类型 vs Protocol：** 本项目 `EmbeddingClient` 等是 `typing.Protocol`——结构化子类型，不必显式继承  
- **dataclass / Pydantic：** 数据载体；领域 `Answer`、`TextChunk` 用 dataclass；API 边界用 Pydantic

**Q：`==` 和 `is`？**  
`is` 比身份（同一对象）；`==` 比值（可重载）。

---

## 7. 拷贝、垃圾回收

- **浅拷贝：** 新容器，元素仍是原引用（`copy.copy` / `list[:]`）  
- **深拷贝：** 递归复制（`copy.deepcopy`）  
- **引用计数**为主 + **分代 GC** 处理循环引用  
- `__del__` 不可靠，别靠它释放关键资源；用上下文管理器（`with SessionLocal()`）

**项目挂钩：** `DocumentProcessingService.process` 里 `with SessionLocal() as db`——及时关连接。

---

## 8. 异常与上下文管理

```python
try:
    ...
except ExternalServiceError:
    ...
else:
    ...  # 无异常才走
finally:
    ...  # 总会走
```

- `raise ... from exc` 保留因果链（本项目 embedding/chat 客户端有用）  
- 上下文管理器：`__enter__` / `__exit__`，或 `@contextmanager`

**项目挂钩：** 领域异常 `DomainError` → HTTP 映射；后台任务必须 `except Exception` 兜住并 `_mark_failed`，避免静默失败。

---

## 9. 模块、包、导入

- `import` 执行模块顶层代码，结果缓存在 `sys.modules`  
- **循环导入**常见解法：推迟导入、重抽公共模块、依赖注入（本项目用 `deps` 组装，减轻硬耦合）  
- `if __name__ == "__main__"` 防导入时跑脚本逻辑

**项目挂钩：** `settings = Settings()` 在 import 时加载；测试必须在 import app 前设好环境变量（见 `tests/conftest.py`）。

---

## 10. 类型提示（现代 Python 面试加分）

```python
def embed(self, texts: list[str]) -> list[list[float]]: ...
```

- `list[str]`、`dict[str, int]`、`X | None`（3.10+）  
- `Protocol` 定义接口（本项目 Ports）  
- `Annotated[..., Depends(...)]`：FastAPI 依赖注入常见写法  
- 类型提示**运行时默认不强制**（除非 pydantic/自定义检查）

---

## 11. 高频手写 / 口算题（建议真的写一遍）

1. 反转链表 / 两数之和（数据结构，常和 Python 一起考）  
2. 统计词频：`collections.Counter`  
3. 装饰器计时  
4. 生成器读文件统计行数  
5. 说明下面输出：

```python
def f(x, lst=[]):
    lst.append(x)
    return lst
print(f(1), f(2))
```

6. 说明 GIL 下「多线程爬虫」为何仍可能加速  

---

## 12. 和本项目绑在一起的 8 个问答（优先背）

1. **为什么 Embedding/Chat 要做成 Protocol？** → 可替换、可测试（Fake）、依赖倒置。  
2. **为什么测试能离线跑？** → `dependency_overrides` + Fake，不碰真实 API。  
3. **同步 FastAPI + 后台任务有什么问题？** → 进程内、重启丢失；要队列。  
4. **SQLite 存向量为什么还能接受？** → MVP；NumPy cosine；接口可换 pgvector。  
5. **GIL 会不会让你的向量检索废掉？** → 热路径在 NumPy；规模上来换专用向量库更重要。  
6. **可变默认参数坑你在哪避开了？** → 配置/依赖用工厂或显式构造，不靠可变默认。  
7. **`with SessionLocal()` 解决什么？** → 连接/会话释放，避免泄漏。  
8. **`raise from` 有什么好处？** → 保留上游 HTTP 错误上下文，便于排障。

---

## 13. 不建议深挖（性价比低）

- 元类黑魔法、描述符每一个细节  
- CPython 字节码逐条  
- 自己实现完整 GC  
- 「微服务框架大全」冒充 Python 基础  

够用标准：**能讲清机制 → 能举项目例子 → 能说取舍**。背到能复述本节标题下的 Q&A 即可进入刷题与模拟面试。
