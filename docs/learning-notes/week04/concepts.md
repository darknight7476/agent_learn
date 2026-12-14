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
