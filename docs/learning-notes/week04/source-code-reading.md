# 源码阅读:OpenAI SDK 与 LangChain Tools

## 一、OpenAI SDK

- [chat_completion_message_tool_call.py](https://github.com/openai/openai-python/blob/main/src/openai/types/chat/chat_completion_message_tool_call.py)
- [chat_completion_message.py](https://github.com/openai/openai-python/blob/main/src/openai/types/chat/chat_completion_message.py)

### 1. Function.arguments 声明为 str——SDK 在传输层放弃校验

- 结论:SDK 是**运输工**,类型声明为 str 的意思是"忠实搬运 API 返回的字节,不解释内容"。校验责任完全转给调用方(我们的 Executor)。
- 呼应 Day 2 实测:Schema 是给模型的合同不是校验器,模型违约传字符串时 SDK 原样送达——在 SDK 源码层面确认了"校验是调用方的职责"。
- 对照:我们 Executor 的 f"{type(e).__name__}: {e}" 错误信封,就是在补 SDK 不做的这一层。

### 2. ChatCompletionMessage 的字段都是 Optional

- content 和 tool_calls 都可空。有 tool_calls 时 content 为空字符串;无工具调用时 tool_calls 是 **None**(缺省,不是空字符串)。
- 实际意义:判断"有没有工具调用"用 `if message.tool_calls:`(None 和空列表都算没有),不要 == '' 比较。loop.py 目前正是这个写法,读源码后明白它为什么稳。

## 二、LangChain Tools

- [tools/base.py](https://github.com/langchain-ai/langchain/blob/master/libs/core/langchain_core/tools/base.py)
- [tools/structured.py](https://github.com/langchain-ai/langchain/blob/master/libs/core/langchain_core/tools/structured.py)

### 3. args_schema 与校验分层:校验不在 _run,在入口包装层

- args_schema 用 **Pydantic BaseModel 类型**(或 dict)表达输入描述。
- _run() 本体**没有**校验操作;校验发生在调用 _run 的包装函数(invoke 链路)里,先按 args_schema 校验参数再执行。
- 架构启示:LangChain 把"校验"和"执行"分两层——入口统一校验,执行函数只写纯逻辑。我们手写的 ToolExecutor.execute 就是同一个"入口层"位置,后续参数校验(Pydantic)加在这里,和 LangChain 同构。

### 4. 翻译官链条:签名 → Pydantic → JSON Schema

- StructuredTool.from_function 调 **create_schema_from_function**,从函数签名 + 类型注解 + docstring 自动生成 args_schema。
- 完整翻译链:**函数签名/类型注解/docstring → create_schema_from_function → Pydantic BaseModel → JSON Schema**。中间的翻译官本质是 Pydantic。

## 三、手写 JSON Schema vs 自动生成(必答对比题)

| 方案 | 赢在哪 | 输在哪 |
| --- | --- | --- |
| 手写 JSON Schema(当前 simple-agent-engine) | 零依赖、完全可控、所见即所得 | ①每个工具重复劳动;②**漂移风险**:函数改签名忘改 Schema,两者不同步;③没有自动校验 |
| 自动生成(LangChain 式) | ①签名即 Schema,改函数自动跟,**消灭漂移这类 bug**;②Pydantic 入口校验白送 | ①Schema 质量取决于类型注解质量;②函数内部逻辑 bug 依然查不出——它管"形状",不管"内容" |

- 关键认识:自动生成不是"保证没问题",是**消灭一整类问题**(签名/Schema 漂移)。
- 第 5 周衔接:LangChain 的 Tool 抽象就是今天读的这套机制的封装,先理解"为什么需要"再学"怎么用"。
