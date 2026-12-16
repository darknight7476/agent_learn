# 问题、错误和解决方案

## Day 1：ReAct 与 Agent Loop

### 1. 伪代码里 message / messages 混用

- 现象：Agent Loop 伪代码写成 `if message.tool_calls is None: return messages.content`——判断用的是单数 message，返回用的是复数 messages，且第一次还把 `tool_calls` 写成 `tool_call`、`content` 拼成 `contetn`。指出后修了判断和字段名，返回处又犯一次。
- 原因：脑子里还没把「列表 = 完整对话历史」和「单条回复 = 本轮模型返回的那个对象」分开。两个东西在 Agent 代码里同时出现：messages 是传给模型的输入，message 是模型这次返回的结果之一。
- 教训：变量命名单复数不是风格问题，是语义问题。单复数写混的地方，就是列表和元素没分清的地方。这个坑在周五写 loop.py 时还会出现，届时是真实 bug。

### 2. "通过钩子直接控制模型"——把终止想成了对模型的操作

- 现象：回答"模型无限调用工具怎么办"时，说在工具前设计数器、到次数后"通过钩子直接控制模型"。
- 原因：把 while 循环想象成模型在执行。实际上循环跑在自己的 Python 进程里，模型在一次 HTTP 请求里收消息、吐回复、连接就结束，它不知道计数器的存在，也没有任何通道往模型里"插钩子"。
- 解决：达到 max_steps 时是**自己的代码不再发起下一次请求**（循环自然结束），可选收尾是再调一次不传 tools 参数的模型让它总结（这次调用也花 token）。终止 = 停止发请求，不是命令模型停下。
- 教训：Agent 的控制权始终在调用方程序手里；模型是"被请求的服务"，不是"被操控的进程"。

### 3. max_steps 出口口头答对、画图时漏掉

- 现象：口头解释退出条件两条都在，手绘流程图只标了"max-step 未耗尽"的回边，耗尽后去哪的出口没画。
- 原因：脑子里的知识和能画出来的不是一回事；图上少一个框，暴露的是流程里这一步没有被真正固定下来。
- 教训：手绘流程图是检查理解完整性的手段，不是交付物。画完对着图口述一遍才算数。

## 经验沉淀

- 文本式 ReAct vs 结构化 Tool Calling：结构化受益方是调用方程序——字段固定、不用解析自然语言、参数是可校验的 JSON。本质是"给程序消费的数据"和"给人看的文本"之分。
- 参数是 JSON 字符串，需要 json.loads() 才能变成 Python 字典；Observation 必须以 role: tool 消息、带 tool_call_id 回传。


## Day 2：DeepSeek Tool Calling

### 1. JSON Schema 是合同，不是校验器：模型违约传字符串

- 现象：tools 里 parameters 明明定义了 `"a": {"type": "number"}`，模型返回的却是 `arguments='{"a": "200", "b": "100"}'`——类型是字符串。
- 原因：API 服务端不校验工具参数类型，Schema 只是给模型的输出格式约定；模型偶尔违约，错误直接流进 Python 函数（字符串相加会变成 "200100"）。
- 解决：Day 3 在 ToolExecutor 里自己做参数校验（类型检查是它的职责之一）。
- 教训：模型的一切输出都当不可信输入处理；Schema 降低违约概率，但不保证不违约。

### 2. 丢失 assistant tool_calls 消息：无报错的破坏 vs 无主 tool 消息的 400

- 现象（实验 A）：把 assistant 消息替换成 `{"role": "assistant", "content": str(message)}` 后再请求——不报错，但模型发起了一次全新的 tool_call（id 变了），对话退化成普通聊天后重新决策，多花一次调用。
- 现象（实验 B）：保留假 assistant 消息、追加带原 tool_call_id 的 tool 消息——400：`Messages with role 'tool' must be a response to a preceding message with 'tool_calls'`。
- 原因：API 只校验单条消息的结构合法性和跨消息的配对一致性（tool 消息必须向前找到带 tool_calls 的 assistant 消息）；它不管语义上模型是否"已经决定过"。实验 A 的两条消息各自合法所以放行，破坏发生在语义层。
- 解决：assistant 的 tool_calls 消息原样 append（SDK 对象不转换），tool 消息用对应 call 的 id 配对。
- 教训：没有报错 ≠ 没有破坏；配对机制由服务端强制，正反两面都要亲手验过才真正理解。

### 3. 手写 Observation，模型照单全收

- 现象：demo 里 tool 消息的 content 是手写的 "300"，模型立刻自信地回答 200+100=300。
- 原因：模型不验证工具结果的真实性，Observation 是什么它就信什么。
- 解决：Day 2 demo 允许手写（官方示例同样写死 "24℃"），真实执行交给 Day 3 的 ToolExecutor。
- 教训：Observation 的真实性 100% 由调用方程序负责；模型对工具结果的"信任"是无条件的。

### 4. uv run 构建失败

- 现象：uv run 直接报错要求 src 布局的包模块；uv 环境装好了却没被使用。
- 原因：两件事。①uv init 默认把项目建成可安装的包（build-backend = uv_build），每次 uv run 都要先把项目安装成模块，应用型项目没有 src 目录必然失败；②跑脚本时没用 uv run，解释器落回了 conda。
- 解决：pyproject.toml 末尾加 `[tool.uv]` + `package = false`（与第 1-3 周项目做法一致）；目录 example/ 改名 examples/；之后一律 `uv run python ...`。
- 教训：项目 ≠ 包——包是需要被安装的库（src 布局 + 构建后端），项目只是代码目录（只需要依赖管理）。读 traceback 先读最后一行，SDK 的调用栈只是错误的运输路线。


## Day 3：Registry / Executor 与环境排查

### 1. 同机双 pytest + 入口脚本差异："配置明明生效了却跑不起来"

- 现象：裸 pytest 报 `No module named 'app'`；加了 `[tool.pytest.ini_options] pythonpath = ["."]` 后，`uv run python -m pytest` 能跑，`uv run pytest` 和裸 pytest 依然报同样的错。提示符一直挂着 conda 的 (agent)。
- 排查证据：.venv 的 Python 裸 import app 成功；.venv 的 pytest --co 收集 5 条成功；conda 里也装了 pytest 9.2.0（版本号相同，--version 无法区分环境）；.venv 以 conda 的 python 为基底建，所以 traceback 里标准库路径显示 conda——这是噪音不是证据。
- 原因：`python -m pytest` 会把当前目录放进 sys.path 首位（语言级保证）；`pytest` 入口脚本把 Scripts 目录放首位，当前目录不在 sys.path。且实测入口脚本方式下 pythonpath ini、PYTHONPATH 环境变量、-o 覆盖全部失效（pytest 9.2 入口脚本的怪癖，原因未深挖）。
- 解决：本项目统一 `uv run python -m pytest -v`；判断"哪套包在跑"看 traceback 里 **site-packages 段**（conda: D:\conda\envs\agent\... vs .venv: ...\agent-engine\.venv\...），标准库路径只说明基底解释器。
- 教训：环境问题先侦察后动手——`uv run python -c "import sys; print(sys.executable)"` 十秒回答"我在哪跑"，不凭感觉改配置；一条规范命令消灭所有噪音。

### 2. 异常对象不能用 == 比较

- 现象：`assert e == ValueError('add工具已存在')` 恒为 False，即使消息一字不差。
- 原因：异常对象比较的是身份不是消息内容。
- 解决：`with pytest.raises(ValueError, match="已存在"):` 包住预期抛错语句。
- 教训：比较值用 ==；验证"抛没抛、抛的是什么"用 pytest.raises + match。