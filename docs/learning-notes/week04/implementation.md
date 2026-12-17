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


## Day 5：AgentLoop 多轮工具调用

### app/agent/state.py — AgentState

- 字段：messages（初始 [user_input]）/ tools（菜单快照）/ current_step / tool_calls_history。
- 方法：append_message（统一追加入口）/ record_tool_call（name/args/result/step）/ next_step。
- 定位：State = 过程数据（每次 run 新建一份），max_steps 这类策略配置留在 AgentLoop 构造参数里，api_key 永不进 State。

### app/agent/loop.py — AgentLoop

- run(user_input, tool_schema)：for 循环 max_steps 次，每轮 llm.chat(messages, tools=state.tools)。
- 无 tool_calls → return message（模型决定的正常退出）；每轮都带 tools，不强行收尾。
- 每个 tool_call：先取原始参数字符串 → try json.loads + executor.execute → 异常包成 {"success": False, "error": ...} 信封 → **无条件** record_tool_call + append 带 tool_call_id 的 tool 消息（配对完整性，防 400）。
- 循环耗尽 → 兜底 llm.chat(messages) 不带 tools（强制总结），此时 messages 已有多轮 Observation。

### app/agent/agent.py — Agent 门面化

- __init__ 完成全部接线：LLMClient → ToolRegistry（+ register_tool 钩子）→ ToolExecutor → AgentLoop(max_steps=5)。
- 对外唯一入口 run(user_input)；单次版 llm_with_tool 已弃用删除。


## Day 6：三个工具与综合测试

### app/tools/calculator.py — 统一四则

- calculator(operation, a, b)：dict 策略表 {add/sub/mul/div} 分发，非法 operation 抛 ValueError("不支持的运算: xxx")。
- Schema：operation 枚举 + a/b number，required 全部三个。四个碎片工具合并为一个——模型靠 description 选工具，相似描述并列会提高误选率。

### app/tools/file_search.py — 关键词搜索

- SEARCH_ROOT = Path(__file__).resolve().parents[2]（项目根，代码钉死——信任边界：访问范围不给模型）；EXCLUDE_DIRS（.git/__pycache__/.venv/.pytest_cache，casefold 比较）；MAX_RESULTS = 20。
- 只 rglob("*.py")——.env 天然不在范围；大小写不敏感匹配（casefold）；读文件 OSError/UnicodeError 跳过。
- 返回 {"matches": [相对路径], "total": N, "truncated": bool}——total+truncated 让模型知道结果被截断（这个字段让模型会主动说"结果未截断，这是全部匹配项"）。
- 修复记录：空关键词校验 None → not keyword.strip()。

### app/tools/weather.py — 模拟数据

- WEATHER_DATA.get(city) + 判 None → ValueError("暂不支持该城市: xxx")；city 先 strip()（模型传参爱带空格）。
- 修复记录：原写法 WEATHER_DATA['city'] 查字面量 + except ValueError 接不住 KeyError → 双重 bug。

### app/agent/agent.py — 注册进 __init__

- 三个工具在门面构造器内注册完毕：calculator / search_files / get_weather，Agent() 即满弹状态。
- 日志：loop 内 Agent started/LLM request started/Tool selected/Tool arguments/Agent finished（点位修正：request started 移到发请求之前）；httpx 日志降级。

### 六问综合测试结果

| # | 问题 | 实际行为 |
| --- | --- | --- |
| 1 | 计算 123 × 456 | calculator(op=mul) → 56088 ✅ |
| 2 | 查询北京天气 | get_weather → 晴天 8℃ + 出行建议 ✅ |
| 3 | 搜索 FastAPI | search_files → 1 个文件，模型主动说明"未截断，是全部匹配"并提议继续搜别的词 ✅ |
| 4 | 自我介绍 | 不调工具，如实介绍自己有的三个工具 ✅ |
| 5 | 100+200 再乘 3 | 两轮：add(100,200) → mul(300,3) → 900 ✅（对比 Day 5 连加：统一枚举后模型直接用了 mul） |
| 6 | 查询广州天气 | 修复前：模型自主换 4 种写法重试全败 → 如实上报尝试记录、拒绝编造数据、给替代建议 ✅；修复后（ValueError 信息清晰）：错误一轮即被正确理解 |

### 验证结果

- 六问全部行为正确；pytest 8 passed 无回归；日志点位修正后叙事顺序正确。