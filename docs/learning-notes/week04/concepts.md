# 理论知识

## Day 1：ReAct 与 Agent Loop

**ReAct 的价值在于让 Reasoning 和 Acting 互相纠错——行动给推理提供真实反馈，推理给行动提供全局规划**

### ReAct四要素

| Thought      | 模型根据message产生的思考            | role：assistant的content或推理中 |
| ------------ | ------------------------------------ | -------------------------------- |
| Action       | 模型主动调用已给工具                 | role：assistant带有tool_calls    |
| Observation  | 工具调用结果                         | role: tool，带tool_call_id       |
| Final Answer | 模型根据工具结果和已知知识产生的输出 | 不带tool_calls的assistant        |

### **文本式 ReAct vs 结构化 Tool Calling**

文本式ReAct当生成的推理或act中出现对应关键词时本地解析输出时无法区分；结构化Tool Calling在本地解析时能够明确区分什么是推理什么是act。结构化受益的是调用方程序

### **Agent Loop 的退出条件**

```python
for step in range(max_step):   
    message = model.chat(input, tool)
    if message.tool_calls is None:
        return message.content
    else:
        # 执行工具，将工具结果追加到上下文传给模型
```

退出条件

- 模型传回的回复中不带有tool_calls
- 模型调用工具次数到达设置的上限直接中断

### **max_steps**

如果没有设置最大执行次数，模型会无限循环调用工具，消耗token但是不会输出结果，为此需要在代码中增加限制，在达到限制次数后代码直接返回最后一次输出，或者再调一次**不传 tools 参数**的模型做总结

## Day2: DeepSeek Tool Calling

LLM不调用函数只输出"我要调用X，参数是()"的结构化JSON；Tool Calling与普通对话的区别是"程序读的Vs给人读的"

### tool参数三要素

| name        | 工具对应的函数名称                    |
| ----------- | ------------------------------------- |
| description | 工具功能描述，决定llm什么时候调用工具 |
| parameters  | 工具需要的参数类型以及参数含义        |

JSON Schema是输出格式合同但不会对模型输出格式校验，输出校验还是得由本地去负责

### 一次工具调用消息

| user消息                    | {'role':'user', 'content': ''}                       |
| --------------------------- | ---------------------------------------------------- |
| assistant消息(带tool_calls) | {'role':'assistant', 'tool_calls':}                  |
| tool消息(带tool_call_id)    | {'role': 'tool', 'tool_call_id':前一次的assistant的} |

- 丢失 assistant 的 tool_calls 消息(只剩 content)→ 无报错，但“已决定调工具”的记录消失，语义退化为普通对话；
- tool 消息存在但找不到对应的 assistant tool_calls → 服务端 400。 

### 三层模型

```python
数据流方向：模型--->本地
JSON 字符串(arguments) → json.loads() → dict → func(**dict)
```

最外层由`ChatCompletionMessage` 对象(属性访问、可原样回传)包装

### **Observation 可信度**

工具结果是本地执行返回的，模型不会去检验工具执行结果真实性由程序100%负责


## Day 3：Tool Registry 与 Tool Executor

### 职责分离

| 类 | 职责 | 对接谁 |
| --- | --- | --- |
| ToolRegistry | 工具花名册：注册、查询、导出模型菜单 | LLM（菜单）、Agent（查询） |
| ToolExecutor | 操作员：按名字取函数、解析参数、调用、兜异常 | Agent Loop |

### 两种契约：什么时候抛错、什么时候返回空值

- 查询未命中（get_tool 查不到）→ 返回 None。这是运行时常态（可能来自模型乱说），由调用方判断处理。
- 重复注册（register 同名）→ 抛 ValueError。这只可能是程序员自己写错代码，必须当场快速失败，静默覆盖会把 bug 藏到运行时。

一句话判据：**调用方能处理的运行时常态 → 返回空值；程序员自己的 bug → 快速失败。**

### 错误也是 Observation

Executor 工具执行失败时不抛异常，而是返回 `{"success": False, "error": ...}`。原因：

1. Agent Loop 不应该因为一次工具失败而死；
2. 失败信息本身就是模型可用的反馈——"除数为 0" 返回给模型，它会向用户解释错误而不是程序崩溃。

和 Day 2 的结论对上：模型不验证工具结果，Observation 的真实性由程序负责；反过来，程序也不替模型消化失败，把错误如实交给模型。

### 单一事实源

Schema 在 Registry 里只存一份，get_tool_schemas()（给模型的菜单）和 get_tool()（本地执行）都从它派生。存两份，改工具时忘改一处，"模型看到的工具"和"实际存在的工具"就会不一致。

## Day 4：LLMClient 与单次工具调用

### 职责边界

LLMClient 只做一次 HTTP 请求/响应：组装 kwargs → create → 返回 choices[0].message。不执行工具、不管理循环。

分层的依据**不是**"工具在本地"，而是**每个模块只有一个变化的理由**：换模型动 LLMClient，改校验动 Executor，改终止策略动 AgentLoop。判断职责分得好不好，就看"改 A 会不会被迫动 B"。

### Thought 的真实形态：reasoning_content

DeepSeek 响应中出现了` reasoning_content` 字段——模型思考过程的实物。两条规则：

1. 只看不依赖：行为契约字段是 `tool_calls`，`reasoning_content `不保证存在（不同模型/模式）；
2. 不解析它做逻辑判断。

Action 的契约形态是` tool_calls `字段；Thought 可能以` reasoning_content `出现，但不作为程序依赖。

### 模型守约是概率，不是保证

参数校验永远不能省，Schema 降低违约概率但不保证不违约。

### 收尾调用不传 tools 的语义

`llm_with_tool` 最后一次 `llm.chat(messages)` 不带 tools = **强制总结模式**：模型只能基于已有结果生成文字回复，不可能再发起调用。这个选择把当前版本焊死在"最多一轮工具调用"。如果传了 tools，模型可能再次调用工具，而单次版没有循环去承接——承接多轮的就是 Day 5 的 AgentLoop。

### Observation 升级：信封回传

tool 消息的 content 用 `json.dumps `序列化**整个字典** {"success", "result"/"error"}，而不是裸结果——Observation 自带状态语义，模型显式看到成功/失败标志。原则不变：回传给 API 的内容一律是 JSON 字符串（ensure_ascii=False）。

### 错误也是 Observation

"计算 100/0" → div 抛 ValueError → Executor 包成错误信封 → 模型基于它组织出"除数不能为 0，数学上无定义"的回答。模型的 reasoning 显示它明知除零无定义，仍然选择先调工具（"Let's just call it and see"）——**Acting 给 Reasoning 提供真实反馈**的活案例，ReAct 的核心价值第一次在自己代码里亲眼见到。

## Day 5：AgentLoop 多轮工具调用

### 单次版在多步任务上的失败模式：格式泄漏

把"先算 100+200 再乘 3"喂给Day 4单次版（收尾不传 tools），模型没有像预测那样"自己算出 900"，而是把**内部的工具调用标记语法（DSML）当成文本吐了出来**——因为它的推理判定还需要行动（reasoning 里算对了 900，计划是 add(300,300)），但这次请求没有 tools 参数，tool_calls 通道不存在。

三个结论：

1. "收尾不传 tools"只在**模型已无行动需求**时安全；多步任务上它会逼模型在"想行动却没有通道"的状态下输出未定义行为；
2. tools 参数不只是菜单，**它是约束输出格式的合同**——不提供合同，模型行为没有边界。
3. 单次版的失败不是"答案错"，是"架构能力不够，行为不可预期"——这就是 AgentLoop 存在的理由。

### AgentLoop 的三个退出语义

- **正常退出**：某轮响应没有 tool_calls——模型自己决定"活干完了"，每轮都带 tools，从不强行收尾；
- **耗尽兜底**：max_steps 次内模型一直在调工具 → 循环结束后再调一次**不带 tools** 的模型做总结。和单次版收尾是同一个动作，但位置完全不同：兜底时 messages 里已经躺着多轮 Observation，总结有据可依；单次版收尾时模型可能还想行动，没有依据；
- **State 每次运行新建**：两次不同对话的上下文不能混，混了互相干扰。State = 过程数据（messages/step/工具记录，变的），构造参数 = 策略配置（max_steps，定的）——api_key 属于后者且永不入 State。

### 每个 tool_call_id 必须恰好一条 tool 消息回应

assistant 的 tool_calls 消息 append 进历史后，它声明的每一个调用都必须有配对的 tool 消息——**无论执行成功与否**。json.loads 解析失败也要照样 append 带 tool_call_id 的错误信封，否则下一轮请求服务端 400。错误依然是 Observation，程序不崩，模型拿错误继续工作。

### 工具组合（tool composition）

实测"先算 100+200 再乘 3"，注册表里只有 add 和 div：模型自己推理出"乘法用连续加法实现"，连调 add(100,200)、add(300,300)，输出 900。**模型用原始工具组合出缺失的能力**——Acting 给 Reasoning 提供真实反馈之后，Reasoning 反过来规划下一步行动，ReAct 的完整闭环第一次在自己代码里出现。

### 门面模式（Facade）

Agent 类的存在意义 = 组装接线 + 对外唯一入口：构造器里完成 client/registry/executor/loop 的连接和工具注册，对外只暴露 run(user_input)。调用方不需要知道内部有几个类。判据还是那句话：接线逻辑收进一个构造器 = 组装方式的单一事实源。


## Day 6：三个工具与综合测试

### 信任边界（Trust Boundary）

模型传来的参数永远按"不可信输入"处理。凡涉及**资源访问范围**的决定（搜索根目录、可访问路径、能否联网），必须钉死在代码里；Schema 只描述"可以传什么"，代码决定"允许什么"。file_search 的 SEARCH_ROOT 用 Path(__file__) 锚定而不是参数传入——模型连"根在哪"都不该知道（它也不清楚本地文件架构）。

### 工具宜精不宜多

模型靠 description 区分工具，描述高度相似的工具摆在一起，选择成本和误选率都上升。一个语义完整的工具 > 四个碎片工具。内部用 dict 把 operation 映射到函数（策略表，不用 if/else 排比）。

### 错误信息的质量决定 Agent 的行为质量和成本

**工具作者写给模型的每一条错误信息，都是发给模型的指令。**错误要：说人话、可操作、类型明确（Executor 的 f"{type(e).__name__}: {e}" 就是为这条服务的）。

### 自主重试与诚实上报

这一切不是代码里写的逻辑，是"错误即 Observation + max_steps 兜底"架构自然涌现的行为。同时看清代价：4 轮重试 = 4 轮 API 费用，max_steps=5 恰好兜住第 5 轮总结。**重试风暴是真实成本**——清晰错误信息能大幅降低它。

### 真实反馈改变模型策略

工具描述变了，模型策略跟着变。description 是模型行为的遥控器。