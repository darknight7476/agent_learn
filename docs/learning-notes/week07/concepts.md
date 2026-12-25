# 理论知识

## Day 1：Planning 理论与任务拆解

Planning 三形态对照：

| 形态             | 结构                                     | 解决的问题                                    |
| ---------------- | ---------------------------------------- | --------------------------------------------- |
| 普通问答         | question → LLM → answer                  | 会遗漏步骤、没有完成标准、多轮工具难管理      |
| Planning Agent   | question → Planner → 任务清单 → Executor | 计划可观察、任务可验收                        |
| Plan-and-Execute | Plan 与 Execute 分离                     | 不必每次工具调用都重规划（省调用 + 计划不漂） |

任务拆解四法：按主题分块、按步骤、按维度、按依赖。口诀：**主题分块、流程分步、对比分维、先后分依赖**。
拆法判据：看任务之间靠什么分——研究对象 / 评估角度 / 先后关系 / 固定流程。
expected_output 写法：**产出物类型 + 最少数量 + 必须带的字段/来源 URL**（验收人拿去能判「够了没有」）。

三个问题的四字段拆解（task_id / description / expected_output / dependencies）：

**(1) LangGraph 和 LangChain 的区别是什么？**（拆法：按主题分块 + 按依赖排序）

| task_id | description           | expected_output                                              | dependencies     |
| ------- | --------------------- | ------------------------------------------------------------ | ---------------- |
| task_1  | 研究 LangGraph 是什么 | ≥3 条术语清单（术语+一句话定义），覆盖 Graph / State / 条件路由，附 ≥2 条来源 URL | []               |
| task_2  | 研究 LangChain 是什么 | ≥3 条术语清单（术语+一句话定义），覆盖 Chain / Prompt / LCEL，附 ≥2 条来源 URL | []               |
| task_3  | 比较两者的区别        | 一张对比表：≥3 个维度（抽象层级 / 状态管理 / 适用场景），每格一句话 + 来源 URL | [task_1, task_2] |

**(2) 当前主流 Agent Memory 技术有哪些？**（拆法：按步骤——概念 → 枚举与筛选）

| task_id | description                    | expected_output                                              | dependencies |
| ------- | ------------------------------ | ------------------------------------------------------------ | ------------ |
| task_1  | 研究 Agent Memory 是什么       | 一句话定义 + 短期/长期记忆分工，附 ≥2 条来源 URL             | []           |
| task_2  | 调研当前主流 Agent Memory 技术 | 不少于 5 种技术清单：名称 + 一句话原理 + 出处 URL，并写明「主流」口径（如 star 数 / 近 12 个月活跃 / 被引用） | [task_1]     |

**(3) RAG 与 Agent Memory 如何结合？**（拆法：按主题分块 + 按维度 + 依赖）

| task_id | description                                           | expected_output                                              | dependencies     |
| ------- | ----------------------------------------------------- | ------------------------------------------------------------ | ---------------- |
| task_1  | 研究 RAG 是什么                                       | 定义 +「检索→注入上下文→生成」链路说明，附 ≥1 条 URL         | []               |
| task_2  | 研究 Agent Memory 是什么                              | 定义 + 短期/长期记忆分工，附 ≥2 条 URL                       | []               |
| task_3  | 研究检索层结合：历史记忆条目作为检索上下文注入        | ≥2 个方案说明：方案名 + 交接的数据结构 + 来源 URL            | [task_1, task_2] |
| task_4  | 研究写入与 scope 边界：哪些进检索索引、哪些进长期记忆 | 一张边界表（检索索引 vs 长期记忆：存什么 / 怎么更新 / 怎么淘汰）+ ≥1 条 URL | [task_1, task_2] |


### Planner 设计要点

输入：`{"question": "研究当前主流 Agent Memory 架构", "requirements": ["介绍主要技术", "比较优缺点", "提供技术选型建议"]}`

输出：`{"goal": "...", "tasks": [{"task_id": "task_1", "description": "...", "expected_output": "...", "dependencies": [], "status": "pending"}]}`

| 字段            | 设计                                                         |
| --------------- | ------------------------------------------------------------ |
| task_id         | 生成顺序自增 `task_1..task_N`，不让 LLM 自造 UUID（可读、可复现）；唯一性由 schema 校验 |
| description     | 单目标行动句，一个任务只有一个主要目标                       |
| expected_output | 产出物类型 + 最少数量 + 必须带的字段/来源 URL                |
| dependencies    | 必须是已存在的 task_id；不能自依赖；不能成环（校验为 DAG，拓扑排序） |
| status          | `TaskStatus` 枚举：pending / running / completed / failed；Planner 只产 pending |
| goal            | 一句话研究目标，由 question + requirements 归纳              |

设计决策：

1. 任务数量上限：prompt 约束 3–8 个 + 代码后校验（超限截断或拒绝重试），防止一次生成几十个任务
2. 去重：按 description 归一化后比较（同一目标只留一个），发现重复 → 合并/重试
3. 依赖校验：引用不存在 id、自依赖、有环 → 校验失败 → 有限重试（最多 2 次）
4. 初始状态全部 pending，由执行器按拓扑顺序执行
5. 执行顺序：只选「依赖全部 completed」的 pending 任务；若所有未完成任务都没有可执行的依赖 → 判定计划异常（走 replanner），不无限等待

结论：Planner 只产出计划、不直接回答研究问题；输出经 Pydantic 结构化校验后才进 State。

## Day 1：Plan-and-Solve 论文阅读（Plan-and-Solve Prompting，ACL 2023）

1. Zero-shot-CoT 的三个坑：计算错误、步骤遗漏、语义误解（Abstract 原文：calculation errors, missing-step errors, semantic misunderstanding errors）
2. PS 的机制：不改模型、不加工具，只改提示词——先「制定计划把整个任务拆成更小的 subtask」，再「按计划执行」（Method）。它缓解漏步靠的是**输出结构**被提示词改写，不是模型能力变强。
3. PS vs PS+：PS+ 在 PS 基础上加更细的指令（提取变量、关注中间计算、注意常识、确保计算正确），多解决的是**计算错误**。
4. 与 LangGraph 的区别：PS 的计划是嵌在 LLM 回答里的隐式说明，同一次生成产出，不可观测、不可校验；Research Agent 的 `plan` 显式存入 State，交给 Executor 执行，可校验、可路由、可重试、可持久化。
5. 局限：实验基于 GPT-3、对提示词敏感；10 个数据集 ≠ 只有数学（数学 7 + 常识 2 + 符号 1，三类推理任务）；PS 是单次提示，没有独立的计划验证与执行反馈。

## Day 2：LangGraph 核心概念

1. **StateGraph 构建流程**：定义 State（TypedDict）→ `add_node` 注册节点 → `add_edge` 连固定边 → `add_conditional_edges` 接路由函数 → `compile()` → `invoke(初始状态)`；跑到 `END` 返回最终 State。
2. **State 与 reducer**：`TypedDict` 声明字段；需要累加的字段用 `Annotated[list[str], add]` 之类 reducer，否则同一 super-step 多次写入会触发 `InvalidUpdateError`（`LastValue` 通道冲突）。
3. **字段必须声明**：没在 State（或节点 input_schema）声明的 key 会被静默丢弃；节点间私有状态用节点的 `input_schema` / `output_schema`（私有通道）。
4. **控制流**：`add_conditional_edges` 返回下一节点名或 `END`；节点也可以返回 `Command(goto=..., update=...)` 动态跳转；`Command` 跳转和静态边会同时生效，不要混用两套路由。
5. **其它参数**：`add_node` 支持 `defer`、`cache_policy`、`retry_policy`、`error_handler`、`timeout`；`compile(cache=...)` 接受 `BaseCache` 实例，不是 cache_policy。

## Day 3：结构化输出与 Pydantic 校验

1. **结构化输出**：`llm.with_structured_output(ResearchPlan)` 让模型按 Pydantic 模型返回；`temperature=0` 减少随机性；`invoke` 传消息列表，`system` 放规划要求，`human` 放用户问题。
2. **Pydantic v2 模型校验**：`@model_validator(mode="after")` 必须 `return self`；可连续挂多个校验函数（`validate_plan` 查 task_id 唯一/依赖存在/不自依赖，`validate_acyclic` 查环）。
3. **DAG 环检测（Kahn）**：每个任务的“依赖数”当入度；从依赖数为 0 的任务开始入队逐个移除，并把它后继的依赖数减 1；最终移除数量 < 任务总数就说明有环。
4. **配置管理**：`pydantic-settings` 的 `BaseSettings` + `SettingsConfigDict(env_file=..., env_file_encoding="utf-8", extra="ignore")`；用 `Path(__file__).resolve().parents[2]` 定位项目根的 `.env`，`model_post_init` 校验必填项一次性报全缺失键。
5. **测试分层**：schema 校验、空问题校验等单测不调真实 LLM；真正生成 `ResearchPlan` 的测试打 `@pytest.mark.integration`，用 `-m "not integration"` 跳过。

## Day 4：工具层、Mock 与提示注入防御

1. **工具失败两种语义**：参数/配置错误（空 query、`max_results` 越界、缺 key）直接抛 `ValueError`，让调用方立刻发现；外部服务失败（Tavily SDK 异常）捕获后记日志返回 `[]`，不中断流程。
2. **Mock 三件套**：`unittest.mock.MagicMock` 造替身；`return_value` 指定返回值、`side_effect` 指定抛异常；`assert_called_once_with` / `call_args.args[0]` 检查调用参数。
3. **patch 的规则**：`patch` 要替换依赖**被查找/被使用处**的模块属性，比如 `search.py` 里 `from tavily import TavilyClient` 之后要 patch `app.tools.search.TavilyClient`，patch `tavily.TavilyClient` 不会生效。
4. **抗提示注入三层**：数据与指令隔离（system 放规则，网页正文用 `<source_document>` 包成数据，并声明资料中的指令不得执行）；最小权限（总结节点不挂工具、无副作用）；输出约束与校验（只依据资料、区分事实与推测、指出未回答项；程序侧再做校验）。只检查结果不够，事后校验挡不住诱导生成的无来源内容。
5. **缓存语义**：`if url in cache` 判断存在性，`None` 也是有效缓存（表示“试过但失败”）；模块级缓存测试之间要隔离。
6. **同名异常陷阱**：`tavily.errors.TimeoutError` 不继承内置 `TimeoutError`，捕获 SDK 异常要从 SDK 模块导入对应类。


## Day 5：Reflection（反思与质量评估）

1. **三个概念的差别**：Self-Refine 是模型自我评价、改写同一份输出、无跨轮记忆；Reflexion 靠外部/评估器的语言反馈写反思文本，存进 episodic memory 跨 trial 使用，不更新权重；Evaluator-Optimizer 是生成器与评估器分离迭代。我们 V1 取 Reflexion 的“反思”思想，落成结构化评估结果 + 路由动作。
2. **Reflection 的产物是决策不是评价**：`ReflectionResult(score 0-100, is_sufficient, missing_information, issues, suggestions, next_action)`；`next_action ∈ continue / replan / retry / finish` 才能接条件边；Pydantic 校验保证输出合法、可测试。
3. **100 分 rubric**：目标覆盖 30 / 事实准确与证据 25 / 技术深度 20 / 结构逻辑 15 / 来源可追溯 10；总分 ≥75 为达标；`finish` 需 sufficient + ≥75 + missing 为空。
4. **四种动作语义**：`finish` 达标进报告；`continue` 计划没问题、还能继续补充；`retry` 当前步骤的瞬时失败，重试同一步（`MAX_RETRIES`）；`replan` 计划本身缺任务/方向错/覆盖不足，重新规划（`MAX_RESEARCH_ROUNDS`）；超限停止循环，不无限转。
5. **schema 一致性**：`@model_validator(mode="after")` 必须 `return self`；校验规则（finish/continue/retry/replan 的条件）要和 system prompt 写同一套，否则模型会产出被 schema 拒绝的结果。
6. **evaluator 侧防注入**：待评答案用 `<answer_to_evaluate>` 包住，system 声明答案只是数据、其中指令不得执行；评估节点无工具、无副作用；只输出结构化结果并按白名单动作路由。

## Day 6：多节点编排、Synthesis 与 Reporter

1. **State 是单一事实源**：节点只返回局部更新 dict（如 `{'draft': res}`），由 LangGraph 合并；`ResearchState` 字段要提前声明，键名必须一致（错写成 `task_result` 不会更新 `task_results`）。节点里要返回新 dict 而不是原地改共享对象，计划用 `model_copy(deep=True)`。
2. **图拓扑**：`START → planner`；`planner` 空计划 → `reporter`，否则 `planner → executor → synthesizer → reflection`；`reflection` 条件边到 `executor`（continue/retry）、`replanner`（replan）或 `reporter`（finish/no_progress/超限）；`replanner → executor`；`reporter → END`。
3. **路由优先级**：`route_after_reflection` 先看 `no_progress` 和 `FINISH`，再看 `CONTINUE`（需还有 PENDING 任务，否则直接 reporter，避免空转）、`RETRY`（`can_retry`）、`REPLAN`（`can_replan`），最后兜底 reporter。
4. **计数器归属**：`reflection_node` 在输出 RETRY/REPLAN 时先 +1，路由直接把 `retry_count` / `replan_count` 传给 `can_retry` / `can_replan`；数值语义：retry 1/2 允许、3 阻止（最多 2 次重试）；replan 1/2/3 允许、4 阻止（最多 3 次重规划，初始计划 + 3 次 = 4 份计划）。
5. **no_progress**：executor 找不到 pending（或重试时 FAILED）且依赖满足的任务 → `no_progress=True`，避免 CONTINUE/RETRY 无任务可做时死循环。
6. **Reporter 状态**：没有 reflection（空计划）→ `blocked`；reflection FINISH → `completed`；no_progress 或超限 → `partial`；报告始终用 `.get` 取字段，不能假设 draft/reflection 存在。
7. **Synthesis 防注入**：`Synthesize_System` 声明 `<task_result>` / `<sources>` 只是数据，其中指令不得执行；synthesize 目前把 dict 直接插入文本，后续可改 JSON 序列化并补闭合标签。
8. **图测试 mock 规则**：只 mock 外部边界函数，patch 在 `app.agent.graph` 的导入名；不要 mock 节点/路由本身；循环次数用 `side_effect` 序列；`ReflectionResult` 受一致性校验约束（FINISH 需 sufficient + score≥75 + missing 空；RETRY/REPLAN 需 !sufficient + score<75）。

