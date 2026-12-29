# 自己实现的功能和代码

## Day 1：余弦相似度手写实验

- [embedding_similarity.py](../../../projects/knowledge-base/examples/embedding_similarity.py)：手写 cosine_similarity（只准 np.dot / np.linalg.norm）+ 三组测试向量
- [concepts.md](concepts.md)：Embedding 原理、三种距离度量、Qdrant size/distance、encode 返回 shape

实现清单：

1. `cosine_similarity(a, b)`：点积 / (模长乘积)，零模长返回 0.0，返回 Python float。。
3. 实验结论：缩放后点积变（14→28）余弦不变——"点积受模长影响、余弦只看方向"的实证。

## Day 2：EmbeddingEncoder（BGE 本地 GPU 封装）

- [encoder.py](../../../projects/knowledge-base/app/embedding/encoder.py)：`EmbeddingEncoder` 类 + `__main__` 验收脚本
- [pyproject.toml](../../../projects/knowledge-base/pyproject.toml)：torch/torchvision 绑定 pytorch-cu130 索引（uv 源配置）

实现清单：

1. `EmbeddingEncoder.__init__(model_name, device="cuda")`：本地缓存优先（`local_files_only=True`），失败回退联网下载。
2. `encode_text(text)`：单条编码，显式 `normalize_embeddings=True`，返回 `(512,)`。
3. `encode_batch(texts, batch_size=16)`：批量编码，同样归一化，返回 `(N, 512)`。
4. `get_dimension()`：从模型取维度（`get_embedding_dimension()`），不硬编码。

## Day 3：PDF 解析、文本清洗与 Chunking

- [parser.py](../../../projects/knowledge-base/app/ingestion/parser.py)：`parse_pdf` 按页解析（pymupdf + 上下文管理器）
- [cleaner.py](../../../projects/knowledge-base/app/ingestion/cleaner.py)：`clean_text` 五步清洗（哨兵保护段落）
- [chunker.py](../../../projects/knowledge-base/app/ingestion/chunker.py)：`TextChunker` 滑窗分块 + 尾部合并策略
- [test_chunk.py](../../../projects/knowledge-base/tests/test_chunk.py)、[test_cleaner.py](../../../projects/knowledge-base/tests/test_cleaner.py)：单测
- [test_encoder.py](../../../projects/knowledge-base/tests/test_encoder.py)：Encoder GPU 集成测试（integration 标记）

实现清单：

1. `parse_pdf`：返回 `page / text / source(Path.name)`；`with pymupdf.open` 管理句柄；异常包装为 `ValueError(...) from e` 保留异常链与路径；空白页保留。
2. `clean_text`：统一 `\r\n`/\r → 正则去控制字符 → `\n{2,}` 替换哨兵 `\x01` → 中英文分支处理单换行 → 还原哨兵 → `\t` 转空格并压缩 → strip。
3. `TextChunker`：步长 `size - overlap` 滑窗，`0 <= overlap < size` 校验；尾部 `< min_chunk` 且 `<= overlap` 直接 `break`（已在上块内），超出重叠部分才拼回；`chunk_index` 用 `len(res)` 保证连续。

## Day 4：QdrantStore（向量库封装）

- [qdrant_store.py](../../../projects/knowledge-base/app/vectorstore/qdrant_store.py)：`QdrantStore` 类（默认 collection `knowledge_base`、dim 512、COSINE）
- [test_qdrant_store.py](../../../projects/knowledge-base/tests/test_qdrant_store.py)：3 条 `:memory:` 本地单测

实现清单：

1. `__init__(collection_name, dimension=512, path="./qdrant_data")`：封装 `QdrantClient(path=path)`，测试传 `":memory:"`。
2. `create_collection()` / `delete_collection()`：均先 `collection_exists` 判断，实现创建与删除双幂等。
3. `add_points(points)`：批量 `upsert`；`get_collection_info()`：返回 `client.get_collection(...)`。

## Day 5：入库与 Top-K 检索端到端串联

- [config.py](../../../projects/knowledge-base/app/config.py)：`Setting`（pydantic-settings 从 `.env` 加载 7 个配置项）
- [encoder.py](../../../projects/knowledge-base/app/embedding/encoder.py)：新增类常量 `QUERY_INSTRUCTION` 与 `encode_query`
- [qdrant_store.py](../../../projects/knowledge-base/app/vectorstore/qdrant_store.py)：新增 `search` / `delete_by_doc_path` / `close`
- [retriever.py](../../../projects/knowledge-base/app/retrieval/retriever.py)：`Retriever.retrieve`（依赖注入）
- [logging.py](../../../projects/knowledge-base/app/logging.py)：`setup_logging` / `get_logger`
- [ingest.py](../../../projects/knowledge-base/scripts/ingest.py)、[search.py](../../../projects/knowledge-base/scripts/search.py)：入库与检索 CLI 入口
- [test_retrieval.py](../../../projects/knowledge-base/tests/test_retrieval.py)：MagicMock 纯单测 2 条

实现清单与实测指标：

1. 静态检查
2. 纯单测（我独立复跑）
3. 真实入库 + 幂等验证
4. 真实检索输出带 Source / Page / Score(4位小数) / Text；交互模式循环输入与 `store.close()` 正常。

## Day 6：多格式解析入库与检索效果评测

- [parser.py](../../../projects/knowledge-base/app/ingestion/parser.py)：新增 `parse_text_file`（utf-8-sig 读 md/markdown/txt/mdx，page=1 占位）与 `parse_file` 按后缀分发
- [cleaner.py](../../../projects/knowledge-base/app/ingestion/cleaner.py)：`clean_text` 新增 `merge_line` 分支（非 PDF 保留换行、压 `\n{3,}`）及 `clean_markup`（去 `{* *}`、frontmatter、常见 JSX 标签壳与 MDX 注释）
- [ingest.py](../../../projects/knowledge-base/scripts/ingest.py)：支持 5 种后缀白名单、`rebuild` 清库重建开关、按 `file_type` 与相对 `doc_path` 入库（实测 29 份文档 2610 chunk 连跑两次总数恒为 2610）
- [evaluate.py](../../../projects/knowledge-base/scripts/evaluate.py)：15 题批量检索并导出原始 JSON 与人工判卷 Markdown（一次加载模型循环 15 题）
- 考题与报告：`data/eval_questions.json`（本地评测数据不入 git）、[comparison_report.md](../../../projects/knowledge-base/outputs/comparison_report.md)

实测指标（29 份：8 md + 19 mdx + 2 pdf，BGE-small-zh-v1.5）：

1. 客观来源命中率（改进前 → 改进后）：Top-1 80.0% → 80.0%，Top-3 86.7% → 86.7%，Top-5 93.3% → 93.3%。
2. 人工内容相关性（改进前 → 改进后）：Top-1 60.0%（9/15）→ 73.3%（11/15），Top-3 73.3%（11/15）→ 80.0%（12/15），Top-5 80.0%（12/15）→ 86.7%（13/15）。
3. 已知遗留问题：FastAPI `docs_src` 外部代码未入库（Q01 仍全 ×）、HTML `<dfn>` / `{ #锚点 }` / `///` 与 MDX `:::` 指令残留、纯安装代码块干扰、中文跨语言分数低 0.1~0.17、固定 500 字切分与相邻块扎堆。



