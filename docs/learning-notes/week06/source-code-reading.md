# 源码阅读：langgraph-checkpoint（4.4.1）

文件：`.venv/Lib/site-packages/langgraph/checkpoint/` 下的 base / memory / serde 三个模块。

方法：沿用上周流程（搜索符号 → 看签名 → 看 docstring → 追关键调用），本次新增：**在本地安装的包里读，不看 GitHub 最新版**——版本一致才有对照意义。

## 阅读锚点

| 符号 | 位置 | 说明 |
| --- | --- | --- |
| SerializerProtocol | serde/base.py L15 | serde 接口，核心就 dumps_typed / loads_typed 两个方法 |
| JsonPlusSerializer | serde/jsonplus.py L106 | 默认序列化器，底层 ormsgpack |
| TypeError raise | serde/jsonplus.py L594 | 序列化失败的真实报错点 |
| InMemorySaver | checkpoint/memory/__init__.py | 最简 Checkpointer 实现 |
| storage 字段 | InMemorySaver 类体 | 三层 defaultdict，见下 |
| checkpointer.put 调用点 | langgraph/pregel/_loop.py L1929 | 保存的真正触发点 |
| checkpointer.get_tuple 调用点 | langgraph/pregel/_loop.py L1933 | 恢复的真正触发点 |

## 三问

### 1. put 是谁调用的——Pregel 执行循环，不是节点

节点代码里没有 put。真正调用点在引擎 `langgraph/pregel/_loop.py`：

- L1933：每次 invoke 开始 `saved = self.checkpointer.get_tuple(...)`——**恢复从这来**，这就是换进程能用同一 thread_id 续跑的机制；
- L1929：super-step 边界 `next_config = checkpointer.put(...)`——**保存从这来**。

数据流：节点返回增量 → 循环用 Reducer 合并 → 循环调 put 落盘。节点从头到尾不知道 checkpointer 存在——「谁触发保存：框架在每个 super-step 边界自动写」在源码层的证据。

### 2. InMemorySaver 的「数据库」——就是一个 defaultdict

docstring 原话：stores checkpoints in memory using a `defaultdict`。存储结构：

```python
# thread ID -> checkpoint NS -> checkpoint ID -> checkpoint mapping
storage: defaultdict[
    str,
    dict[str, dict[str, tuple[tuple[str, bytes], tuple[str, bytes], str | None]]],
]
```

与 week06 Day1 SimpleMemory 的 `defaultdict(list)` 对照：只是键多两层（thread_id → checkpoint_ns → checkpoint_id）、值变成 `(类型, bytes)` 序列化对。SimpleMemory 就是它的雏形。

### 3. serde 失败会怎样——在 put 那一刻 TypeError 崩图

接口 `SerializerProtocol`（serde/base.py L15）：`dumps_typed` 对象→`(类型, bytes)`，`loads_typed` 反向。默认实现 `JsonPlusSerializer`（jsonplus.py L106）用 ormsgpack。遇到序列化不了的对象，jsonplus.py L594：

```python
raise TypeError(f"Object of type {obj.__class__.__name__} is not serializable")
```

推论：State 里放 `open()` 文件句柄 → **节点本身跑得好好的，崩在节点跑完、循环调 put 序列化那一刻**——报错位置不在节点代码里（与 week05「API 异常死在第零层」同类：炸点不在你以为的层）。demo TODO 5 将实测验证，先预测报错就是这个 TypeError。

## 附带发现

jsonplus.py L109 官方警告：msgpack 反序列化可能触发代码执行，攻击者能写 checkpoint 数据库就可能在 loads 时执行代码；官方提供 `LANGGRAPH_STRICT_MSGPACK=true` 白名单模式。**checkpoint 存储本身是个攻击面**——Day 6 多用户隔离（thread_id 不是鉴权）时要用上。

## 数据流一句话

节点增量 → Reducer 合并 → PregelLoop 调 put（serde 变 bytes）→ checkpointer.storage[thread_id][ns][cp_id]；恢复时 get_tuple → serde loads → State 复原 → 节点从头重跑。

## 明确不读的部分

SqliteSaver/PostgresSaver 实现（Day 6 换 SQLite 时再读）、encrypted.py（加密序列化器，知道存在即可）、BaseCheckpointSaver 的异步方法族（ainvoke 相关，等 AsyncSqliteSaver 一起）。
## 三、Interrupt 与 Command

方法：锚点定位 → 读上下文 → 用实测行为对照。

## 阅读锚点

| 符号 | 位置 | 说明 |
| --- | --- | --- |
| class Command | types.py L906 | 控制指令：resume（恢复中断）/ update（改 State） |
| Command.resume 字段 | types.py L930 | `resume: dict[str, Any] | Any | None = None` |
| _validate_resume | types.py L1099 | 框架内置 resume 校验（response_schema 挂点） |
| scratchpad.resume | types.py L1096 | 恢复值的运输容器（存在则 return） |
| raise GraphInterrupt | types.py L1111 | 无 resume 才暂停 |

## 机制

interrupt() 每次调用先查 scratchpad 里有没有 resume 值：
- L1096-1101：有 → `return validated`（恢复路径，验证后的 resume 值作为返回值）
- L1102-1109：无 → 取 null resume，没有 → L1111 `raise GraphInterrupt((Interrupt(...),))`（暂停路径）

两行结论：**第一次执行抛异常暂停，恢复后重入同一节点时 interrupt() 直接返回人工输入**——这就是文档“resume payload becomes the return value of interrupt() inside the node”的源码级解释。

## 数据流一句话

`Command(resume=x)` → 写入 checkpoint 的 RESUME 通道 → 节点从头重跑 → interrupt() 读 scratchpad.resume → 返回 x → 节点继续；没有 resume → 抛 GraphInterrupt → 循环捕获 → 写“中断待办”快照 → invoke 返回 __interrupt__。
## 四、interrupt id 与恢复匹配

- `_interrupt_id(checkpoint_ns, len(scratchpad.resume))`（types.py L1115-1117）：节点内中断序号即 id 的一部分；首个中断 idx=0。
- `idx = scratchpad.interrupt_counter()`（L1094）；取值 `scratchpad.resume[idx]`（L1096-1101）——同节点多个中断按调用顺序消费。
- 跨任务/多挂起时：`Command(resume={interrupt_id: value})` 按 id 定向。
- 错 thread_id 实测（InMemorySaver，t1 已暂停）：resume t2/t3 → 返回新的 `__interrupt__`（新线程从头执行又停在 interrupt），t1 不受影响、无报错。
- `Command(resume=...)` 在无待办中断的线程上不匹配任何调用 → resume 值被静默丢弃（无匹配对象）。
