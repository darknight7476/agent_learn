# 理论知识

## Day 1：Agent Memory——为什么 LLM 没有记忆

**核心动作：把「记忆」从模型能力重新定义为外部系统职责**

### LLM 是无状态函数调用

`f(messages) -> message`。权重里没有「上次对话」，不传上下文就不知道。所谓记忆，从来不是模型的能力，而是外部系统负责把上下文重新供给模型。

### 三类记忆对照

| 类型 | 是什么 | 存在哪 | 项目对位物 |
| --- | --- | --- | --- |
| 对话历史 | 当前对话的 message 列表 | 内存 / State | week05 手动传入的 messages |
| 短期记忆 | 某条 thread 的完整运行状态（消息 + 任务进度 + 结果字段） | Checkpointer（thread 级） | week06 AgentState + checkpointer |
| 长期记忆 | 跨 thread 的用户偏好、事实 | Store（namespace + key） | 加分项 A：InMemoryStore |

短期记忆 ≠ 保存聊天记录：State 里还装着 task_status、approved 等非消息字段，Checkpointer 快照的是整个 State——「任务暂停到哪一步」也能恢复，这正是 Interrupt 能工作的前提。

### 为什么不能把历史无限传给 LLM

每个 token 都进上下文：耗费用与时间（week05 实测 prompt_tokens 每轮 301→2084）；超窗口直接报错；旧内容多了稀释当前任务。所以需要 Trim / Delete / 摘要这些对话历史管理策略。

### Checkpointer 与 Store 的分工

- Checkpointer：**一条 thread 内**的执行状态快照（多轮续话 / 暂停恢复 / time travel），由 thread_id 定位。InMemorySaver 进程退出即丢，SqliteSaver 才真正落盘。
- Store：**跨 thread** 的长期数据，按 namespace + key 存放（如 `("users", user_id, "preferences")`），与 thread 无关。

口诀：**Thread 内靠 Checkpointer，跨 Thread 靠 Store。**

注意：Store 的 namespace 如果放 thread_id 而不是 user_id，就退化成 thread 级存储，Store 的意义尽失。

## Day 1：SimpleMemory 实验沉淀（examples/simple_memory.py）

### SimpleMemory 与 Checkpointer 的三个差距

1. **存什么**：只有消息历史 vs 整个 State 快照
2. **存多久**：进程死即丢 vs 落盘持久化
3. **谁触发保存**：手动调用 vs 每个 super-step 边界框架自动写，节点代码无感知

### 并发与封装

- CPython 的 `list.append` 因 GIL 单次调用是原子的，纯追加没那么容易坏；真正的坑是「读—改—写」组合操作和无上限增长。
- 返回切片（`result[-n:]`）是新列表，保住封装；直接 return 内部 list 是交出引用，调用方能污染内部状态——这是 LangGraph 节点返回新对象而不是原地改的原理预演。

### 两个 Python 陷阱（实验中亲手撞到）

1. `result[-0:] == result[0:]` 返回**全部**——「最近 0 条」必须提前返回 `[]`，不能靠切片。
2. `defaultdict(list)` 读不存在的键会静默创建空列表：typo 的 thread_id 不报错反而造出幽灵线程。读操作用 `.get(thread_id, [])`，写操作继续依赖 defaultdict 自动创建——一个类里两种访问策略是有意的不对称。

### Day 1 总结题结论

1. Memory 和 State：State 是 schema + 当前值（一条 thread 的现场），Memory 是能力的统称；短期记忆的实现载体就是「State + Checkpointer」。
2. thread_id：定位一条独立的 Checkpoint 序列；同一 thread_id 才能续话/恢复暂停任务。
3. 短期 vs 长期：thread 内快照 vs 跨 thread 偏好（Checkpointer vs Store）。
4. 字典里的历史程序重启即丢 → 需要落盘的 Checkpointer。
5. 跨会话记住用户偏好 → Store（namespace 按 user 设计）。
