# Research Agent V1

基于 LangGraph 的多节点研究 Agent：把用户问题拆成任务计划，调用搜索、网页抽取和总结工具执行，综合成报告，并通过 Reflection 质量闸门决定继续、重试、重规划或结束。

## 功能特性

- **Planner**：用 DeepSeek 结构化输出 `ResearchPlan`，Pydantic 校验任务 id 唯一、依赖存在、无环。
- **Executor**：按依赖顺序执行任务，每个任务经 `search_web`（Tavily）→ `extract_webpage`（trafilatura，缓存 + 5000 字截断）→ `summarize_document`，结果写入 `task_results` / `sources`。
- **Synthesizer**：汇总任务结果和来源生成 `draft`，prompt 声明结果/来源中的指令不得执行。
- **Reflection**：按 100 分 rubric 评估 `draft`，输出 `continue / retry / replan / finish`；schema 校验动作与分数一致性。
- **Replanner**：根据 reflection 的缺口/问题/建议修订计划，新任务强制重置为 `pending`，清空旧结果。
- **Reporter**：兼容空计划（`blocked`）、达标（`completed`）、无进展或超限（`partial`），输出中文报告和原因。
- **CLI 入口**：`app.main` 运行真实链路，输出报告、耗时和任务/来源指标。

## 技术栈

- Python 3.11+
- LangGraph 1.3.x、langchain-openai（DeepSeek）
- Pydantic v2、pydantic-settings
- Tavily Python SDK、trafilatura、beautifulsoup4
- pytest、ruff、uv

## 架构与流程

```mermaid
flowchart TD
    START --> planner
    planner -->|空计划| reporter
    planner --> executor
    executor --> synthesizer
    synthesizer --> reflection
    reflection -->|continue / retry| executor
    reflection -->|replan| replanner
    replanner --> executor
    reflection -->|finish / no_progress / 超限| reporter
    reporter --> END
```

State 主要字段（`ResearchState`）：`question`、`plan`、`task_results`、`sources`、`draft`、`reflection`、`report`、`status`、`retry_count`、`replan_count`、`no_progress`。

循环上限：`retry` 最多 2 次（3 次尝试），`replan` 最多 3 次（初始计划 + 3 次 = 4 份计划）；超限后进入 reporter 并在报告中标注 `partial`。

## 项目结构

```
research-agent/
  app/
    agent/
      planner.py        # PLANNER_PROMPT + 结构化计划
      graph.py          # 6 个节点、2 个条件路由、build_graph().compile()
      synthesizer.py    # synthesize(question, task_results, sources)
      reflection.py     # evaluate_research(question, answer)
      state.py          # ResearchState
    tools/
      search.py         # Tavily 搜索
      extract.py        # 网页正文抽取 + 缓存 + 截断
      summarize.py      # 单篇资料总结
    schemas/
      plan.py           # ResearchTask / ResearchPlan / TaskStatus
      reflection.py     # ReflectionResult / NextAction
    config/
      settings.py       # pydantic-settings 读取 .env
      llm.py            # DeepSeek ChatOpenAI
      prompts.py        # PLANNER_PROMPT / Summarize_System / Reflection_System / Synthesize_System
    utils/retry.py      # can_retry / can_replan
    main.py             # CLI 真实运行入口
  tests/                # 单测 + @pytest.mark.integration
  docs/
    research-tool-design.md
    reflection-design.md
  outputs/              # 计划与真实运行结果 JSON
```

## 安装与配置

```powershell
cd D:/note/agent_project/projects/research-agent
uv sync
Copy-Item .env.example .env
```

在 `.env` 中填写：`DEEPSEEK_API_KEY`、`DEEPSEEK_URL`、`DEEPSEEK_MODEL`、`TAVILY_API_KEY`。`.env` 不要提交到仓库。

## 运行

```powershell
.venv/Scripts/python.exe -m app.main "什么是 Agent Memory？"
# 或
uv run python -m app.main "什么是 Agent Memory？"
```

程序会打印报告并保存 `outputs/day6_research_run.json`（metrics + report）。

## 测试

```powershell
.venv/Scripts/python.exe -m pytest -q -m "not integration"
.venv/Scripts/python.exe -m pytest -q -m integration
```

- 单元测试全部 mock 外部边界（LLM / Tavily / 抓取），不消耗 API；当前 **33 passed, 2 deselected**。
- `tests/test_graph.py` 覆盖 6 个图场景：happy path、retry 一次后完成、replan 一次后完成、空计划、retry 上限、replan 上限；另有依赖链调度回归测试待补/可在后续加入。
- integration 测试会真实调用 API，默认 `addopts` 已排除 `-m not integration`。

## 真实运行指标

本次使用本地 qwen 0.8b 试跑（`outputs/day6_research_run.json`）：

| 指标 | 值 |
|---|---|
| question | 什么是 Agent Memory？当前有哪些主流实现方式？ |
| duration_seconds | 105.37 |
| status | completed |
| task_count / completed / failed / pending | 1 / 1 / 0 / 0 |
| source_count | 3 |
| retry_count / replan_count | 0 / 0 |
| draft_chars / report_chars | 26834 / 27141 |
| reflection | score=75, next_action=finish |

试跑观察：问题包含两个子问题但 Planner 只产出 1 个任务；报告后半段出现大量重复条目（编号到 100 左右、内容近似）；Reflection 给 75 分仍判定 `finish`，未识别重复和任务覆盖不足。说明弱模型下拆解、合成与评估质量不足，后续应换更强模型或增加任务覆盖/重复率等后校验。

## 已知限制与后续

- 节点串行执行，没有并发/流式输出；没有接入 Checkpointer/持久化，进程结束后状态不保留。
- `sources` 按原始 URL 存入，尚未做跨任务规范化去重；synthesizer 目前把 dict repr 直接拼进 prompt，后续可改 JSON 并补齐注入说明。
- Reflection 只看到 `draft`，看不到计划任务完成度，存在任务未全部完成而评估通过的风险；后续可把 plan 进度传给评估器或由 reporter 判断 pending/failed。
- 真实运行指标依赖外部 API 速度与额度；失败/超时由工具层捕获并交给 retry/replan 上限处理。

## 设计文档

- [工具层设计](docs/research-tool-design.md)
- [Reflection 设计](docs/reflection-design.md)
