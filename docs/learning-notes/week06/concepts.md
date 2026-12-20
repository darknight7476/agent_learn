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

## Day 1：SimpleMemory 实验

### SimpleMemory 与 Checkpointer 的三个差距

1. **存什么**：只有消息历史 vs 整个 State 快照
2. **存多久**：进程死即丢 vs 落盘持久化
3. **谁触发保存**：手动调用 vs 每个 super-step 边界框架自动写，节点代码无感知

### 并发与封装

- CPython 的 `list.append` 因 GIL 单次调用是原子的，纯追加没那么容易坏；真正的坑是「读—改—写」组合操作和无上限增长。
- 返回切片（`result[-n:]`）是新列表，保住封装；直接 return 内部 list 是交出引用，调用方能污染内部状态——这是 LangGraph 节点返回新对象而不是原地改的原理预演。

### 两个 Python 陷阱

1. `result[-0:] == result[0:]` 返回**全部**——「最近 0 条」必须提前返回 `[]`，不能靠切片。
2. `defaultdict(list)` 读不存在的键会静默创建空列表：typo 的 thread_id 不报错反而造出幽灵线程。读操作用 `.get(thread_id, [])`，写操作继续依赖 defaultdict 自动创建——一个类里两种访问策略是有意的不对称。

### Day 1 总结

1. Memory 和 State：State 是 schema + 当前值（一条 thread 的现场），Memory 是能力的统称；短期记忆的实现载体就是「State + Checkpointer」。
2. thread_id：定位一条独立的 Checkpoint 序列；同一 thread_id 才能续话/恢复暂停任务。
3. 短期 vs 长期：thread 内快照 vs 跨 thread 偏好（Checkpointer vs Store）。
4. 字典里的历史程序重启即丢 → 需要落盘的 Checkpointer。
5. 跨会话记住用户偏好 → Store（namespace 按 user 设计）。

## Day 2：Checkpoint 与 Checkpointer

### Checkpointers

使用持久执行需要注意任务设计要求满足一致性(重复运行的整个流程一致)和幂等(重复运行的结果一致)，所有的非确定性任务都要被`@task`装饰器修饰或者放在节点函数当中

`Langgraph`支持三种持久化方式：

- 'exit'
  - 只在图执行完毕时持久化，中间节点不会保存
- 'async'
  - 再执行下一步的同时异步持久化，但是进程在执行期间崩溃可能不会写入
- 'sync'
  - 在开始下一步之前同步持久化

将节点内的任务用`@task`拆分会比拆成多个节点效果更好

- 如果使用`StateGraph`，起点是执行停止的[**节点**](https://langchain-doc.cn/v1/python/langgraph/graph-api#nodes)的开始。
- 如果您在节点内进行子图调用，起点将是调用被暂停的子图的**父**节点。在子图内部，起点将是执行停止的特定[**节点**](https://langchain-doc.cn/v1/python/langgraph/graph-api#nodes)。
- 如果您使用Functional API，起点是执行停止的[**入口点**](https://langchain-doc.cn/v1/python/langgraph/functional-api#entrypoint)的开始

### time travel

![Replay](./assets/re_play.png)

- 重放：从之前的检查点重新执行
  - 会重新执行节点而不只是读取缓存

![Fork](./assets/checkpoints_full_story.jpg)

- 分叉：修改之前检查点的状态并创建分支，以探索另一条路径
  - 默认条件下langgraph会自动推断起点节点
    - 并行分支下，需要显式指定节点
    - 没有执行历史
    - 需要跳过节点
- 中断：包含中断的节点会重新执行

### 两个触发点

- put：`langgraph/pregel/_loop.py L1929`——super-step 边界由 PregelLoop 调用；get_tuple：L1933——invoke 开始时恢复。节点全程不知道 checkpointer 存在。
- 数据流：节点返回增量 → Reducer 合并 → 循环调 put（serde 变 bytes）→ storage[thread_id][ns][cp_id]；恢复反向。

### 概念的 git 类比

| LangGraph | git 类比 | 实测证据 |
| --- | --- | --- |
| thread | 分支 | thread_id 定位整条序列 |
| checkpoint | commit | 每个super-step边界一帧 |
| checkpoint_id | hash | history 里每帧的 id |
| get_state | 最新 commit | values + next；next=() 即 END |
| get_state_history | 倒序 git log | **历史只增不减** |
| Replay | checkout 旧提交重跑 | 探针：checkpoint 之前的不重跑，之后全重跑 |
| Fork | checkout -b + 新 commit | update_state 改 State 再 invoke，旧帧共存 |

### checkpoint_demo 实测结论

1. get_state = 最新 commit。
2. history 倒序时间线：输入快照 `['start']` 在倒数第二帧，最底还有一帧 `{}` + next=('__start__',) 的空快照——比预期多一层。
3. Replay：node_b 探针响、node_a 不响——checkpoint **之前**不重跑（结果已存），**之后**全重跑。
4. Fork 后旧分支帧全部还在——checkout -b，不是 reset。
5. 文件句柄进 State：节点跑完、循环调 put_writes 序列化时崩：`TypeError: Type is not msgpack serializable: _io.TextIOWrapper`（memory/__init__.py L510 → jsonplus dumps_typed → ormsgpack.packb）——**是 msgpack 不是 json**，类名 JsonPlusSerializer 有误导。

### 全量 State 与并发

Checkpointer 每帧写全量 State：单个 super-step 边界内只有框架在改（Reducer 合并后提交），不存在「两个写入者抢增量」的合并冲突——并发冲突被「边界串行提交」这个设计化解。

### serde 与 State 的约束

State 里只能放可序列化的数据。文件句柄、连接对象、自定义类都可能让 put 阶段 TypeError——报错不在节点里，在持久化层。**炸点位置即层次**：During task with name 'h' = 节点层；put_writes = 持久化层。

## Day 3：thread_id 多轮会话与隔离

### thread_id 的定位

放在 config 而不是 invoke 输入里——它是**框架的路由信息**（Checkpointer 靠它找快照），不是业务数据；恢复执行时可以只传 Command 不传输入，但 thread_id 不能少。

### 隔离的机制：靠键的位置，不靠锁

三层 defaultdict 第一层键就是 thread_id——两个 thread 各自挂各自的序列，天然隔离，无合并无加锁。推论：**隔离靠键不重复，不靠权限**——谁拿到键名谁就能读。

### 校验分层

**边界校验一次**（API 入口，user_id 来自认证 + thread 归属校验）→ **高危动作前再查一次**（不可逆操作，防 State 被中途改）→ **中间节点信任 State**。

## Day 4：Interrupt 与 Human-in-the-loop

### 中断

中断允许图在`interrupt`暂停，`interrupt`的返回值`command`提供，是动态断点

- **检查点记录暂停位置：**检查点器保存精确图状态，即使图处于错误状态也能稍后恢复
- **thread_id 是状态指针：**通过 config={"configurable": {"thread_id": ...}} 指定要加载的状态
- **流式接口公开中断：**使用事件流时，interrupt() 的载荷位于 stream.interrupts；运行暂停时 stream.interrupted 为 True

使用 `interrupt` 需要：

1. 用于持久化图状态的**检查点器**
2. 配置中的**线程 ID**，用于确定恢复哪个状态。
3. 在需要暂停的位置调用 `interrupt()`；载荷必须可 JSON 序列化。

调用` interrupt` 后会发生以下过程：

- 图在 `interrupt` 调用处暂停。
- 检查点器保存状态。
- 事件流把载荷放在` stream.interrupts`；默认` invoke() `API 则放在` __interrupt__ `中。
- 图无限期等待恢复响应。
- 恢复值传回节点，成为` interrupt() `的返回值。
- 恢复中断

恢复执行时注意：

- 必须使用触发中断时相同的线程 ID。
- `Command(resume=...)` 的值会成为 `interrupt` 的返回值。
- 恢复时节点从头重新执行，因此 `interrupt` 之前的代码也会再次运行。
- 恢复值可以是任意 JSON 可序列化值。

### 为什么需要人工介入

Agent 一旦能改数据库、发邮件、扣款，就存在不可逆操作。典型流程：用户提任务 → Agent 生成方案 → interrupt 暂停 → 人工审批 → 批准走 execute / 拒绝走 rejected；决策通过 Command(resume=...) 传回。

### interrupt() 的两种行为

interrupt() 每次被调用时先查 scratchpad 里有没有 resume 值：
- 有 → return validated——恢复路径
- 没有 → raise GraphInterrupt——暂停路径

**同一个函数两种行为**：第一次执行抛异常暂停，恢复后重入同一节点时直接返回人工输入——这就是“resume payload 变成 interrupt() 的返回值”的源码级解释。

### 恢复时节点从头重跑

Checkpointer 只存 super-step 边界的 State 快照，不存执行现场（Python 调用栈、函数执行到第几行、局部变量）。所以“从中间恢复”的恢复点根本不存在，唯一办法是节点从头重跑。铁律：**interrupt() 之前不能放没有幂等保护的外部副作用**。

### 关键概念表

| 概念 | 作用 |
| --- | --- |
| Human-in-the-loop | 人工参与 Agent 执行 |
| Interrupt | 暂停 Graph（抛 GraphInterrupt） |
| Resume | 恢复 Graph（Command(resume=...)） |
| Approval / Rejection | 人工批准 / 拒绝 |
| Checkpoint | 保存暂停时的状态（含中断待办） |

1. 为什么必须从头重跑：执行现场不在 checkpoint 里；resume 值通过 scratchpad 作为 interrupt() 的返回值交回。
2. 框架停在函数中间：靠**异常**（GraphInterrupt）——与 checkpoint 写入时机吻合（异常被循环捕获后写入含“中断待办”的快照再返回）。
3. bool() 转换隐患：`bool("false") == True`、`bool("0") == True`——客户端可控输入 + truthy 强转 = 意外批准不可逆操作。修法：Pydantic StrictBool 严格校验（interrupt 的 response_schema 参数是现成挂点，底层 _validate_resume L1099）。
4. 等 3 小时还能恢复：SQLite 落盘 + **原 thread_id**（持久化指针）。InMemorySaver 同进程能恢复但重启不行，真正验收必须 SQLite。
### Day 4 收尾三问

**Q1 同一个节点里两个 interrupt() 怎么对上号？**

- 两个 interrupt() 各拿一个独立 id：`_interrupt_id(checkpoint_ns, len(scratchpad.resume))`（types.py L1115-1117）——节点内第一个是 0、第二个是 1。
- 恢复时取值还有一层：`idx = scratchpad.interrupt_counter()`（L1094）记录当前是第几个 interrupt，按 `scratchpad.resume[idx]` 顺序消费（L1096-1101）；id 是对外标识，多节点/多任务同时挂起时 `Command(resume={interrupt_id: value})` 用 id 定向投喂。
- 口诀：**一对多按顺序（idx），跨任务按 id**。

**Q2 resume 传错 thread_id 会怎样？——实测：不会恢复任何任务，而是静默新建一个暂停线程**

实测（同一张图，t1 已暂停）：

| 操作 | 结果 |
| --- | --- |
| resume t1（正确） | 恢复，x = True |
| resume t2（错误 thread） | 返回 `{'__interrupt__': [Interrupt(id=新id...)]}`，t2 从零开始跑又停住 |
| resume t3（不存在） | 同上 |

- 机制：恢复时靠 thread_id 调 `get_tuple` 查 checkpoint——t2/t3 查不到 → 没有待办中断 → Command(resume) 的 resume 值没有匹配对象 → 该线程按全新执行处理，节点跑起来又撞上 interrupt() 再次暂停（新 id、新待办）。
- 后果：原 t1 仍停在审批点、未被操作；人以为批准了，实际批准被静默丢弃，任务永远挂起，**没有任何报错**。
- 反过来说：**不存在传错 thread_id 意外恢复/篡改别人任务**（隔离是键级的）；但“静默新建暂停线程”是 UX/运维坑，Day 6 错误恢复测试要断言：resume 错 thread → 原 thread 仍 waiting_approval + 新 thread 处于 interrupt。

**Q3 为什么用 StrictBool 而不是 bool？**

实测（同一份输入灌给两个 Pydantic 模型）：

| 输入 | Pydantic `bool`（lax） | Pydantic `StrictBool` |
| --- | --- | --- |
| `"false"` | 强转成 False（接受！） | ValidationError |
| `"0"` | 强转成 False | ValidationError |
| `"no"` | 强转成 False | ValidationError |
| `0` | 强转成 False | ValidationError |
| `False` | False | False |
| `"true"` | 强转成 True | ValidationError |

- 别混淆：Python 内置 `bool("false") == True`（truthy 字符串）——这是内置 `bool()` 的规则，不是 Pydantic 的。Pydantic `bool` 会做宽松强转，`"false"`、`"no"`、`"0"` 都能混过去——对审批字段来说很危险；`StrictBool` 只接受真正的 JSON 布尔值。
- 拦截位置：恢复时节点重跑、`interrupt()` 内部的 `_validate_resume(adapter, v)`（L1099/L1106）——不在 API 入口，但比节点继续执行更早。
- docstring 原文：校验失败时 **Nothing is saved, so the interrupt can be answered again**（`is_invalid_resume` 标识这种情况）——线程仍可重新恢复。
## Day 5：人工审批节点与恢复执行

### 四节点工作流

START → plan → approval → 条件边 route_approval →（approved=True）execute → END；
（approved=False/None）rejected → END。pass/fail 映射在 add_conditional_edges 的 dict 里。

### State 三态与状态枚举

- approved: None=未审批 / True=批准 / False=拒绝
- task_status: pending → waiting_approval → completed / rejected

### 审批节点要点

- ApprovalDecision(BaseModel): approved: StrictBool——拦截客户端字符串（"false" 被 ValidationError 拒绝）
- interrupt(payload, response_schema=ApprovalDecision)：payload 含 type/task/plan/message；response_schema 触发框架 _validate_resume
- 批准/拒绝用 `Command(resume={'approved': bool})`；恢复时节点从头重跑，interrupt() 返回校验后的 ApprovalDecision 对象

### 设计结论

- 聊天与任务当前共用一个 State 可行（不同图各自只读自己用到的字段）；若未来耦合增大再拆 ChatState/TaskState。
- 拒绝 ≠ 执行失败：rejected 是人工决策的正常终态，failed 留给节点异常/超时等工程失败；状态枚举保持分开，API 层可统一映射“未成功”。
## Day 6：SQLite 持久化与多用户隔离

### SqliteSaver 与 with 作用域

- `SqliteSaver.from_conn_string("data/checkpoints.db")` 是上下文管理器：进入时建连接、退出时关闭；graph 的整个使用必须在 with 内，否则写入时报 `sqlite3.ProgrammingError: Cannot operate on a closed database`。
- SQLite 不会创建父目录：`data/` 必须先存在（`mkdir`）；路径用脚本位置基准（`Path(__file__).resolve().parents[1] / "data" / ...`），别依赖 cwd。

### 两次独立进程重启恢复

- 进程 1（create）：invoke 初始 State → 停在 approval interrupt → 打印 `__interrupt__` → 退出；
- 进程 2（restart）：新进程重新建 SqliteSaver（同 db 路径）+ 重新 build 图 + 同 thread_id → `Command(resume=...)` 恢复，不重传初始 State；
- 实测 data/checkpoints.db 45,056 字节，`checkpoints` 表 11 行、`writes` 表 39 行；thread1 拒绝 → rejected、thread2 批准 → completed。

### 多用户隔离

- thread_id 唯一 ≠ 权限隔离：raw graph 只认 thread_id——若知道别人暂停中的 thread_id，直接 `graph.invoke(Command(resume=...), config)` 会恢复别人任务（实测 thread2 直接 resume → completed）。
- TaskService：`_owners` 映射 thread_id → user_id；create_task 登记并初始化；get_task / decide 先校验 owner，不匹配 raise PermissionError。
- 错/不存在 thread_id 直连 raw graph resume：从 START 新跑，plan_node 读 `state['task']` 抛 KeyError（偶然实现细节）；原 thread 状态不变（next=('approval',)、waiting_approval、interrupts=1），但新 thread 留下半截 checkpoint（values {'messages': []}、next=('plan',)）。
- 已知限制：`_owners` 是内存 dict，重启丢失；生产需持久化（DB 任务表 / 任务 owner 字段）。
- 校验分层：边界（服务/API）校验 owner；高危节点再查；中间节点信任 State。

### 异常测试矩阵

| 场景 | 预期 |
| --- | --- |
| 批准 resume | completed |
| 拒绝 resume | rejected |
| 非法审批 `"false"` | pydantic ValidationError，state 不变可重答 |
| 完成后重复提交 resume | 仍 completed（终态不变） |
| 错/不存在 thread_id resume | 原 thread 状态不变、目标未恢复、原 thread 仍可恢复 |
| 跨用户 get_task / decide | PermissionError，对方状态不变 |
| 多 thread 隔离 / 帧数 | 互不污染；同 thread 两次 invoke `get_state_history` 帧数 >= 4 |
