# 问题、错误和解决方案

## Day 2-3：State 更新与实验规范

### 1. 字段类型与节点返回值不匹配 → 三层嵌套列表

- 现象：01 号实验输出 `{'message': [[['START', 'node_a'], 'node_b']]}`，预期 `"START -> A -> B"`。
- 原因：把 message 类型从 str 改成 list[str] 后，节点各自返回包着旧值的新列表；默认合并是整体覆盖，最终 State 只是最后一个节点的返回值，旧值被包进嵌套层。
- 教训：State 字段类型和节点返回值类型必须对上。字符串拼接用 str；列表累积必须配 Reducer；裸 list 字段 = 覆盖，不是追加。

### 2. 预测数字与实验设置不符

- 现象：预测 count=2（按两节点算），实际输出 3——三个变体合进了一个脚本，脚本里是三个节点。
- 原因：预测时脑子里还是两节点版本，没对齐实际运行的脚本。
- 教训：预测要对着实际运行的脚本做；数字对不上先查实验设置，再下结论。

## 经验沉淀

- 每个实验固定「先预测 → 再运行 → 对比」。预测与实际不一致的地方就是知识点：覆盖机制、Reducer 的必要性都是这么撞出来的。

## Day 5-6：集成与测试

### 1. @tool 之后函数不再是函数

- 现象：测试里 calculator(2, 3) 报 `TypeError: 'StructuredTool' object is not callable`。
- 原因：@tool 把函数包装成 StructuredTool（Runnable 对象），不能像函数一样调用。
- 解决：calculator.invoke({"a": 2, "b": 3})——入参是关键字字典，测的是含 schema 校验的完整工具层，与 ToolNode 生产调用方式一致。
- 教训：**@tool 之后，函数变成了对象；对象用 invoke 调，入参是字典。**

### 3. 链式比较断言永远为假

- 现象：`assert '579' in content == True`——结果正确时也挂。
- 原因：链式比较展开为 ('579' in content) and (content == True)，str == True 恒为 False。
- 解决：去掉 == True，直接 `assert '579' in content`。
- 教训：in 和 == 连用是把两个判断捏成一个恒假表达式。

## 经验沉淀

- 报错驱动 + 量化验收继续有效；新增：改完包结构/导入，用「模拟 pytest 搜索路径」的最小探针拿证据，不靠「我本地能跑」当验收标准。

## Day 6 晚：手动实验

### 4. API 异常实验没测到 401——死在更早的配置校验层

- 现象：改错 key 后报 pydantic ValidationError：model 应为 str 实际 None、api_key 应为 str 实际 int(3123)。预期中的 401 AuthenticationError 根本没出现。
- 原因：ChatOpenAI 构造时 pydantic 先做本地类型校验，不过连 HTTP 都不会发——死在比 401 更早的第零层。且 os.getenv 只可能返回 str 或 None，不可能返回 int，说明 3123 是实验时写死在代码里的，不是 .env 读出来的。
- 附带：traceback 路径是 D:\conda\envs\agent——这次用 conda 环境跑，违反「uv 唯一真源」约定，也是 .env 加载不稳的诱因。
- 解决：恢复 os.getenv 写法，统一用 `uv run python examples/xxx.py` 重跑；真正的 401 实验要「结构合法 + 值错误」。
- 教训：报错分层读——本地配置校验层 → 网络层 → 业务层，这次炸在第零层。

### 5. 「工具参数异常」实际测到的是语义拒绝 + 幻觉工具语义

- 现象：问「用 str_count 把 'abc' 和 'def' 相加」，模型回答「我没有 str_count 工具，只有 calculator」并拒绝——但接着编造了 str_count('abcabc','abc')==2 这种正则式语义。
- 原因：该脚本只绑定了 calculator，str_count 未注册，拒绝是对的；但工具名触发了模型对未见工具语义的猜测，细节全是幻觉。
- 教训：模型不会编造 tool_calls（好），但会编造工具语义的解释（坏）；判断工具能力以绑定时的 schema 为准，不信模型口头描述。真正测参数校验：诱导它给 calculator 传非 int 参数，看 invalid_tool_calls / ToolMessage 报错。

## 经验沉淀（续）

- 手动实验的「意外结果」比预期结果更有教学价值：没测到 401 暴露了报错分层，幻觉语义暴露了 schema 是唯一事实源。
