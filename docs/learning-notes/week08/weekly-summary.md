# 本周总结

## 进行中记录（Day 1–2）

### 环境决策

- 依赖管理回归 uv（pyproject + uv.lock 单一真源）：torch 2.14.1+cu130 通过 `[[tool.uv.index]]` + `[tool.uv.sources]` 绑定 pytorch-cu130 源；曾用 pip 装错环境，已纠正。
- 显卡驱动 581.08 支持 CUDA 13；BGE 下载走 HF_ENDPOINT=hf-mirror.com。

### 验收数据（Day 2）

- GPU：torch.cuda.is_available() = True，RTX 3060 Laptop。
- Encoder：单条 `(512,)`、批量 `(2, 512)`、维度 512（模型获取）、逐行 norm `[1.0, 0.99999994]`。

### 问答与纠错摘要

- Day 1 Q-R2：单条 encode shape 是 `(512,)` 不是 `(1, 512)`（源码 `is_singular_input` 证据）。
- Day 2：encode_text 吃列表静默返回 `(2, 512)`（验收假阳性）；Frobenius norm 1.414 = √2 恰证明两行都是单位向量。
- 归一化统一原理：COSINE 下混用不炸（逐对缩放不变），DOT 下悄悄变差；统一为未来度量。

### 遗留清单

- [ ] `examples/` 目录名与计划（`experiments/`）不一致，待统一。
- [ ] encoder main 里 `text` 变量装列表的命名问题（已提醒 2 次）。
- [ ] Day 3：`uv add pymupdf pytest`；PDF 解析 / 清洗 / Chunking（500/100）。
- [ ] 周末：pytest 基础测试、README、检索效果记录表。


