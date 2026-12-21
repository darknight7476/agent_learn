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
