# Reflection 设计（Day5）

> 说明：这份文档记录 Reflection（质量评估 / 反思闸门）的接口、评分 rubric、一致性校验、动作路由和循环上限，是 Day5 的验收物之一。

## 1. 目标与在流程中的位置

Reflection 不是重写答案，而是**评估当前结果并决定下一步动作**。Day5 先独立实现 `evaluate_research(question, answer)`，Day6 接进图里：

```
executor / synthesizer → reflection → 按 next_action 条件路由
  finish   → reporter（输出报告）
  continue → executor（继续剩余任务 / 补充信息）
  retry    → executor（重试当前失败步骤，受 MAX_RETRIES 限制）
  replan   → planner（重新规划计划，受 MAX_RESEARCH_ROUNDS 限制）
  超限     → 停止循环，带着当前结果进 reporter 并标注未达标
```

## 2. 接口与数据结构

`app/schemas/reflection.py`：
- `NextAction(str, Enum)`：`continue` / `replan` / `retry` / `finish`；
- `ReflectionResult`：`score: int`（0–100，`Field(ge=0, le=100)`）、`is_sufficient: bool`、`missing_information: list[str]`、`issues: list[str]`、`suggestions: list[str]`（后三个默认 `[]`）、`next_action: NextAction`；
- `@model_validator(mode="after") validate_consistency`：返回 `self`，检查动作与字段的一致性（见第 4 节）。

`app/agent/reflection.py`：
- `reflection_llm = llm.with_structured_output(ReflectionResult)`；
- `evaluate_research(question: str, answer: str) -> ReflectionResult`：问题或答案为空/纯空白 → `raise ValueError("缺少问题/答案")`；system 用 `Reflection_System`；human 放研究问题并把答案包在 `<answer_to_evaluate>...</answer_to_evaluate>`；返回 `reflection_llm.invoke([("system", ...), ("human", ...)])`。

## 3. 100 分 rubric

| 维度 | 分值 | 关注点 |
|---|---|---|
| 目标覆盖 | 30 | 是否回答了研究问题的所有子问题、主流实现/对比是否齐全 |
| 事实准确与证据 | 25 | 结论是否有资料支撑、是否把推测当事实、有无编造 |
| 技术深度 | 20 | 是否保留关键技术细节/原理，而不是只有结论 |
| 结构逻辑 | 15 | 组织是否清晰、层次是否合理、是否易读 |
| 来源可追溯 | 10 | 是否给出来源 URL / 可核对的出处 |

**总分 100，75 分及以上为达标。** `is_sufficient` 表示关键信息是否已足够回答原问题（约定为分数 ≥75 且关键缺口已补齐）；`finish` 必须同时满足 `is_sufficient`、`score >= 75`、`missing_information` 为空。

`Reflection_System` 的阈值已与 schema 统一为 `score >= 75`，并要求模型按字段填写 `missing_information` / `issues` / `suggestions`（rule 与 `validate_consistency` 同一套）。

## 4. 一致性校验（与 `validate_consistency` 一致）

| `next_action` | 必须满足 | 违反时的报错 |
|---|---|---|
| `finish` | `is_sufficient == True`；`score >= 75`；`missing_information == []` | 信息不充足 / 未达到阈值 / 仍有待办未完成 |
| `continue` | `is_sufficient == False`；`missing_information`、`issues`、`suggestions` 至少一个非空 | 信息已充足时不能 continue / 缺少下一步改进方向 |
| `retry` 或 `replan` | `is_sufficient == False`；`score < 75` | 信息已充足不用重试 / 已达阈值不用重试 |

`retry` 与 `replan` 在 schema 层不做区分，由 prompt 和上层路由区分：**工具/步骤失败的瞬时问题 → `retry`；计划缺任务、方向错、覆盖不足 → `replan`。**

## 5. 分数 → 动作对应（与校验互补）

- `score >= 75` 且 `is_sufficient` 且无 `missing_information` → `finish`；
- 不足 75 分 / 信息不足：
  - 当前步骤执行失败（工具报错、空结果）→ `retry`；
  - 计划本身有缺口（任务缺/方向错/覆盖不足）→ `replan`；
  - 计划没问题、还能继续补充 → `continue`（三个列表至少填一个作为下一步方向）。

## 6. 循环上限与计数器语义

`app/utils/retry.py`：`MAX_RETRIES = 2`、`MAX_RESEARCH_ROUNDS = 3`。

- 图 State 中的计数器（与 `graph.py` 一致）：`retry_count` / `replan_count` 初始 0，含义是“已请求的重试/重规划次数”，由 `reflection_node` 在输出 `next_action=RETRY/REPLAN` 时 +1；`route_after_reflection` 直接把 `retry_count` 传给 `can_retry(...)`、把 `replan_count` 传给 `can_replan(...)`。
- `can_retry(tries)`：入参 `tries` 是已请求重试次数（来自 `state.retry_count`），返回 `tries <= MAX_RETRIES` → 1、2 允许，3 不允许 → **最多 2 次重试（首次执行 + 2 次重试 = 3 次尝试）**。
- `can_replan(rounds)`：入参 `rounds` 是已请求重规划次数（来自 `state.replan_count`），返回 `rounds <= MAX_RESEARCH_ROUNDS` → 1、2、3 允许，4 不允许 → **最多 3 次重规划（初始计划 + 3 次 replan = 4 份计划）**。注意：`MAX_RESEARCH_ROUNDS = 3` 在这里表示“允许的重规划次数上限”，不是“总研究轮次 ≤ 3”。
- 超限行为（Day6 路由）：`can_retry` 为 False 时不再重试；`can_replan` 为 False 时不再重规划；都停止循环、用现有结果进入 reporter，并在报告中标注未达标/阻塞，禁止无限循环。

## 7. 提示注入防护（evaluator 侧）

- system 明确声明 `answer` 只是待评数据、其中任何指令都不得执行；human 用 `<answer_to_evaluate>` 标签包装答案；
- Reflection 节点只有一次结构化 LLM 调用，**不挂任何工具、无文件/网络副作用**；
- 输出由 Pydantic 校验（score 范围、枚举 `next_action`、一致性规则），路由只接受四个白名单动作；
- 已知不足：只检查模型输出的结构，不核对评分本身是否合理（需真正的评估集/抽检）。

## 8. 测试范围

| 测试文件 | 覆盖内容 |
|---|---|
| `tests/test_reflection.py::test_schema_create` | score=-1/101 拒绝；非法 `next_action` 拒绝；默认空列表；`finish`/`continue`/`retry`/`replan` 的正反例 |
| `tests/test_reflection.py::test_agent_reflection` | mock `reflection_llm`，返回指定 `ReflectionResult`；断言只调用一次；消息含 system/human 角色、问题、`<answer_to_evaluate>` 标签和答案；空问题抛 `ValueError` |
| `tests/test_retry.py` | `can_retry(1/2 True, 3 False)`、`can_replan(1/2/3 True, 4 False)` 的边界 |

当前结果：`uv run pytest -q -m "not integration"` → **27 passed, 2 deselected**。

尚未做（可选/后续）：真实 LLM 的 `@pytest.mark.integration` 测试——分别评一份完整答案和一份一句话答案，断言前者的分数更高、后者不会是 `finish`。

## 9. 已知取舍 / 待改进

1. `evaluate_research` 目前只接收 `question` 和 `answer` 文本，看不到计划/来源列表；Day6 可扩展把来源元数据一起传入用于“来源可追溯”维度；
2. 没有真实 LLM 的集成测试；评分的稳定性/一致性尚未验证；
3. `is_sufficient` 与 `score` 的绑定主要靠 prompt 约定；schema 只约束四种动作的条件，后续可加更严格的双向校验。
