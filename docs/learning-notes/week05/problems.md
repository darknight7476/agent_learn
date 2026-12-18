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

### 2. 写了测试但没装 pytest，一个都没跑过

- 现象：四个测试文件写完，运行报 `No module named pytest`。
- 原因：把「写了」当「完成」，没有把「跑绿」作为完成标准。
- 解决：按 week04 惯例加 [dependency-groups] test = ["pytest>=9.2.0"]，uv sync 后跑。
- 教训：写测试不跑测试 = 没写。

### 3. 链式比较断言永远为假

- 现象：`assert '579' in content == True`——结果正确时也挂。
- 原因：链式比较展开为 ('579' in content) and (content == True)，str == True 恒为 False。
- 解决：去掉 == True，直接 `assert '579' in content`。
- 教训：in 和 == 连用是把两个判断捏成一个恒假表达式。

## 经验沉淀

- 报错驱动 + 量化验收继续有效；新增：改完包结构/导入，用「模拟 pytest 搜索路径」的最小探针拿证据，不靠「我本地能跑」当验收标准。
