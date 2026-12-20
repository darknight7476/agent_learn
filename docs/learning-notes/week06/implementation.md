# 自己实现的功能和代码

## Day 1：SimpleMemory 多线程对话历史模拟（examples/simple_memory.py）

- [simple_memory.py](../../../projects/langgraph-agent/examples/simple_memory.py)：Python 字典模拟对话历史，先于 LangGraph 理解记忆机制

实现清单：

1. `SimpleMemory`：`defaultdict(list)` 按 thread_id 隔离存储消息
2. `add_message`：追加 `{"role", "content"}`
3. `get_recent`：切片取最近 n 条；n=0 提前返回 `[]`（避开 `result[-0:]` 陷阱）；n<0 抛 `ValueError`；读不存在的 thread 用 `.get` 不创建幽灵键
4. `clear`：清空指定 thread，defaultdict 保证 clear 后可继续 add

实验清单：

1. 两 thread 各加 2 条消息，验证历史互不影响
2. `get_recent` 三种边界：n=0 → `[]` / n=1 → 最后 1 条 / n 超长 → 全部
3. clear 后再 add，确认历史从空开始不报错

SimpleMemory ↔ Checkpointer 对照：

| SimpleMemory | LangGraph Checkpointer |
| --- | --- |
| 只存消息历史 | 整个 State 快照 |
| 进程级（字典在内存） | 硬盘级（SqliteSaver 落盘） |
| 手动调用保存 | super-step 边界框架自动写 |
| （无对应物） | thread_id 定位 + 时间旅行 |

局限（Day 1 验收结论）：并发读改写不安全、无持久化、无上限——正好是本周 Checkpointer 要解决的三件事。
