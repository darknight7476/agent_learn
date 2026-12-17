# 第四周周总结:手写 Agent 与 Tool Calling

## 一、验收清单(17 条,逐条勾并补证据)

> 纪律:每个 ✅ 后面必须写出支撑证据(哪个测试/哪次实测/哪个文件);拿不出证据的标 ⚠️ 并写原因,不硬勾。

### 1. 理论理解

- [x] 1. 能够解释 ReAct 的 Thought、Action、Observation
  - 证据:concept.md中D1
- [x] 2. 能够解释 Agent Loop 的执行机制
  - 证据:concept.md中D1
- [x] 3. 能够区分 Tool Calling 和 Python 函数执行
  - 证据:concept.md中D2

### 2. 核心代码

- [x] 4. 独立实现 Tool Registry
  - 证据:app/tools/registry.py
- [x] 5. 独立实现 Tool Executor
  - 证据:app/tools/executor.py
- [x] 6. 独立实现 LLMClient
  - 证据:app/core/llm
- [x] 7. 独立实现多轮 Agent Loop
  - 证据:app/agent/loop

### 3. 功能测试

- [x] 8. Agent 能自主选择 Calculator
  - 证据: examples/agent_demo
- [x] 9. Agent 能自主选择 File Search
  - 证据:examples/agent_demo
- [x] 10. Agent 能自主选择 Weather
  - 证据:examples/agent_demo
- [x] 11. Agent 能连续调用多个工具
  - 证据:examples/agent_demo
- [x] 12. Agent 能处理工具异常和最大步数
  - 证据:tests/test_agent

### 4. 工程质量

- [x] 13. pytest 测试通过
  - 证据: uv run python -m pytest -v 全绿通过
- [x] 14. API Key 使用环境变量管理
  - 证据:.env
- [x] 15. 具备基本日志和异常处理
  - 证据:logging
- [x] 16. README 包含完整运行说明
  - 证据:readme.md
- [x] 17. 代码已经上传 GitHub
  - 证据: git历史

## 二、问答/结论沉淀(本周最有价值结论,自己写一句话版)

1. "收尾调用不传 tools"为什么危险?什么条件下才安全?
   - 因为当已有信息不足时，模型有可能会把工具调用信息塞到回复里，只有当模型调用过足够次工具得到充足信息后，才能这样干让模型总结收尾
2. 为什么每个 tool_call_id 必须恰好一条 tool 消息回应?不回应会发生什么?
   - 因为每个id都对应一条工具调用请求，模型需要工具执行结果来决策。如果不回应前面的工具调用请求会退化为普通对话
3. 为什么说"错误信息的质量决定 Agent 行为质量和成本"?
   - 因为质量差的信息可能让模型不清楚出错到底是什么原因，质量好的能够让模型判断到底是调用请求出问题还是工具内部出问题
4. 什么是信任边界?file_search 的搜索根目录为什么不能做成模型参数?
   - 信任边界是指模型输出永远不可信，涉及敏感信息不能传给模型或让模型去传。
   - 因为模型不清楚本地文件架构，让它决定搜索根目录可能会找到别的目录发生路径泄露
5. 手写 JSON Schema 和 LangChain 自动生成,各消灭/保留哪类问题?
   - 手写schema设计完全可控，但是每个工具都要重复劳动，且改动工具与schema改动非同步
   - 自动生成支持pydantic校验、不存在schema漂移，但是内部错误无法捕捉

## 三、复盘四问

### 1. 这次真正掌握了什么?

- agent多层调用、工具注册和执行、日志设置、agent运行过程持久化

### 2. 哪些内容仍然依赖提示才能完成?

- AgentLoop 组装的完整性:骨架设计到位了,但 record_tool_call 忘调用、except 路径变量未定义,都是 review 指出后才补的——"设计对"和"落地全"之间还差一层自查
- Agent 门面化的重构方向是我提的,自己写的时候只顾功能没想架构
- weather 的字面量 bug 自己没发现,是六问实测里靠模型的报错输出暴露的——"跑测试"和"读输出"两个动作自己只做了第一个

### 3. 哪些错误重复出现?

- content 拼写成 contetn ×3
- max_steps= 5 等号后空格 ×4
- commit message 复制后忘改 ×2(React论文阅读 ×2 / calculator ×2)
- agent.py 死代码删除拖了 4 次(周一到周日)
- 教训汇总:这些全是"写完不重读"导致的,统一修法见第 4 问

### 4. 下次遇到类似问题,如何独立解决?

- 环境问题先侦察:uv run python -c "import sys; print(sys.executable)",十秒定位,不凭感觉改配置;traceback 看 site-packages 段判包来源
- 测试失败先画 messages 槽位图(每个 index 是什么 role/类型),再改断言;is 比身份,== 比值
- 异常对拍两端:抛出的类型和 except 捕获的类型必须对上
- 加异常保护时,检查保护范围内的变量在 except 路径上是否都有值
- "修好了"之前自己重跑一遍实测;提交前重读一遍 diff(content/contetn、空格这类问题全部靠重读消灭)