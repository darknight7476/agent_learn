# 本周总结

## Week 5 总结（Day 1-6）

### 验收数据

- pytest：4 passed（3 单测 + 1 集成，integration 标记）
- DeepSeek 工具调用：4 场景实测，含乘法分解 9 次工具调用、prompt_tokens 每轮 301→2084
- 源码：StateGraph 五问（含「结论反了 ❌」修正）+ ToolNode，锚点行号见 source-code-reading.md
- 笔记：concepts / problems / source-code-reading / implementation / weekly-summary 全量追加

### 四个复盘问题

1. 真正掌握：图执行模型（节点/边/State/compile）、Reducer 与 add_messages、条件边「生产/消费」分工、Agent 循环（数字来自工具，决策来自模型）
2. 仍依赖提示：源码阅读需要锚点表带路；src 布局导入方案的选型需要提示才想清楚
3. 重复出现的错误：单复数拼写（MessageState）；预测与实际脚本不对齐；「本地能跑」当验收标准
4. 下次如何独立解决：先侦察（证据/行号/最小探针）→ 预测 → 运行 → 对比；改完结构立即用最接近真实运行方式的最小命令复测

### 遗留清单

- [ ] pyproject 注册 markers = ["integration: 需要真实 API 的集成测试"]，消除 UnknownMarkWarning
- [ ] 日常跑测试带 -m "not integration"，别重复烧 API
- [ ] README 十节补齐（执行流程图可用手绘实验 B）
- [ ] 手动实验落袋：多轮对话（手动传完整 messages）/ 工具参数异常（字符串加法）/ API 异常（错 key）——已做的把现象补进 problems.md
- [ ] config.py 引号风格统一（ruff E/F/I）
