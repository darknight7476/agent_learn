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

### 延伸（未实现，记下方向）

- pytest fixture 消除测试里重复的"建 registry + 注册"样板；
- 参数校验放在注册边界还是执行边界，各牺牲什么；
- Executor 的 str(e) 丢失异常类型，应改成 f"{type(e).__name__}: {e}" 让 Observation 保留类型信息。