# 自己实现的功能和代码

## Day 1：Planning 理论与任务拆解设计

- [concepts.md](concepts.md)：Planning 三形态、任务拆解四法、三个研究问题的四字段拆解表、Planner 字段/校验设计、Plan-and-Solve 论文阅读

实现清单：

1. 设计 Planner 输出 schema：`goal`、`tasks[{task_id, description, expected_output, dependencies, status}]`。
2. 三个研究问题（LangGraph vs LangChain、Agent Memory 技术、RAG × Agent Memory）各产出一张四字段拆解表。
3. 确定 5 条设计决策：任务数量上限、去重、依赖校验 + 有限重试、初始全 pending、按拓扑顺序执行。
4. 阅读 Plan-and-Solve（ACL 2023），记录 PS 与 PS+ 的机制差异及 PS 与 LangGraph 的区别。

## Day 2：LangGraph 最小图实验与源码阅读

- [test_research_graph.py](../../../projects/research-agent/tests/test_research_graph.py)：最小 Research Agent 图（planner → executor 循环 → END）
- [source-code-reading.md](source-code-reading.md)：LangGraph 1.3.6 的 StateGraph / 通道 / Command 源码锚点

实现清单：

1. `ResearchState(TypedDict)`：`question`、`plan: list[str]`、`result: Annotated[list[str], add]`、`plan_id: int`。
2. `planner` 节点：返回固定计划 `['搜索', '总结', '比较']` 和 `plan_id = 0`。
3. `executor` 节点：返回 `{'result': [f"任务{...}已完成"], 'plan_id': plan_id + 1}`，用 `add` reducer 累加。
4. 路由：`route_ex`（plan 为空 → END，否则 → executor）和 `route`（`plan_id >= len(plan)` → done/END，否则 more/executor）。
5. `add_conditional_edges` 把路由函数接到 `planner` 和 `executor`；空计划直接结束。

## Day 3：Planner 实现（Pydantic 校验 + DeepSeek 结构化输出）

- [schemas/plan.py](../../../projects/research-agent/app/schemas/plan.py)：`TaskStatus` 枚举、`ResearchTask`、`ResearchPlan` 及三个校验
- [agent/planner.py](../../../projects/research-agent/app/agent/planner.py)：`create_plan(question)`、`planner_llm = llm.with_structured_output(ResearchPlan)`
- [config/settings.py](../../../projects/research-agent/app/config/settings.py)：pydantic-settings 读取 `.env`、必填项校验
- [config/llm.py](../../../projects/research-agent/app/config/llm.py)：ChatOpenAI 封装（DeepSeek、temperature=0）
- [config/prompts.py](../../../projects/research-agent/app/config/prompts.py)：`PLANNER_PROMPT`（9 条规划要求）
- [tests/test_schemas_plan.py](../../../projects/research-agent/tests/test_schemas_plan.py)：schema 校验 7 条测试
- [tests/test_planner.py](../../../projects/research-agent/tests/test_planner.py)：空问题校验（单测）+ 真实 LLM 生成计划（integration）
- [outputs/result_1.json](../../../projects/research-agent/outputs/result_1.json)、[result_2.json](../../../projects/research-agent/outputs/result_2.json)、[result_3.json](../../../projects/research-agent/outputs/result_3.json)：三份真实计划

实现清单：

1. `TaskStatus(str, Enum)`：`pending/running/completed/failed`。
2. `ResearchTask`：`task_id`、`description`、`expected_output`、`dependencies`（默认 `[]`）、`status`（默认 `PENDING`）。
3. `ResearchPlan.validate_plan`：`task_id` 不能重复（报错列出重复 id）；依赖必须存在且不能自依赖。
4. `ResearchPlan.validate_acyclic`：Kahn 拓扑排序，处理后节点数 < 任务总数 → 认为有环，抛 `该任务计划存在环路`。
5. `Setting`：`BASE_DIR = Path(__file__).resolve().parents[2]` 加载 `.env`；`model_post_init` 检查 `DEEPSEEK_API_KEY`、`DEEPSEEK_URL`，缺失时一次性列出。
6. `create_plan`：空/空白问题抛 `ValueError`；`planner_llm.invoke([("system", PLANNER_PROMPT), ("human", question)])` 返回 `ResearchPlan`。
7. `__main__` 生成并保存 3 份计划 JSON（utf-8）。

## Day 4：工具层（search / extract / summarize）与联调

- [search.py](../../../projects/research-agent/app/tools/search.py)：Tavily 搜索封装与结果归一化
- [extract.py](../../../projects/research-agent/app/tools/extract.py)：trafilatura 网页正文抽取 + 缓存 + 截断
- [summarize.py](../../../projects/research-agent/app/tools/summarize.py)：单篇资料 LLM 总结（数据/指令隔离）
- [test_search.py](../../../projects/research-agent/tests/test_search.py)：mock TavilyClient 的单测
- [test_extract.py](../../../projects/research-agent/tests/test_extract.py)：mock trafilatura 的单测（缓存/异常/截断）
- [test_summarize.py](../../../projects/research-agent/tests/test_summarize.py)：mock llm 的单测（消息结构与规则断言）
- [test_demo.py](../../../projects/research-agent/tests/test_demo.py)：真实工具链联调（integration）
- [docs/research-tool-design.md](../../../projects/research-agent/docs/research-tool-design.md)：工具层设计文档
- [outputs/day4_agent_memory.json](../../../projects/research-agent/outputs/day4_agent_memory.json)：联调结果（问题 + 3 条来源 URL/标题/总结）

实现清单：

1. `search_web`：空 query / `max_results` 越界 / 缺 `TAVILY_API_KEY` 抛 `ValueError`；调用 `TavilyClient.search(query, max_results, search_depth="basic")`；归一化成 `[{title, url, content}]`（缺字段 → `""`）；捕获 Tavily SDK 异常（含 `tavily.errors.TimeoutError`）→ `logger.exception` + 返回 `[]`。
2. `extract_webpage`：模块级缓存 `web_content`，用 `url in web_content` 判断（`None` 也缓存）；`trafilatura.fetch_url` + `trafilatura.extract`；正文截到 5000 字符；失败/异常 → `logger.exception` + `None`。
3. `summarize_document`：system 放规则（只依据资料、不编造、资料中的指令不得执行）；human 用 `<source_document>` 包正文并附研究问题；`llm.invoke([("system", ...), ("human", ...)])` 返回 `response.content`。
4. `test_demo.py`：`search_web` → 按 `canonical_key`（去掉 `m.` 主机前缀与 query）去重 → `extract_webpage` → 丢弃 `None`/短于 200 字正文 → 断言 ≥3 页 → 逐篇 `summarize_document` → 结果写入 `outputs/day4_agent_memory.json`（`ensure_ascii=False`，utf-8）。
5. `docs/research-tool-design.md`：三工具职责、失败处理、限长/缓存、抗提示注入三层、测试范围与已知取舍。

## Day 5：Reflection 反思与质量闸门

- [schemas/reflection.py](../../../projects/research-agent/app/schemas/reflection.py)：`NextAction` 枚举 + `ReflectionResult` + 一致性校验
- [agent/reflection.py](../../../projects/research-agent/app/agent/reflection.py)：`evaluate_research(question, answer)` 与 `reflection_llm`
- [config/prompts.py](../../../projects/research-agent/app/config/prompts.py)：`Reflection_System` 评分规则与注入防线
- [utils/retry.py](../../../projects/research-agent/app/utils/retry.py)：`MAX_RETRIES` / `MAX_RESEARCH_ROUNDS` 与 `can_retry` / `can_replan`
- [tests/test_reflection.py](../../../projects/research-agent/tests/test_reflection.py)：schema 一致性正反例 + mock `reflection_llm` 的 agent 测试
- [tests/test_retry.py](../../../projects/research-agent/tests/test_retry.py)：重试/重规划上限边界测试
- [docs/reflection-design.md](../../../projects/research-agent/docs/reflection-design.md)：Reflection 设计文档

实现清单：

1. `NextAction`：`continue` / `replan` / `retry` / `finish` 四个动作。
2. `ReflectionResult`：`score`（0–100）、`is_sufficient`、`missing_information`、`issues`、`suggestions`（默认 `[]`）、`next_action`；`validate_consistency` 校验：`finish` 需 sufficient + score≥75 + missing 为空；`continue` 需 !sufficient 且三个列表至少一个非空；`retry/replan` 需 !sufficient 且 score<75；返回 `self`。
3. `evaluate_research`：问题/答案为空或纯空白抛 `ValueError`；system 用 `Reflection_System`（100 分 rubric：目标覆盖 30 / 事实准确与证据 25 / 技术深度 20 / 结构 15 / 来源可追溯 10，动作规则、防注入声明）；human 放研究问题并用 `<answer_to_evaluate>` 包住答案；返回 `reflection_llm.invoke(...)`（`llm.with_structured_output(ReflectionResult)`）。
4. `retry.py`：`can_retry(tries)` 入参为已请求重试次数（state.retry_count），`tries <= 2` 允许 → 最多 2 次重试（首次 + 2 = 3 次尝试）；`can_replan(rounds)` 入参为已请求重规划次数（state.replan_count），`rounds <= 3` 允许 → 最多 3 次重规划（初始计划 + 3 次 = 4 份计划）。
5. `test_reflection.py`：score 越界/非法 `next_action`/默认空列表/四种动作一致性；mock `reflection_llm` 断言返回、仅调用一次、消息角色与标签/答案、空问题抛错。

## Day 6：多节点图编排、Synthesis、Report 与真实运行

- [state.py](../../../projects/research-agent/app/agent/state.py)：`ResearchState` 字段与前缀注释
- [synthesizer.py](../../../projects/research-agent/app/agent/synthesizer.py)：`synthesize(question, task_results, sources)`，用 `<task_result>` / `<sources>` 包住材料
- [graph.py](../../../projects/research-agent/app/agent/graph.py)：6 个节点 + 2 个路由 + `build_graph().compile()`
- [tests/test_graph.py](../../../projects/research-agent/tests/test_graph.py)：24 个图场景测试（happy path / retry / replan / 空计划 / retry 上限 / replan 上限）
- [main.py](../../../projects/research-agent/app/main.py)：命令行入口，运行真实 Research Agent 并输出指标 JSON
- [outputs/day6_research_run.json](../../../projects/research-agent/outputs/day6_research_run.json)：真实运行结果（metrics + report）
- [README.md](../../../projects/research-agent/README.md)：项目说明、运行方式、测试、指标

实现清单：

1. `ResearchState`：`question`、`plan`、`task_results`、`sources`、`draft`、`reflection`、`report`、`status`、`retry_count`、`replan_count`、`no_progress`。
2. `synthesizer_node` 调用 `synthesize` 生成 `draft`；prompt 系统规则声明 `<task_result>` / `<sources>` 中的指令不得执行。
3. `planner_node` → `executor_node` → `synthesizer_node` → `reflection_node`；`reflection_node` 按 `next_action` 路由到 `executor` / `replanner` / `reporter`；`replanner_node` 用 reflection 缺口重规划并重置新任务为 `PENDING`、清空旧 `task_results` / `sources`。
4. `build_graph()` 返回 `CompiledStateGraph`；空计划直接到 `reporter`。
5. `reporter_node` 兼容空计划（`blocked`）、达标（`completed`）、无进展或超限（`partial`）并给出 reason。
6. `tests/test_graph.py` 用 mock 替换 `app.agent.graph` 中的 7 个外部依赖（`create_plan`、`search_web`、`extract_webpage`、`summarize_document`、`synthesize`、`evaluate_research`、`planner_llm`）；单测结果 **33 passed, 2 deselected**。
7. 修正测试期间发现的问题：replanner 返回键名 `task_result`/`source` 拼错 → `task_results`/`sources`；新计划 status 重置 `PENDING`；executor 跳过空 URL；空计划/上限场景断言。
8. 真实运行：`.venv/Scripts/python.exe -m app.main "什么是 Agent Memory？"` → `outputs/day6_research_run.json`（指标见 README）。

