# 本周总结

## 本周目标

完成 Research Agent V1：Planner → Executor（工具链）→ Synthesizer → Reflection 质量闸门 → Replanner → Reporter，具备可运行 CLI、单元测试和真实运行指标。

## 验收数据

- 单测：`.venv/Scripts/python.exe -m pytest -q -m "not integration"` → **33 passed, 2 deselected**（1 warning，urllib3 SOCKS 可选依赖提示）。
- 图场景：`tests/test_graph.py` → happy path / retry 一次 / replan 一次 / 空计划 / retry 上限 / replan 上限 共 6 条（依赖链场景测试待补）。
- 真实运行（本地 qwen 0.8b 试跑）：用时 105.37s，status=completed，tasks=1（completed 1 / failed 0 / pending 0），sources=3，retry=0，replan=0，draft=26834 字符，report=27141 字符，reflection score=75 finish；结果见 `outputs/day6_research_run.json`。
- 关键修复：executor 按依赖逐轮调度（修复真实运行中 6 个任务只完成 1 个、仅 1 个来源的问题）；replanner State 键名改为 `task_results` / `sources`，新计划任务重置 `PENDING`；计数口径与测试/文档统一。

## 问题与教训

1. 图编排先保证可 `py_compile` + `build_graph().compile()`，节点字段一律 `.get`，空计划/无 reflection 路径要单独测试。
2. State 键名必须和 `state.py` 逐字核对；拼错键（`task_result`/`source`）不会报编译错误，靠测试断言旧结果被清空才能发现。
3. 测试 mock 外部边界而不是节点/路由；patch 要打在 `app.agent.graph` 的使用处；`ReflectionResult` 必须满足一致性校验。
4. 真实运行比 mock 更能暴露调度问题：`executor` 预计算一次 `runnable` 只执行首层任务，需按依赖反复调度到没有新任务可执行为止。
5. 计数器语义要先写文档：当前 `retry_count` 1/2 允许、3 阻止（最多 2 次重试）；`replan_count` 1/2/3 允许、4 阻止（最多 3 次重规划）。
6. 本地 qwen 0.8b 试跑暴露了弱模型的三个质量问题：Planner 对含两个子问题的问题只拆出 1 个任务；Synthesizer 输出大量重复条目（27k 字符、重复到编号 100）；Reflection 给 75 分就 `finish`，未识别重复与覆盖不足。

## 遗留与下一步

- 补依赖链调度回归测试（防止 executor 只跑首层任务）。
- 将真实链路做成 `@pytest.mark.integration` 自动化测试并记录指标。
- 接入 Checkpointer/持久化，加入并发任务、来源规范化去重、synthesizer JSON 序列化与注入防护强化。
- 让 Reflection 感知计划完成度，避免任务未全部完成时评估通过。
- 完善 `.env.example` 与 GitHub 提交说明；不要把 `.env` 提交到仓库。
- 弱模型问题：换用更强模型跑正式指标，或在 Planner 后加任务覆盖校验、Synthesizer/Reporter 加长度与重复检测、Reflection 增加重复/覆盖硬校验。

## 本周验收清单

- [x] Planner / schema 校验与真实计划生成
- [x] 工具层 search / extract / summarize 与抗注入声明
- [x] Reflection schema、评估与重试/重规划上限
- [x] LangGraph 六节点图与路由、Reporter 状态分类
- [x] 图场景单测 6 条，当前 33 passed
- [x] README 更新
- [x] 真实运行指标写入最终数字（本地 qwen 0.8b 试跑）
