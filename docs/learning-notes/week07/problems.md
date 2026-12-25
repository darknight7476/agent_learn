# 问题、错误和解决方案

## Day 1：Planning 理论与任务拆解设计

### 1. 把 Plan-and-Solve 的“计划”当成了独立可执行的计划模块

- 现象：设计 Research Agent 时想直接照搬 PS 的“先计划再执行”，但说不清计划存在哪里、由谁执行、失败后怎么重试。
- 原因：PS 是**单次提示词技巧**——计划以自然语言写在同一轮生成里，没有独立的 State、执行器和反馈；Research Agent 的计划要显式存入 State，交给 Executor 按依赖执行，才能校验/路由/重试/持久化。
- 解决：区分两者：PS 只借“先拆再解”的提示结构；系统设计用显式 `ResearchPlan` + LangGraph State。
- 教训：读论文先确认它改的是提示词、训练还是系统架构，别把 prompting 技巧当架构方案。

### 2. PS 和 PS+ 的机制记混了

- 现象：复述时把 PS+ 说成“更强的模型/多了工具”，说不清 PS+ 多解决了什么。
- 原因：没对照论文 Method；PS+ 只是 PS 上更细的提示指令（提取变量、关注中间计算、注意常识、确保计算正确），多解决的是**计算错误**；PS 缓解漏步靠的是输出结构被提示词改写。
- 解决：按论文原文把 5 点记进 concepts.md，区分“机制”和“效果”。
- 教训：引用论文术语要回到原文，不凭印象。

### 3. expected_output 写得太空，无法验收

- 现象：最初写成“了解 LangGraph 是什么”“比较两者区别”，执行完也判断不了够不够。
- 原因：把任务描述复述成了 expected_output，缺产出物类型、数量、必须字段。
- 解决：统一成「产出物类型 + 最少数量 + 必须带的字段/来源 URL」，如“≥3 条术语清单（术语+一句话定义），附 ≥2 条来源 URL”。
- 教训：expected_output 是验收标准，要能被程序或人明确判定够/不够；Planner 设计决策里也据此做验收。

### 4. 任务拆解方法混用，任务粒度不稳

- 现象：三个问题拆解时一会儿按步骤、一会儿按主题，出现重复任务/孤立任务，也不确定该拆几个。
- 原因：没先确定任务之间靠什么分，也没给粒度上限。
- 解决：用四法（按主题/步骤/维度/依赖）和判据（研究对象/评估角度/先后关系/固定流程），并定下 Planner 约束（3–8 个左右、去重、依赖校验、按拓扑顺序执行）。
- 教训：先选拆法再拆，任务粒度服务验收。

### 5. task_id 让 LLM 自造会导致依赖引用不稳定

- 现象：如果让 LLM 自由生成 task_id（UUID/随意字符串），任务之间引用依赖时容易对不上，重复 id 也无法在 prompt 层保证。
- 原因：唯一性和引用一致性交给 LLM 自由发挥，没有确定性规则。
- 解决：prompt 规定 `task_id` 用 `task_1..task_N` 顺序格式；schema 里再查 `task_id` 唯一、依赖必须存在且不能自依赖。
- 教训：能让程序确定生成/校验的字段，不要交给 LLM 随意生成。

## Day 2：LangGraph 最小图与源码阅读

### 1. 并行写同一个 channel 没有 reducer，报 InvalidUpdateError

- 现象：多个节点/分支在同一 super-step 写同一个 State 字段时抛 `InvalidUpdateError`。
- 原因：该字段用默认的 `LastValue` 通道（`channels/last_value.py` L62），同一步骤被写多次且没有合并规则就冲突。
- 解决：给需要累加的字段加 reducer：`result: Annotated[list[str], add]`；不需要合并的字段避免并行写。
- 教训：State 字段要么配 reducer，要么保证同一 super-step 只有一处写它。

### 2. ChatModel.invoke 传了 {'messages': [...]} 字典

- 现象：调用 `llm.invoke({'messages': [...]})` 报输入类型错误。
- 原因：`ChatModel.invoke` 的输入支持 str / BaseMessage / list / PromptValue，不接受这种 dict 包装。
- 解决：改为消息列表（如 `[('system', ...), ('human', ...)]` 或 `HumanMessage(...)`）。
- 教训：先看签名支持的类型再封装；报错最后一行通常直接说了支持哪些类型。

### 3. 节点返回了未声明的 key，字段静默消失

- 现象：节点 return 的某个字段没有出现在后续 State/输出里，也没有报错。
- 原因：LangGraph 只保留 State schema（或节点 input schema）中声明过的 key；未声明的 key 被丢弃。节点间私有状态需要用节点的 `input_schema`/`output_schema`（私有通道）声明。
- 解决：所有需要流转的字段先在 State 声明；节点私有字段单独用 input/output schema（或作为节点内部局部变量）。
- 教训：别把“没报错”当“被保留”；读框架文档里的 private state 机制。

### 4. 把 `cache_policy` 和 `compile(cache=...)` 弄混

- 现象：想在 `compile(cache=...)` 里传节点缓存策略，参数类型不对。
- 原因：`compile(cache=...)` 接受 `BaseCache` 实例；节点级缓存策略是 `add_node(..., cache_policy=...)` 的参数，同类参数还有 `defer`、`retry_policy`、`error_handler`、`timeout`（`StateGraph.add_node` 在 `graph/state.py` L671）。
- 解决：按用途分别传：要全局缓存实现用 compile 的 cache，要某节点缓存策略用 add_node。
- 教训：参数名相近不代表同一层；先读函数签名和类型注解。

### 5. 节点既返回 `Command(goto=...)` 又接了静态边，两个分支并发执行

- 现象：希望用 `Command` 跳转，但节点上的静态边也触发了，结果两个后续节点都被执行。
- 原因：`Command` 的动态跳转和静态边是并发生效的，不是覆盖关系。
- 解决：控制流二选一：用 `Command(goto=...)` 就不给该节点连静态边；用静态边/条件边就不在节点里返回 Command 跳转。
- 教训：图的边和节点返回的控制指令要一起看，别混用两套路由。

## Day 3：Planner 实现（Pydantic 校验 + 结构化输出）

### 1. ResearchPlan 校验漏了依赖成环

- 现象：最初只校验了 task_id 重复、依赖存在、不能自依赖；像 task_1↔task_2 互相依赖的计划能通过校验，但执行器永远找不到可执行任务。
- 原因：把 dependencies 当普通字符串列表检查，没有当成有向图检查无环性。
- 解决：增加 `validate_acyclic`（Kahn 拓扑：统计依赖数，从依赖为 0 的任务开始剥离，剥掉的数量 < 任务总数即判环）；用 `test_cycle`（2 节点环）和 `test_no_cycle`（链式）验证。
- 教训：依赖关系是 DAG 约束，校验必须包含无环性；设计 Day1 里就应写清，实现时落到测试。

### 2. task_id 重复的报错不明确

- 现象：重复 task_id 只得到很泛化的校验错误，不知道是哪两个 id 重复。
- 原因：校验只做长度比较/抛通用消息，没把重复的 id 找出来。
- 解决：用 `{i for i in ids if ids.count(i) > 1}` 收集重复项、排序后 `raise ValueError(f'task_id 重复：{dup}')`；`test_task_id` 断言触发。
- 教训：校验报错要把“哪个字段、哪个值、哪里冲突”说清，方便 LLM 重试和调试。

### 3. create_plan 对空/空白问题没有拦截

- 现象：传入 `''` 或 `' '` 时仍会走 LLM 调用，浪费一次请求且结果不可控。
- 原因：入口没做输入校验，直接进入 `planner_llm.invoke`。
- 解决：`if not question.strip(): raise ValueError('用户未输入问题')`；`test_create_plan` 用 `pytest.raises` 测 `''` 和 `' '`。
- 教训：调用付费/慢外部服务前先做廉价参数校验；空白字符串要用 `.strip()` 判断。

### 4. `.env` 相对路径依赖 cwd，缺配置会晚报错或报得不清

- 现象：配置读取如果用相对路径 `.env`，从不同目录启动时找不到文件；缺 `DEEPSEEK_API_KEY`/`DEEPSEEK_URL` 时可能等到 LLM 调用才报错。
- 原因：相对路径按进程 cwd 解析，不是脚本所在目录；配置模型没有显式必填校验。
- 解决：用 `BASE_DIR = Path(__file__).resolve().parents[2]` 定位项目根，`SettingsConfigDict(env_file=BASE_DIR / '.env', env_file_encoding='utf-8', extra='ignore')`；在 `model_post_init` 里一次性检查必填项并列出缺失键抛 `ValueError`。
- 教训：配置文件路径用基于 `__file__` 的绝对路径；启动时校验配置，早失败、报全所有缺项。

## Day 4：工具层与联调

### 1. search.py 把 urlparse 的 ParseResult 当 URL 返回，导致联调提取全失败、0 页

- 现象：给 URL 去重时把 `search.py` 里的归一化改成 `'url': urlparse(res.get('url')) or ''`；联调时 `extract_webpage` 的 5 个页面全部返回 `None`，加过滤后断言 `0 >= 3` 失败。日志里是 `download error: ... expected string or bytes-like object, got 'ParseResult'`。
- 原因：`urlparse()` 返回的是 `ParseResult` 对象不是字符串；`extract.py` 的 `except Exception` 把类型错误吞成了 `None`。单测没拦住是因为 `test_search_result` 只断言了键名和 `content`，没断言 `url` 的类型/值。
- 解决：`search.py` 改回 `'url': res.get('url') or ''`；URL 规范化去重挪到 `test_demo.py`，用 `canonical_key()`（去 `m.` 主机前缀和 query）作为去重 key，保存/抓取仍用原始字符串。
- 教训：接口返回字段的类型也要断言（`assert isinstance(url, str)`）；归一化职责要分清，别为了去重把工具返回类型改坏；`except Exception` 会让类型错误伪装成“提取失败”，必须看日志。

### 2. 缓存判断用 `dict.get()`，缓存 `None` 等于没缓存

- 现象：`extract.py` 里用 `if web_content.get(url): return ...`；当缓存值是 `None`（抓取失败/无正文）时再次调用同一 URL 会重新 `fetch_url`。
- 原因：`dict.get()` 把“key 存在但值是假值”和“key 不存在”混在一起了。
- 解决：改成 `if url in web_content: return web_content[url]`；补测试：`fetch_url.return_value = None` 时对同一 URL 调两次，`fetch_url` 只被调一次。
- 教训：缓存的存在性判断用 `in`，不要用值的真假；`None` 也是一种有效缓存值。

### 3. 测试之间共享模块级缓存导致用例互相污染

- 现象：`test_again_url` 先把 URL `'9999'` 的正文缓存了，接着 `test_again_none_url` 用同一个 `'9999'` 测“缓存 None 不重复 fetch”，结果 `fetch_url` 一次都没被调用，断言 `assert_called_once_with` 失败。
- 原因：`web_content` 是模块级全局字典，同一进程内测试共享；上一条用例的缓存命中了。
- 解决：`test_again_none_url` 改用未使用过的 URL `'91231999'`，并断言返回 `None`。
- 教训：测全局状态/缓存时，测试之间要隔离（用不同 key，或用 fixture 清空缓存）；只看单条测试通过没用，要按文件顺序跑。

### 4. `pytest.raises` 块里写两句，第二句永远执行不到

- 现象：`test_more_result` 里同一个 `with pytest.raises(ValueError):` 下先测 `max_results=6` 再测 `max_results=0`；第一句已经抛异常退出块，`max_results=0` 实际没测到。
- 原因：`pytest.raises` 遇到第一个异常就退出整个 with 块，后面的语句不会执行。
- 解决：拆成两个 `with pytest.raises` 块（或 `@pytest.mark.parametrize`）。
- 教训：一个 `pytest.raises` 只包一句可能抛异常的调用；删掉被测条件后测试要能变红才算测到。

### 5. Tavily 的 `TimeoutError` 和内置同名，except 捕获不到

- 现象：`search.py` 里写 `except (..., TimeoutError)`，但这个 `TimeoutError` 是内置异常，不是 `tavily.errors.TimeoutError`。
- 原因：`tavily.errors.TimeoutError` 的 MRO 是 `TimeoutError -> Exception`，并不继承内置 `TimeoutError`，只是同名。
- 解决：从 `tavily.errors` 导入 `TimeoutError`，并统一从该模块导入其它 SDK 异常类。
- 教训：遇到同名异常类先看来源/MRO，不要想当然以为是内置类型；`except` 里的名字解析到哪个对象要确认。

### 6. `logger.info` 格式串占位符与实参个数不一致

- 现象：`logger.info("query=%s results=%d urls=%s", query, len(items))` 有 3 个占位符只传了 2 个实参。
- 原因：加 `urls=%s` 时忘了补实参；logging 内部格式化失败不会抛给调用方，只在 stderr 打一行 `Logging error`，测试全绿但日志丢了。
- 解决：改回与实参一致的格式串（或补传 URL 列表）。
- 教训：日志格式化异常会被 logging 内部吞掉，测试抓不到；改日志格式后要真看一眼日志输出。

## Day 5：Reflection

### 1. `@model_validator(mode="after")` 忘了 `return self`

- 现象：直接构造 `ReflectionResult` 时 Pydantic 打出 `UserWarning: A custom validator is returning a value other than self`。
- 原因：`validate_consistency` 只做检查没有返回 `self`；Pydantic 2.14 目前只是警告，但明确不支持这种写法。
- 解决：validator 末尾补 `return self`（对比 `plan.py` 的两个 validator）。
- 教训：Pydantic v2 的 after validator 必须返回模型实例；看到 UserWarning 不要忽略。

### 2. 布尔逻辑 AND 写反，`continue` 空方向居然构造成功

- 现象：`ReflectionResult(score=50, is_sufficient=False, next_action=CONTINUE)` 没有抛错，测试 `test_retry.py` 里期望它抛 `ValidationError` 的用例变红。
- 原因：写成 `if missing_information and issues and suggestions: raise ...`，变成“三者全非空才报错”，而需求是“三者全空才报错”；`finish` 那条同理。
- 解决：`continue` 改成 `if not (missing_information or issues or suggestions): raise ...`；`finish` 改成 `if self.missing_information: raise ...`（规格写进设计文档）。
- 教训：写 `and/or` 前先用真值表确认语义；测试要覆盖“全空/单个非空/全非空”。

### 3. retry/replan 计数边界的定义先于代码：`<= MAX_RETRIES + 1` 多放一次

- 现象：`can_retry(tries)` 原实现 `tries <= MAX_RETRIES + 1`，`MAX_RETRIES=2` 时放行到 4 次尝试（或 3 次重试）；`can_replan` 同样。
- 原因：没先定义 `tries` / `rounds` 是“已尝试次数”“已重试次数”还是“已完成轮次”，代码用了模糊的 `+1`。
- 解决：约定 `tries` 为已尝试次数（首次=1），`can_retry` 改成 `tries <= 2`（1/2 可重试，3 不可 → 最多 3 次尝试）；补 `test_retry.py` 边界测试；`can_replan` 的 `rounds` 语义写进 `docs/reflection-design.md`；最终与 graph 的 reflection 自增口径对齐：`can_retry(1/2 True, 3 False)` 最多 2 次重试、`can_replan(1/2/3 True, 4 False)` 最多 3 次重规划（初始计划 + 3 次 replan），测试与文档同步。
- 教训：计数器的含义、起点、边界先写进文档再写代码和测试；`+1` 之前先想清端点是闭是开。

### 4. mock 测试三连坑：`assert_called_once(...)` 传参、抄错常量、返回值类型不对

- 现象：`test_agent_reflection` 报 `TypeError`；测试里还引用了 `Summarize_System`、`<source_document>`，而实际代码用的是 `Reflection_System`、`<answer_to_evaluate>`；`invoke.return_value` 给的是 `MagicMock(content='132')`，而 `evaluate_research` 直接返回 invoke 结果，返回值不是 `ReflectionResult`。
- 原因：`assert_called_once()` 不接受参数；测试从 summarize 复制时没改常量与标签；没注意被测函数直接把 invoke 结果作为返回值。
- 解决：`assert_called_once()` 后取 `MockLlm.invoke.call_args.args[0]` 解构消息断言；常量换 `Reflection_System`、标签换 `<answer_to_evaluate>`；`return_value` 设为合法的 `ReflectionResult` 实例并断言 `result is fake`。
- 教训：mock 测试要对着被测函数的真实调用方式写；断言参数用 `call_args`，`assert_called_once*` 不能传参；返回值的类型也要断言。

### 5. `Reflection_System` 最初只是占位文案，没有可执行的评分规则

- 现象：`Reflection_System` 只有一行括号文字“按维度打分”，没有维度、分值、阈值和动作判定条件，模型打分不可控。
- 原因：先写了骨架就忘了补真正的规则。
- 解决：补上五个维度与权重（目标覆盖 30 / 事实准确与证据 25 / 技术深度 20 / 结构 15 / 来源可追溯 10）、75 分阈值、四个动作的判定条件、待评数据的防注入声明；写进 `docs/reflection-design.md`。
- 教训：prompt 里出现占位语（rubric/说明/TODO）等于线上规则缺失；prompt 的阈值要和 schema 校验用同一个数；已把 prompt 统一为 `score >= 75`，并补了三个列表字段的填写规则。

## Day 6：图编排与测试

### 1. graph.py 一次性写出多个阻断问题：executor 空块、路由 `.strip()`、缺 `compile()`
- 现象：executor 的 `for d in t.dependencies:` 后无函数体 → Import 即 IndentationError；`route_after_planner` 对 `ResearchPlan` 调 `.strip()` 且非空分支漏 `return 'executor'`；`build_graph()` 末尾没 `.compile()`，返回的是 builder；`reporter_node` 用 `state['draft']` / `state['reflection'].score` 直接下标且 f-string 里有 `else: None` 语法错误。
- 原因：先把骨架写完再逐个补节点，没有先跑 import/compile 和空计划路径。
- 解决：executor 补全任务选择/工具链/失败标记/返回新 dict；路由改 `if not plan or not plan.tasks: return 'reporter'; return 'executor'`；`build_graph()` 链末尾 `.compile()`；reporter 全用 `.get`，按 reflection/no_progress 计算 `completed/partial/blocked`；用 `py_compile` + mock 场景测试验证。
- 教训：图代码先保证能 `py_compile` + `build_graph()` 编译再补业务；每个节点都要考虑“上游字段可能不存在”的入口（空计划、无 reflection、无 sources）。

### 2. replanner 传 Pydantic 对象 / 返回键名拼错 / 新计划状态不是 pending
- 现象：`('human', state['plan'])` 把 Pydantic 对象当消息内容；拼好的 `human` 变量没接进 `invoke`（括号未闭合 → SyntaxError）；返回 `'task_result': {}, 'source': {}` 与 State 字段 `task_results` / `sources` 不一致，旧结果没清空；LLM 返回的新任务可能带 `completed`，executor 会跳过。
- 原因：字段名靠记忆、没有对照 `ResearchState`；对 LLM 输出只做了 Pydantic schema 校验，没有重置业务状态。
- 解决：human 内容显式拼问题/旧计划/缺失信息/问题/建议/已实现任务并加标签；`planner_llm.invoke([('system', PLANNER_PROMPT), ('human', human)])`；拿到新计划后 `model_copy(deep=True)` 并把所有任务 status 强制设 `TaskStatus.PENDING`；返回 `'task_results': {}, 'sources': {}`。
- 教训：State 键名要对照 schema/state.py 逐字核对；测试 `assert 't1' not in out['task_results']` 才能发现“清空失败”这种静默 bug。

### 3. 计数上限口径与测试不一致
- 现象：`can_replan(3)` 在 `<= MAX_RESEARCH_ROUNDS` 下为 True，而旧测试断言 `not can_replan(3)` 失败；同时图里 `reflection_node` 先自增计数，路由直接 `can_*(count)`，和最初“executor/replanner 自增”的注释不一致。
- 原因：`MAX_RESEARCH_ROUNDS=3` 到底是“总研究轮次 ≤ 3（最多 2 次 replan）”还是“最多 3 次 replan”没先定死；计数器归属也没先定。
- 解决：最终定义 `MAX_RESEARCH_ROUNDS` 表示允许的重规划次数上限：reflection 输出 REPLAN 时 `replan_count += 1`，路由 `can_replan(replan_count)`，1/2/3 允许、4 阻止（初始计划 + 3 次重规划 = 4 份计划）；`can_retry(1/2/3)` 对应最多 2 次重试；同步改 `test_retry.py`、`docs/reflection-design.md` 和 state 注释。
- 教训：上限常量名要和语义一起写进文档；计数器归属（谁 +1、路由传 count 还是 count+1）只能选一种并全链路对齐。

### 4. 测试文件半成品/语法错误会中断整个套件收集
- 现象：`tests/test_graph.py` 停在 `fake = ` 且 `def test_normal():` 无函数体 → pytest collection error，连已有 27 个单测也不跑；`test_replan` 缺 mock `planner_llm` 和断言。
- 原因：先写局部测试，未完成就运行；没有把断言和 mock 依赖补齐。
- 解决：补全 6 个场景测试：happy path、retry 一次、replan 一次、空计划、retry 上限（`retry_count=3`、search 调 3 次）、replan 上限（`replan_count=4`、planner_llm.invoke 调 3 次）；用 `MagicMock` 替换 `planner_llm`；测试结果 33 passed, 2 deselected。
- 教训：测试也是代码，半成品同样会阻断 CI；每完成一个场景就单独跑 `pytest tests/test_xxx.py -q`。

### 5. 真实运行链路耗时较长，手动入口需可观测
- 现象：`python -m app.main` 跑真实 Planner/Tavily/抓取/总结/合成/反思，首次启动时工具调用被取消后没有输出文件；需要确认流程和指标。
- 原因：真实链路串行且包含多次外部 API 调用，缺少进度日志/超时控制。
- 解决：用后台方式运行并把标准输出/指标写入 `outputs/day6_run.log` / `outputs/day6_research_run.json`；README 记录实际耗时与指标。
- 教训：长耗时真实任务要后台运行 + 落盘 + 记 metrics；单元测试用 mock 保持秒级，真实联调单独标记 `integration`。

## 经验沉淀

- mock 的三件套（`return_value` / `side_effect` / `assert_called_once_with`）和 patch 规则：patch 依赖**被使用处**的名字（`app.tools.search.TavilyClient`），不是定义处（`tavily.TavilyClient`）。
- 断言要覆盖接口的每个字段类型，不只是“有值”；`except Exception` 会把 bug 变成 `None`，联调日志是最后的证据。
- 单元测试用真实外部调用会慢/贵/不稳定，留给 `@pytest.mark.integration`；单测用 mock 只验证本层逻辑。
- 计划先于代码：依赖成环、expected_output 能否验收这类问题在设计阶段暴露，比联调后再补便宜得多。
