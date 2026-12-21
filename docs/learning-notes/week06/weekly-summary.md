# 本周总结

### 验收数据

- pytest：含隔离 / 审批 / 非法输入 / 错 thread / 帧数
- SQLite 重启恢复：两个独立进程；data/checkpoints.db 45,056 字节，checkpoints 11 行 / writes 39 行；thread1 拒绝→rejected，thread2 批准→completed
- 真实多轮对话（chat_memory_demo）：第二轮答对「小明」，prompt_cache_hit_tokens 128→256
- 源码锚点：langgraph-checkpoint 4.4.1（_loop.py L1929 put / L1933 get_tuple）；types.py interrupt L1095-1121、Command L906/L930；pytest 9.2 findpaths.py L160
- 笔记：concepts / problems / source-code-reading / implementation / weekly-summary 五件套齐

### 知识问答

1. 短期记忆和长期记忆的区别是什么？Checkpointer 和 Store 分别解决什么问题？

   答：短期记忆存储当前线程的快照，长期记忆存储跨会话级的要求。

   Checkpointer解决短期记忆，Store解决长期记忆。

   > 短期记忆是整条 thread 的 **State 快照**，不只是消息，还包括 task_status、approved 等；Store 按 `namespace + key` 跨 thread 存偏好/事实。
   >
   > 口诀：**Thread 内靠 Checkpointer，跨 Thread 靠 Store**。

2. State、Checkpoint、Thread 三者的关系？为什么 checkpoint 在 super-step 边界写入，而不是节点中间写？

   原答案：Checkpoint保存单个Thread的State等快照，***因为checkpoint保存的是用来恢复的快照，在节点中间写不能保证前面内容都在***

   改成：节点返回后 Reducer 才合并，super-step 边界才有一份完整一致的 State；边界快照保证原子性与一致恢复点。

   >关系：Thread = 一条 checkpoint 序列（git 分支）；Checkpoint = 某一时刻 State 快照（commit，含 values/next/待办中断）；State = schema + 当前值。
   >
   >原因：节点返回后 Reducer 才合并，super-step 边界才有一份完整一致的 State 可提交；节点执行中写快照会得到半成品、与合并结果不一致。边界快照保证**原子性和一致恢复点**（含中断待办）。

3. thread_id 和 user_id 有什么区别？「thread_id 唯一」为什么不等于权限隔离？

   答：thread_id用来标识会话，user_id标识用户，一个用户可以对应多个会话。thread_id唯一只能保证会话唯一与权限无关

   >Checkpointer 只按 thread_id 查找，不校验归属——raw graph 里知道别人暂停中的 thread_id 就能直接 `invoke(Command(resume=...))` 恢复其任务。所以权限校验必须在服务层，如 TaskService。

4. interrupt() 为什么不能用普通函数返回值实现暂停？请描述从 invoke 到 interrupt、Command(resume=...) 恢复的完整流程。

   原答案：***因为框架在返回时会增量更新State，污染快照。***invoke->interrupt->\__interrupt__->人类批准->Command(resume=)->作为interrupt返回值->继续

   改成：普通 return 表示节点完成、引擎会继续合并路由，无法表达“停在函数中间”；函数返回后调用栈/执行位置无法持久化（不能序列化 continuation），checkpoint 只存 State；所以要抛异常 GraphInterrupt，恢复时节点从头重跑。

   > 原因：普通返回值表示节点已完成，引擎会合并增量并继续路由，无法表达“停在函数中间”；函数 return 后调用栈、局部变量、执行位置即销毁且无法持久化（Python 不能序列化 continuation）；checkpoint 只保存 State 快照，不保存执行现场。所以要用**异常**：`interrupt()` 抛 `GraphInterrupt` → 引擎捕获、写待办中断快照 → 返回 `__interrupt__`；恢复时同 thread_id 重入节点**从头跑**，`interrupt()` 这次从 scratchpad 取 resume 值并返回

5. interrupt() 恢复时为什么节点要从头重新执行？这对节点里的外部副作用有什么要求？

   原答案：因为快照保存的前一步执行完后的结果，***外部副作用要保证被@task修饰***

   改成：要求是**幂等**（幂等键/去重）或把副作用移到 `interrupt()` 之后；`@task` 不能替代幂等性。

   >原因：快照只保存 super-step 边界的 State，不保存调用栈/执行位置，所以只能从头重跑。副作用要求：`interrupt()` **之前**的外部副作用恢复时会再执行一遍，所以必须幂等（幂等键/去重）或移到 `interrupt()` 之后。不是“必须被 @task 修饰”。`@task` 是 LangGraph functional API（及任务化）的装饰器，不能替代幂等性；即使包成 task，恢复时该节点仍会重跑，副作用仍可能重复。

6. Command 的 resume 和 update 有什么区别？

   答：resume是作为返回值，update是更新State

   >`Command(resume=...)` 把值交给被中断节点的 `interrupt()` 作为返回值继续执行；`Command(update=...)` 直接修改 State。

7. 为什么审批字段要用 StrictBool 而不是 bool？非法 resume 后状态会怎样？

   原答案：***因为bool只能判断标准False,strictBool能够把'false'等作为错误抛出***

   改成：Python `bool("false") == True`；Pydantic 宽松 `bool` 会把 `"false"/"no"/"0"` 强转为 False 并接受；`StrictBool` 只接受真布尔，其余抛 `ValidationError`；非法 resume 后 nothing saved，原 thread 仍停在审批

   >Python 内置 `bool()`：非空字符串 `"false"` 是 `True`；
   >
   >Pydantic 宽松 `bool`：会把 `"false"`、`"no"`、`"0"`、`0` 强转成 `False` 并接受（不抛错）；`"true"` 也会变 `True`，客户端任意字符串可能被悄悄接受；
   >
   >`StrictBool`：只接受真正 JSON 布尔值（`True`/`False`），字符串、数字全抛 `ValidationError`。 非法 resume 后：校验发生在恢复重入节点、执行 `interrupt()` 内部 `_validate_resume`时，抛 `pydantic.ValidationError`；nothing saved，原 thread 仍停在 approval，可用合法 resume 重新回答。

8. 为什么节点不能原地修改 State（如 state['messages'].append(...)）？「节点只交增量」是什么意思？

   原答案：***因为原地修改会导致checkpoint被后面的state污染，节点每次只返回有修改的消息部分***

   改成：入参是共享引用，原地改绕过 Reducer 提交路径，造成内存视角和快照视角不一致；节点应只返回增量 dict、不改入参。

   >原地改 + `return {}` → checkpoint 干净，但下游节点已看到脏数据（内存视角与快照视角对不上）；原地改 + 返回同一对象 → 脏数据经 Reducer 进快照。核心：入参是共享引用，原地改绕过 Reducer 提交路径，行为依赖框架实现/序列化时机；重放/重启后未提交修改消失。“节点只交增量”= 返回 `{要改的字段: 新值}`，入参只读，框架按 Reducer 合并成新 State 再写快照。

9. InMemorySaver 和 SqliteSaver 的真正区别是什么？两次独立进程重启恢复实验是怎么做的？

   答：InMemorySaver持久化只有单个进程，SqliteSaver是硬盘级持久化，用SqliteSaver作为checkpointer然后运行中断前，再运行中断后

   >两个独立脚本/进程：进程 1 `create` 建图连 SqliteSaver(invoke 初态到 interrupt、打印 `__interrupt__`、退出，写 db)；进程 2 `restart` 新进程重新连同 db 路径、重新 build 图、同 thread_id、发 `Command(resume=...)`（不重传初态）→ thread1 rejected / thread2 completed。

10. TaskService 的权限层是怎么设计的？_owners 内存态有什么已知限制？

   答：单个thread_id对应一个user_id，进程结束后_owners消失,再次运行失去原来的映射表，权限管理失效

>`create_task` 检查占用并登记 owner；`get_task`/`decide` 校验 `_owners[thread_id] == user_id`，不匹配 `PermissionError`；raw graph 不做权限。`_owners` 内存态：重启后为空 → `get_task` 可能 KeyError、`create_task` 可能把已有 checkpoint 的 thread 重新分配给新用户；生产需把 thread→owner 落库。

### 复盘问题

1. 这次真正掌握了什么？

   答：checkpointer如何通过框架实现上下文、快照，中断-恢复、权限管理TaskService

2. 哪些内容仍然依赖提示才能完成？

   答：源码部分、test函数

### 第 6 周验收清单

- [x] 能够解释短期记忆和长期记忆的区别
- [x] 能够解释 State、Checkpoint、Thread 的关系
- [x] 能够独立定义 LangGraph AgentState
- [x] 能够使用 thread_id 实现多轮对话
- [x] 能够使用 get_state 查看状态
- [x] 能够使用 get_state_history 查看历史快照
- [x] 能够使用 SQLite 保存 Checkpoint
- [x] 能够使用 interrupt() 暂停执行
- [x] 能够使用 Command(resume=...) 恢复执行
- [x] 能够实现人工批准和拒绝
- [x] 程序重启后能够恢复暂停任务
- [x] 能够通过 pytest 验证多用户隔离

### 遗留清单

- [ ] README 更新（Features / Installation / Run / Tests）
- [ ] TaskService._owners 内存态限制写入 README（生产需落库）
