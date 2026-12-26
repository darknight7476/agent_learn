# 自己实现的功能和代码

## Day 1：余弦相似度手写实验

- [embedding_similarity.py](../../../projects/knowledge-base/examples/embedding_similarity.py)：手写 cosine_similarity（只准 np.dot / np.linalg.norm）+ 三组测试向量
- [concepts.md](concepts.md)：Embedding 原理、三种距离度量、Qdrant size/distance、encode 返回 shape

实现清单：

1. `cosine_similarity(a, b)`：点积 / (模长乘积)，零模长返回 0.0，返回 Python float。
2. 三组测试：缩放向量（余弦 1.0、点积 28）、相近向量（0.9960）、正交向量（0.0），打印余弦/点积/欧氏距离。
3. 实验结论：缩放后点积变（14→28）余弦不变——"点积受模长影响、余弦只看方向"的实证。

## Day 2：EmbeddingEncoder（BGE 本地 GPU 封装）

- [encoder.py](../../../projects/knowledge-base/app/embedding/encoder.py)：`EmbeddingEncoder` 类 + `__main__` 验收脚本
- [pyproject.toml](../../../projects/knowledge-base/pyproject.toml)：torch/torchvision 绑定 pytorch-cu130 索引（uv 源配置）

实现清单：

1. `EmbeddingEncoder.__init__(model_name, device="cuda")`：本地缓存优先（`local_files_only=True`），失败回退联网下载。
2. `encode_text(text)`：单条编码，显式 `normalize_embeddings=True`，返回 `(512,)`。
3. `encode_batch(texts, batch_size=16)`：批量编码，同样归一化，返回 `(N, 512)`。
4. `get_dimension()`：从模型取维度（`get_embedding_dimension()`），不硬编码。
5. 环境事实：torch 2.14.1+cu130（uv + pyproject 单一真源，不走 pip）、驱动 581.08、RTX 3060 Laptop 6GB。
6. 验收输出：单条 `(512,)`、批量 `(2, 512)`、维度 512、逐行 norm `[1.0, 0.99999994]`。


