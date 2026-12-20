# 问题、错误和解决方案

## Day 1：SimpleMemory

### 1. get_recent 没实现截取，错误输出被标成「正常」

- 现象：`get_recent('thread_a', 1)` 打印出 2 条消息，输出旁标注「n正常打印」；n=4 打印全部是对的，但那是碰巧。
- 原因：函数只做了 n=0 / 负数判断，截取逻辑没写——`result = self.histories[thread_id]` 原样返回整个历史；核对输出时没对照预测，把不符合预期的结果解释成了符合。
- 解决：`result[-n:]` 只取最后 n 条；改后 n=1 只出 1 条。
- 教训（升级⚠️：week05 复盘已点名「预测与实际不对齐」，第 2 次同类）：每行输出旁边先写预期，不一致当场标 ❌，不解释成符合。

### 2. n=0 返回 None——返回类型不一致

- 现象：get_recent 有时返回 list 有时返回 None，调用方每次都要判 None。
- 原因：把「没有值」表达成了另一种类型，在接口里埋雷。
- 解决：统一返回 list（n=0 → `[]`）。不能靠 `result[-0:]` 实现：Python 里 `result[-0:] == result[0:]` 返回全部，必须提前返回。
- 教训：函数返回类型永远一致；边界值 0 在切片语义里有陷阱。

### 3. 读不存在的 thread_id 会静默创建幽灵线程

- 现象：get_recent 一个不存在的 thread_id，不报错，但 histories 里多出一个空线程。
- 原因：`defaultdict(list)` 的读访问 = 自动创建；typo 的 thread_id 静默通过，之后遍历 keys / 序列化 / 统计全带上它。
- 解决：读操作用 `self.histories.get(thread_id, [])`；写操作继续依赖 defaultdict 自动创建。
- 教训：defaultdict 的自动创建对写是特性，对读是 bug 温床。

## 经验沉淀

- 口诀沿用：先侦察（证据/行号/最小探针）→ 预测 → 运行 → 对比。新增：review 的确认标准是「重跑后的输出」，不是「我说改好了」。
## Day 2：checkpoint_demo

### 2. 「json 序列化」实际是 msgpack

- 现象：预测写「json 序列化报错」，实际报错 `TypeError: Type is not msgpack serializable`（ormsgpack.packb）。
- 原因：类名 JsonPlusSerializer 带偏了——类名 ≠ 编码格式。
- 教训：报错原文读最后一行，格式词（msgpack/json/pickle）要记准，Day 6 排查 SQLite 报错靠它。

### 3. open("../README.md") FileNotFoundError——相对路径按 cwd 解析

- 现象：从项目根 `uv run`，`../README.md` 指到 projects/ 下不存在；报错炸在节点 h 内部（FileNotFoundError），而不是 put_writes。
- 原因：相对路径以进程 cwd 为基准，不是脚本文件所在目录。
- 教训：同一段代码两次报错形状完全不同（节点层 vs 持久化层）——**炸点位置即层次**，这是定位问题的第一线索。

## 经验沉淀

- 「先预测（写进注释）→ 运行 → 对照」在报错预测上同样有效：TODO 5 的预测「h 跑完才报错」命中，报错类型用词偏差被对照抓出。

## Day 3：隔离测试与配置谜案

### 1. 「隔离」断言没测隔离——量词反了

- 现象：assert any(m.content != '我是小b')——只要有一条消息不是 b 的内容就通过，a 被污染一半时照样绿，**永远为真**。
- 原因：any(≠) 和 all(≠) 量词方向写反；且用的是 invoke 返回值（本次运行结果），不是 get_state 从 checkpointer 读回的存档。
- 解决：get_state(config_a) + all(...)——断言前自问「如果真的污染了，这条会挂吗？」
- 教训：**断言要能证伪**；测隔离就要制造污染场景看它挂不挂。

### 2. 数帧 bug：用「最新帧消息条数」冒充「帧数」

- 现象：for s in history: count = len(s.values['messages']); break——第一帧就是最新状态（4 条消息），assert count==4 碰巧为真；只保存 1 帧的坏实现下照样通过。
- 解决：sum(1 for _ in graph.get_state_history(config)) >= 4 数生成器；旧的误导断言删除。
- 教训：**测试注释说 A、代码测 B** = 最危险的测试；「碰巧绿了」的测试比失败的测试更有害。

### 3. pytest 9.2：[tool.pytest.ini_options] 单数被静默忽略（配置谜案，完整破案）

- 现象：markers 明明注册，pytest 报 UnknownMarkWarning；且 configfile 显示 pyproject.toml，看起来一切正常。
- 证据链：① BOM 无 ② tomllib 能解析出配置 ③ -o 覆盖后 --markers 可见 ④ 文件注册不可见 → pytest 在读文件但没应用 ini_options。
- 定位：读安装版源码 _pytest/config/findpaths.py L160——config.get("tools", ...) **复数**；实验对照 [tool.pytest.ini_options]（单数）0 vs [tools.pytest.ini_options]（复数）1。
- 解决：pyproject 改 [tools.pytest.ini_options] + asyncio_default_fixture_loop_scope = "function"；重跑 6 passed 零警告。
- 教训：**配置类问题的报错不指向原因**——只有「看起来正常但不生效」。方法论：最小复现（干净室对照实验）+ 读安装版源码 + -o 覆盖对照。注意干净室实验本身要排除环境干扰（第一次在沙箱 /tmp 里跑，pytest 因找不到临时目录崩溃，三个 0 全是无效数据）。

## 经验沉淀

- 版本升级是配置语义的隐形杀手：升级后所有「看起来生效的配置」都值得用一条命令验证（如 --markers）。

## Day 4：Interrupt 理论批改

### 1. 锚点正确但机制答错：resume vs update

- 现象：问“resume payload 怎么变 interrupt() 返回值”，答“update”。
- 原因：Command 的 update 字段是改 State 的，resume 才是恢复中断的——混了两个字段。
- 根因：types.py L1095-1109——interrupt() 先查 scratchpad.resume：有 → return validated；没有 → raise GraphInterrupt（L1111）。同一个函数两种行为。
- 教训：Command(resume=x) 恢复中断；Command(update=x) 改 State 后继续。
## Day 4 收尾：三道问题的批改

### 1. 多个 interrupt 的匹配：✅ 方向对，补机制

- 现象：答“两个中断会创建 2 个不同的 id”，对。
- 补充：恢复取值按 idx 顺序消费（scratchpad.resume[idx]），id 用于跨任务定向 resume。

### 2. ❌ 错 thread_id resume：“图会从头开始跑”——实测是静默新建暂停线程

- 现象：resume 用 t2/t3（不存在/错误的 thread），不报错，返回新的 `__interrupt__`；原 t1 仍停在审批点。
- 原因：get_tuple 按 thread_id 查 checkpoint 查不到 → 没有待办中断 → resume 值没有匹配对象 → 全新执行又撞 interrupt() 再暂停。
- 教训：**错 thread_id ≠ 报错**；真实风险是“任务永远挂起、人以为批准了”。Day 6 测试断言：原 thread 仍 waiting_approval + 新 thread 处于 interrupt。

### 3. ⚠️ 拦截位置对，理由错：混淆 Python bool() 与 Pydantic bool

- 错因：答“普通 bool 只有 int 0 才能判 false”——那是 Python 内置 `bool()` 的规则；Pydantic 的 lax `bool` 会把 `"false"`、`"no"`、`"0"`、`0` 全强转成 False 并接受。
- 正确：用 `StrictBool` 只接受真正的 JSON 布尔值；其它一律 ValidationError（L1099/L1106 的 `_validate_resume`）。
- 附带：失败时 nothing is saved，可重新回答（`is_invalid_resume`）。

## Day 5：人工审批实现

### 1. test 用 except Exception 吞异常

- 现象：try/except 包住非法 resume，没断言异常类型和失败后状态；第一次 invoke 的 __interrupt__ 也没断言。
- 修法：pytest.raises(ValidationError) + get_state 断言 approved is None + 再 resume True 断言 completed；加 assert result['__interrupt__'] is not None。
- 教训：异常测试要断言具体异常类型 + 副作用未发生（get_state 验证 nothing saved）。

### 2. 状态命名不一致 waiting_approved vs waiting_approval

- 现象：plan_node 写了 waiting_approved，计划是 waiting_approval。
- 修法：统一 waiting_approval，测试断言一起对齐。
- 教训：状态枚举先定再写，避免不同文件各写各的。


## Day 6：持久化、隔离与异常测试

### 1. sqlite3.OperationalError: unable to open database file

- 现象：`SqliteSaver.from_conn_string("data/checkpoints.db")` 连接失败。
- 原因：① SQLite 不会自动创建父目录（data/ 不存在）；② 相对路径按 cwd 解析（从 examples 跑 `../data/...` 才成立，从项目根跑就指到 projects/data/）。
- 解决：先创建 data/ 目录；脚本用 `Path(__file__)` 基准拼 db 路径；确认运行 cwd。
- 教训：与 Day 2 `open("../README.md")` 完全同类——路径永远看 cwd，不看脚本位置。

### 2. 测试断言写错对象 config_a → config_b

- 现象：`taskservice.decide('2','2',False)` 后断言 `graph.get_state(config=config_a)... == 'rejected'`，实际 config_a 已 completed。
- 原因：复制粘贴改漏了 config 变量。
- 教训：多用户/多线程测试里每个断言都问一句“这个 config 是谁的”。

### 3. 错 thread 测试依赖 KeyError

- 现象：`with pytest.raises(KeyError)` 测错 thread_id 恢复——实际 KeyError 来自新线程 plan_node 读 `state['task']` 缺键，不是框架“线程不存在”的明确错误；若 plan_node 用 `.get()` 就会变行为。
- 修法：改为断言状态不变（原 thread 仍 waiting_approval、approved None、interrupts=1；目标 thread 未 completed；原 thread 仍可恢复 completed）；`assert exp.type is ...` / 未用的 exc_info 删除。
- 实测记录：错 thread resume → KeyError: 'task'；原 thread 不变；新 thread 留下 partial checkpoint（values {'messages': []}, next=('plan',)）；而已存在且暂停的 thread 直接 resume 会成功 → completed（说明权限必须在服务层）。
- 教训：断言业务结果（状态不变），别断言实现细节的异常类型。

### 4. create_task 初始 State 缺字段

- 修复了 approved=None；仍建议补 plan=""、task_status="pending"、task_result=""——否则完成后才能读到的 task_result 在创建后查询会 KeyError。

### 5. 权限层 _owners 是内存态

- 进程重启后权限层丢失：get_task KeyError；create_task 可能把已有 checkpoint 的 thread 分配给新用户。
- 当前教学演示可接受，生产需落库（任务表 owner 字段）

## 经验沉淀

- 安全边界永远在服务层：raw graph 只认 thread_id，恢复/读取别人的 thread 完全可行。
- 测试断言业务状态，不断言偶然异常；每个断言先问“如果行为错了，它会挂吗”。
- 环境/路径类坑本周反复出现：conda vs venv、PyCharm 解释器、cwd 相对路径、data/ 目录不存在——统一运行方式（uv run / .venv）后一次性消掉。
