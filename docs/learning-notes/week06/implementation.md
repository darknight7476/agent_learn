# 自己实现的功能和代码

## Day 1：SimpleMemory 多线程对话历史模拟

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
## Day 2：Checkpoint 实测

- [checkpoint_demo.py](../../../projects/langgraph-agent/examples/checkpoint_demo.py)：InMemorySaver + 五实验（get_state / history / Replay / Fork / 序列化报错），节点内 print 做探针

实验结论：

1. get_state：最新 commit，next=() 即 END
2. get_state_history：倒序时间线；输入快照在倒数第二帧，最底是空快照 {} + ('__start__',)
3. Replay：从 ['start','A'] 帧恢复，探针只响 node_b——之前不重跑、之后全重跑
4. Fork：update_state + invoke 产生新分支，旧帧全部共存（历史只增不减）
5. 文件句柄进 State：炸在 put_writes 序列化层，TypeError: Type is not msgpack serializable: _io.TextIOWrapper；节点本身无错

探针技巧：节点里 print 是观察「谁重跑了」的最小探针，比看日志直接。

源码阅读：见 source-code-reading.md。

## Day 3：多轮会话与隔离（app/ 重构 + Checkpointer 接入）

- [state.py](../../../projects/langgraph-agent/app/agent/state.py)：State(MessagesState) + user_id
- [graph.py](../../../projects/langgraph-agent/app/agent/graph.py)：build_graph(checkpointer=None)，compile(checkpointer=checkpointer) 一行
- [test_multi_user.py](../../../projects/langgraph-agent/tests/test_multi_user.py)：test_multi_thread_isolation（隔离/累积/覆盖合并）+ test_checkpoint_resumes_by_thread_id（帧数 >= 4）
- [chat_memory_demo.py](../../../projects/langgraph-agent/examples/chat_memory_demo.py)：真实 LLM 多轮对话

量化验收：pytest 6 passed（不烧 API）；真实对话 2 轮，第二轮答对「小明」

源码/工具类沉淀：pytest 9.2 配置表复数写法（[tools.pytest.ini_options]），根因行号 findpaths.py:160——见 problems.md #4。


## Day 5：人工审批节点与恢复执行

- [state.py](../../../projects/langgraph-agent/app/agent/state.py)：新增 task/plan/approved( bool|None )/task_status/task_result
- [nodes.py](../../../projects/langgraph-agent/app/agent/nodes.py)：plan_node / approval_node（interrupt + ApprovalDecision StrictBool）/ execute_node / rejected_node
- [graph.py](../../../projects/langgraph-agent/app/agent/graph.py)：build_task_graph() + route_approval 条件边（pass→execute / fail→rejected）
- [test_interrupt.py](../../../projects/langgraph-agent/tests/test_interrupt.py)：批准 / 拒绝 / 非法输入（ValidationError，失败后可重新回答）
- [interrupt_demo.py](../../../projects/langgraph-agent/examples/interrupt_demo.py)：批准与拒绝两条路径的演示（两个 thread）

量化验收：pytest 9 passed in 4.62s（venv，零警告）；非法 resume 被拦且状态不变（approved=None），重新 resume True 成功。

## Day 6：SQLite 持久化、多用户隔离与异常测试

- [task_service.py](../../../projects/langgraph-agent/app/agent/task_service.py)：TaskService（create_task / get_task / decide + `_owners` 权限层）
- [sqlite_restart_demo_create.py](../../../projects/langgraph-agent/examples/sqlite_restart_demo_create.py)：进程 1，建 thread 1/2 到中断
- [sqlite_restart_demo_restart.py](../../../projects/langgraph-agent/examples/sqlite_restart_demo_restart.py)：进程 2，同 db + 同 thread_id 恢复（thread1 拒绝→rejected，thread2 批准→completed）
- [test_multi_user.py](../../../projects/langgraph-agent/tests/test_multi_user.py)：多 thread 隔离 + TaskService 权限（越权 get/decide PermissionError、owner 批/拒）+ Day3 帧数 >=4
- [test_interrupt.py](../../../projects/langgraph-agent/tests/test_interrupt.py)：批准 / 拒绝 / 非法输入 ValidationError / 错 thread 状态不变 / 完成后重复提交
- 数据库落盘证据：data/checkpoints.db 45,056 字节；checkpoints 11 行、writes 39 行（sqlite 查询）
- 量化验收：pytest 11 passed in 6.62s
