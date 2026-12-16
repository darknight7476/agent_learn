# 自己实现的功能和代码

## Day 3：Tool Registry 与 Tool Executor

### app/tools/registry.py — ToolRegistry

- 存储：`_tools` 字典（name -> {"function", "description", "parameters"}），按名字 O(1) 查询。
- register()：同名检查 → raise ValueError；注册契约：重复注册 = 程序员 bug，快速失败。
- get_tool()：`.get(name, None)`；查询契约：未命中 = 运行时常态，返回 None 由调用方判断。
- get_tool_schemas()：单一事实源派生 API 菜单：`[{"type": "function", "function": {"name", "description", "parameters"}}]`。

### app/tools/executor.py — ToolExecutor

- 查不到工具 → 返回 `{"success": False, "error": "未找到xxx对应工具"}`，不抛。
- 执行包 try：成功 `{"success": True, "result": ...}`；异常 `{"success": False, "error": str(e)}`。
- 设计核心：错误也是 Observation，Agent Loop 不因工具失败而死，模型拿错误当反馈改写回答。
- 待改进（Day 4）：str(e) 改 f"{type(e).__name__}: {e}"，让 Observation 保留异常类型。

### app/tools/calculator.py — 四则运算

- add/sub/mul/div 四函数，每个带 docstring（将来 description 的素材）。
- div 除零主动 raise ValueError("除数不能为0")——由 Executor 捕获转成错误 Observation。
- 已知取舍：浮点精度未处理，现阶段可接受。

### tests/test_registry.py

1. 注册不抛（补 assert）；
2. 查询存在 → 结构全等断言；
3. 查询不存在 → is None；
4. 重复注册 → `pytest.raises(ValueError, match="已存在")`；
5. get_tool_schemas() 输出与 API 菜单形状全等（parameters 用完整 JSON Schema 字典）。

## Day 4：LLMClient 与单次工具调用

### app/core/llm.py — LLMClient

- __init__：OpenAI(api_key/base_url 从 .env)，model = os.getenv("DEEPSEEK_MODEL")（配置真源在 .env，不硬编码）。
- chat(messages, tools=None)：tools 有才带 + tool_choice="auto"；只返回 response.choices[0].message。
- 边界纪律：类内无 registry / executor / 循环 / 回答打印——只通信。变化理由唯一：换模型、SDK、重试策略。

### app/agent/agent.py — Agent.llm_with_tool（单次版）

- 流程：registry.get_tool_schemas() → llm.chat(messages, tools) → 有 tool_calls：**append SDK 对象本身**（不转 dict）→ json.loads(tool_call.function.arguments) → executor.execute(name, args) → append {"role":"tool", "tool_call_id", "content": json.dumps(整个 result 信封)} → 收尾 llm.chat(messages) **不传 tools**（强制总结模式）。
- 依赖注入：registry/executor/client 从构造器传入，不内部 new——将来 Mock LLM 测试的前提。
