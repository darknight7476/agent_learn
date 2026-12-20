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

## 附带发现（安全）

jsonplus.py L109 官方警告：msgpack 反序列化可能触发代码执行，攻击者能写 checkpoint 数据库就可能在 loads 时执行代码；官方提供 `LANGGRAPH_STRICT_MSGPACK=true` 白名单模式。**checkpoint 存储本身是个攻击面**——Day 6 多用户隔离（thread_id 不是鉴权）时要用上。

## 数据流一句话

节点增量 → Reducer 合并 → PregelLoop 调 put（serde 变 bytes）→ checkpointer.storage[thread_id][ns][cp_id]；恢复时 get_tuple → serde loads → State 复原 → 节点从头重跑。

## 明确不读的部分

SqliteSaver/PostgresSaver 实现（Day 6 换 SQLite 时再读）、encrypted.py（加密序列化器，知道存在即可）、BaseCheckpointSaver 的异步方法族（ainvoke 相关，等 AsyncSqliteSaver 一起）。
