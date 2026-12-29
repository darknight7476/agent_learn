# 理论知识

## Day 1：Embedding 与向量相似度

### Embedding 是什么、为什么需要

1. **定义**：把一段文本映射成一个固定长度的稠密浮点向量。BGE-small-zh-v1.5 把任意一句话映射成 512 维向量。
2. **维度与分布式表示**：512 个分量不是 512 个可读特征；语义编码在所有维度的组合方向里，单独某一维（如第 37 维）没有可解释含义，只有**整体方向**有意义。
3. **为什么需要 Embedding**：关键词检索对不上同义改述（问"如何用 Python 做后端"，文档写"Web 服务开发"就漏检）。Embedding 把"意思"变成可计算的数学对象，检索从"字符串有没有相同词"变成"向量方向近不近"。
4. **方向接近是训练出来的**：BGE 用对比学习训练——语义相近的文本对向量拉近、无关的推远。不是模型天然"应该保证"，是训练目标决定的。
5. **Embedding 模型 vs LLM**：

| | Embedding 模型 | LLM（如 DeepSeek） |
| --- | --- | --- |
| 结构 | Encoder（双向注意力） | Decoder（自回归生成） |
| 输出 | 固定维度向量（BGE 512 维） | 逐 token 生成文本 |
| 用途 | 检索 / 相似度 / 聚类 / 分类 | 生成回答 / 推理 / 规划 |
| 成本 | 小模型、本地 GPU 毫秒级 | 大模型、API 调用 |

Embedding 是检索侧的编码器，LLM 是生成侧的"说话的人"；本周 BGE 负责向量，DeepSeek 后续只负责生成。

### 余弦相似度与归一化

公式：`cos(A,B) = A·B / (||A||·||B||)`。点积 = 逐元素相乘再求和；模长 = 各分量平方和开根号。

实验数据（`experiments/embedding_similarity.py`，手写实现，未用现成相似度库）：

| 组 | a | b | 余弦 | 点积 | 欧氏距离 | 模拟的语义关系 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | [1,2,3] | [2,4,6] | 1.0 | 28 | 3.7417 | 缩放向量：模长变、夹角不变 |
| 2 | [1,2,3] | [1,2,2.5] | 0.9960 | 12.5 | 0.5 | 方向接近 ≈ 语义相近 |
| 3 | [1,0,0] | [0,1,0] | 0.0 | 0 | 1.4142 | 正交 ≈ 语义无关 |

- 第 1 组解读：缩放后**点积从 14 变 28**（跟模长走），**余弦两次都是 1.0**（只看方向）——这就是"点积受模长影响、余弦只看方向"的实验证据。
- 归一化（`normalize_embeddings=True`）把模长缩成 1，此时**点积 = 余弦**；官方 `encode()` 默认 `normalize_embeddings=False`，项目里必须显式传 True。
- 口诀：**余弦消的是模长，消不掉内容偏移**。语句长短、词频比例变化会改变向量方向本身，余弦照样变；它只对"整体乘常数"免疫。
- 工程权衡：想让"关键词多出现几次"权重更高 → 不归一化用点积（代价：长文档天然占便宜）；要长度公平 → 归一化 + 余弦。归一化后两者等价，所以这个选择只在**不归一化**时才有意义。

### 三种距离度量（Qdrant）

| 度量 | Qdrant 枚举 | 关注点 | 特点 |
| --- | --- | --- | --- |
| Cosine | `Distance.COSINE` | 向量方向 | 对模长鲁棒，文本检索默认 |
| Dot Product | `Distance.DOT` | 点积大小 | 受方向和模长共同影响；归一化后 = cosine |
| Euclidean | `Distance.EUCLID` | 空间距离 | 受模长影响 |

口诀：**余弦看方向，点积看大小，欧氏看距离**。选哪种由 Embedding 模型的训练方式决定：BGE 按余弦相似度训练 → 本项目 collection 用 `Distance.COSINE`，入库和查询都归一化。

### Qdrant Collection 的两个关键参数

- `size=512`：**向量维度**，由 Embedding 模型输出维度决定（BGE-small-zh-v1.5 输出 512）。
- `distance=COSINE`：**相似度算法**，由模型训练方式决定，不改变向量长度。
- 二者在 collection 创建后**都不能直接改**；换模型 = 删了重建。
- 静默失效陷阱：换成另一个恰好也是 512 维的模型，程序不报错、Qdrant 不拒绝，但分数全是噪音。工程对策：配置里把"模型名 + collection 名 + 维度 + 度量"绑死。

### Sentence Transformers `encode()` 的返回值与类型

1. **shape**：`encode("一句话")` 返回一维 `(512,)`；`encode(["s1","s2"])` 返回二维 `(N, 512)`。源码证据（`sentence_transformers/sentence_transformer/model.py` `encode()` 末尾）：`if is_singular_input: all_embeddings = all_embeddings[0]`。
2. **默认返回 numpy 数组**（`convert_to_numpy=True`）；传 `convert_to_tensor=True` 才返回 torch.Tensor。
3. **官方相似度函数签名**：`cos_sim(a: list | ndarray | Tensor, b: list | ndarray | Tensor) -> Tensor`——list / numpy / Tensor 三种输入都能收，返回**二维相似度矩阵** `res[i][j] = cos_sim(a[i], b[j])`，不是单个标量。
4. **与 Qdrant 的衔接**：`PointStruct.vector` 接收 `list[float]`。单条 `(512,)` 直接 `.tolist()` 得到一维浮点列表，正好合规；若误把单条当 `(1, 512)` 再处理，会得到嵌套列表 `[[...]]`，upsert 报向量格式错误。
5. **铁律**：入库的文档向量和查询向量必须来自**同一个模型 + 同一套预处理**，否则不在同一向量空间，检索结果失去意义（换模型不报错的那条静默失效陷阱就是这个问题的实例）。

### 理解检查记录

- Q-R1：归一化后点积和余弦结果一致，不管开不开归一化，余弦相似度都不受到模长影响 —— ✅ 对。
- Q-R2：一个传递回来的时(1, 512)后一个传递的是(2, 512)，需要numpy类型，传过去的是列表 —— ❌ 批改：单条返回是一维 `(512,)` 不是 `(1, 512)`（见上文 shape 与源码证据）。
- Q-R3：接收numpy类型，保证返回的是tensor类型 —— ⚠️ 半对：`cos_sim` 三种输入都能收；`convert_to_tensor=True` 管的是 `encode()` 的返回值类型，`cos_sim()` 恒返回 Tensor 矩阵。
- 填空：限制向量长度 512 的是 size，决定相似度算法的是distance —— ✅ 对。

### Day 1 

1. 余弦消模长，消不掉内容偏移。
2. `size` 管维度，`distance` 管算法；随模型定，创建后不可改。
3. `encode` 单条 `(dim,)`、批量 `(N, dim)`；进 Qdrant 前 `.tolist()`。
4. 同一模型、同一预处理，向量空间才可比。
5. 余弦看方向，点积看大小，欧氏看距离。

## Day 2：Sentence Transformers 与 BGE 本地模型

### device 与单一事实源

1. `__init__` 的 `device` 决定**模型加载在哪**（权重放哪块卡）；`encode` 的 `device` 默认 `None` = 跟随模型当前位置。
2. 显式传 `encode(..., device=...)` 会先把模型搬到该设备再算——两处传不同值，模型在 CPU/GPU 之间来回搬，每次都是开销。
3. 正确做法不是"别两处都传"，而是**只在一处定死**：加载时定 device，encode 保持默认。单一事实源。

### batch_size 权衡（小模型瓶颈不在显存）

1. batch 调大：换来吞吐（前向调度次数变少），付出显存。
2. BGE-small 只有 ~24M 参数，8/16/32 在 6GB 的 3060 上**显存差异几乎测不出**，速度差异也小（模型太小，GPU 吃不饱）。
3. 真正需要关心 batch_size 的时刻是换大模型时（那时才是显存 vs OOM 权衡）。本周结论：默认 16，不纠结，Day 6 量耗时再对比。

### 归一化为什么要统一

1. COSINE 度量下，归一化和没归一化的向量**混用不炸**：余弦逐对独立计算，对每条向量各自缩放不变。
2. DOT 度量下**会炸**：没归一化的长文本/重复关键词 chunk 模长天然大，分数被模长抬高，短而准的段落被挤下去——排序悄悄变差，无任何报错。
3. 炸不炸取决于 collection 创建时定的度量；今天 COSINE 挡住了 bug，将来换 DOT（归一化后 DOT=cosine，很多人会换）才浮出来。
4. 结论口诀：**归一化统一不是因为现在的度量需要，而是因为未来的度量可能需要。**

### 静默变形：单条方法吃列表

1. SBERT 的 `encode` 对字符串和列表都照收（多态设计）：`encode_text(列表)` 静默返回 `(2, 512)`，不报错——验收时差点被假阳性骗过。
2. 封装类的职责是**收窄契约**：`encode_text` 是否加 `isinstance(text, str)` 断言是个权衡——防御挡住误用 vs 保留多态。当前决定：不加，靠调用纪律。

### BGE 查询指令与非对称检索

1. BGE 官方建议查询端加前缀指令、文档端不加。**不与"同一模型同一预处理"矛盾**：指令只是文本内容变了，tokenizer/模型/归一化/维度全没变，两向量仍在同一空间。
2. 为什么查询端要加：BGE 训练时查询侧就带这条指令做检索（非对称检索：短查询 vs 长文档），加了它查询向量才落在"为检索训练"的区域。
3. 新版 SBERT 已机制化：`__init__` 有 `prompts` 参数（官方示例 `{'query': 'query: ', 'passage': 'passage: '}`），还有 `encode_query()` / `encode_document()`。本周先手动拼前缀，Day 5 收口。

### 理解检查记录

- Q1：encode 优先、两处都传不好管理 —— ⚠️ 结论对，机制补：encode 传 device 会搬模型；正确做法是只在加载处定死（单一事实源）。
- Q2：换吞吐、付显存，实际差在 encode 次数 —— ⚠️ 对一半：小模型下三档几乎无差异，瓶颈不在显存；batch_size 的权衡在大模型才显现。
- Q3：减少重复、统一配置避免遗忘、方便处理异常 —— ✅ 核心对；最值钱的是"换模型/维度时调用方零改动"；"方便异常"不算核心理由。
- Q4：不矛盾，只是输入内容区别、输入格式统一 —— ✅ 对；补充：非对称检索是训练行为，prompts/encode_query 是工程落地。
- 预习（Chunk overlap）：防一句话被切两块；没 overlap 这句话"碎了"（两半各自嵌入，能检索到但效果差），"丢了"是检索不到，两种后果不一样 —— ✅ 对，碎/丢区分准确。补：overlap 让跨界句子在至少一个 chunk 里保持完整上下文，代价是存储冗余。

### Day 2 沉淀

1. device 只在加载处定死，encode 跟随不重传。
2. 小模型别纠结 batch_size，大模型才谈显存。
3. 归一化统一为未来的度量，不是现在的。
4. 封装收窄契约：多态是库的自由，不是我的。

## Day 3：PDF 解析、文本清洗与 Chunking

### 三层流水线职责边界

| 模块 | 输入 → 输出 | 职责 |
| --- | --- | --- |
| parser.py | PDF 路径 → `[{page, source, text}, ...]` | 只按页取原文，不清洗；`page.number + 1` 转人类页码 |
| cleaner.py | 单页字符串 → 清洗字符串 | 去噪不毁结构：统一换行 → 控制字符 → 段落规整 → 折行合并 → 压空格 |
| chunker.py | 页文本 + 来源页码 → chunk 列表 | 滑窗切分 + 元数据；不管清洗 |

- 按页解析而非整本拼字符串：页码成为数据结构的一部分，页边界也是清洗的结构信号。
- 空白页策略：**保留**页结构（page 字段按真实页码），清洗后空文本在 chunker 自然产 0 块，不会入库垃圾。

### 清洗规则与哨兵技巧

1. 换行不对称：**单个换行≈排版折行**（中文拼接、英文换空格）；**连续 2+ 换行≈段落边界**（保留 `\n\n`）。
2. 顺序冲突：先规整段落再合并单换行会误伤段落符——用**哨兵**（`\x01` 不可见控制字符）先占位、折行处理完再还原。
3. 控制字符区间 `[\x00-\x08\x0b\x0c\x0e-\x1f]` 故意排除了 `\t(09)`、`\n(0a)`、`\r(0d)`；`\t` 属于空白要单独替换为空格。
4. 正则坑：方括号字符类里 `+` 是**字面加号**不是量词（`[\s+\x01]` 会把文本里的 `+` 也删掉，正确写法 `[\s\x01]`）。
5. 中英文判定（经验启发式，非完美）：分子=汉字 + 中文/全角标点，分母剔除空白与哨兵字符，阈值 0.8。已知局限：中英混排单换行无空格拼接可能粘连英文单词（如 `machine\nlearning`）。

### Chunking 参数与滑动窗口

- 参数：chunk_size=500 字符、overlap=100、min_chunk=50。
- 步长公式：`step = chunk_size - chunk_overlap = 400`，起点 `0, 400, 800...`（左闭右开区间，无差一）。
- overlap 作用：防跨界句子“碎了”（两半各自嵌入，能检索到但效果差；区别“丢了=检索不到”），代价是存储冗余。
- 尾部块规则：长度 `< min_chunk` 时——若它**超出上一块末尾的部分（> overlap）**才拼回上一块，否则直接 `break`（上一块已覆盖到全文末尾）。
- 元数据四+一字段：`chunk_id`（字符串 ID）、`chunk_index`（整数序号，页内从 0 起）、`text`、`source`（`Path(p).name` 文件名）、`page`（整数页码）。

### Token 账与字符账

- BGE 输入上限 **512 token**：中文 500 字符 ≈ 500 token（加 [CLS]/[SEP] 贴上限，查询端加指令前缀会超），英文 500 字符 ≈ 100~130 token（偏碎）。
- 结论：第一版按字符切是工程简化；中文 chunk_size 宜保守，后续可用 token-based chunking 或留出前缀余量。

### Day 3 沉淀

1. parser 记页码，cleaner 留段落，chunker 带元数据。
2. 单换行是折行，双换行是段落；冲突用哨兵。
3. 步长 = size − overlap，起点 0 开始不用减 1。
4. 尾块拼回前先问：重叠区是不是已经把它包住了？
5. 字符串边界用切片起点区间，字符串路径用 `Path.name`，不用 `strip`/`[-1]`。

## Day 4：Qdrant 基础与 Collection 管理

### 数据模型与 Local / Server 模式

- 模型三件套：Collection（向量集合，建时定 `size` 与 `distance`，无列 schema）、Point（`id` + `vector` + `payload`）、Payload（任意 JSON，原文与元数据随向量一起存，检索命中直接返回，免回查）。
- Point `id` 只收**无符号整数或 UUID**（UUID 字符串可直接传，如 `uuid.uuid5` 生成的）。
- Local 模式三种初始化：`QdrantClient(":memory:")`（内存，进程退出即失，单测首选）、`QdrantClient(path="./qdrant_data")`（本地磁盘持久化，开发用）、`QdrantClient(url="http://localhost:6333")`（Server）。
- Local vs Server：Local 是**进程内嵌库**（独占文件锁、随进程生死、单客户端），适合开发原型与测试；Server 是**常驻数据库服务**（REST/gRPC 多客户端并发、独立生命周期），适合规模化。瓶颈在并发服务模型与生命周期，不在硬盘容量。

### 幂等与覆盖语义

- `upsert` = update or insert：按 `id` 判断，存在则**整条覆盖**（含 payload），不存在则插入。
- `uuid4` 重复 ingest：同一文档 N 块每次生成新 id → 点数量从 N 翻倍到 2N；`uuid5(命名空间, key)` 同输入恒定 UUID → 重灌总数仍 N（原地覆盖）。
- `uuid5` 防不住的残留：文档改版块数变少时，旧多余 id 不会出现在新批次里，成为孤儿脏数据——更新文档的标准动作是**先按文档删旧点再写新点**。
- 删除 collection：加 `collection_exists` 保护使 `delete` 也幂等。

### 归一化、COSINE 与距离度量（官方实锤）

- Qdrant 官方 Collections 文档：`Distance.COSINE` 内部实现为点积，向量在 **upload 时由 Qdrant 自动归一化**；`Distance.DOT` **不做**归一化（保留模长影响）。
- Encoder 统一归一化的护城河：向量在应用层已归一化 → 无论 collection 选 COSINE 还是 DOT，点积都等于余弦，换度量不炸。

### 参数配置与读取 API

- `size` / `distance` 存在 Qdrant collection 元数据里（`get_collection(...).config.params.vectors` 可读回 `.size`、`.distance`），不是外部 txt；原地不可改。
- 改配置陷阱：`create_collection` 幂等检查一旦 `collection_exists` 直接 `return`，新参数**根本没机会发给 Qdrant**——改维度/度量必须删 collection 重建或换 collection 名。
- 读点 API：`retrieve(ids=[...], with_payload=True, with_vectors=False)` 按 ID 精确取；`scroll(limit=..., with_vectors=False)` 翻页遍历返回 `(records, next_offset)`。查 payload 关掉 `with_vectors` 省时省传输。
- `count(collection_name).count` 是精确点数；`get_collection().points_count` 文档标注为近似值。

### Day 4 沉淀（口诀）

1. Local 是进程内的库，Server 是常驻的服务——差在并发，不差在磁盘。
2. `upsert` 按 id 覆盖：uuid5 防重复灌入，防不住改版残留——更新先删旧再写新。
3. 幂等 return 挡住重复建表，也挡住你改配置；改 size/distance 只能删了重建。
4. 查点用 retrieve（按 ID）或 scroll（翻页），只看文本记得 `with_vectors=False`。

## Day 5：文档向量化、批量入库与 Top-K 检索串联

### 分层与数据流

```text
ingest.py : data/raw PDF → parse_pdf → clean_text → chunker → 补 doc_path → Encoder.encode_batch
            → 内存构造全部 PointStruct → delete_by_doc_path → add_points(upsert)
search.py : 用户 query → Retriever.retrieve → Encoder.encode_query(拼查询指令前缀+归一化)
            → QdrantStore.search(query_points) → 格式化 {text, source, page, score}
```

- `config.py`：用 `pydantic-settings` 统一读 `.env`（COLLECTION_NAME / VECTOR_SIZE / QDRANT_PATH / BATCH_SIZE / CHUNK_SIZE / CHUNK_OVERLAP / MODEL_NAME），`BASE_DIR` 定位 `.env`，`extra='ignore'`。
- 依赖注入：`Retriever(encoder, store)` 外部传入，内部不自己 new——测试可传 MagicMock，生产传真对象，无需改 Retriever 代码。
- 职责边界：**向量库 API 只出现在 vectorstore 层**（`QdrantStore.search` / `delete_by_doc_path`），Retriever 不直接摸 `store.client`。
- 查询指令前缀归宿：`EmbeddingEncoder.QUERY_INSTRUCTION`（类常量）+ `encode_query()` 具名方法；文档侧 `encode_text` / `encode_batch` 不加前缀。
- 边界口诀：**向量长什么样归 Encoder 管；拿什么文本去查、查回来怎么排归 Retriever 管**（查询改写与 Reranker 未来放 Retriever，不进 Encoder）。

### 幂等入库与失败原子性设计

- 稳定 ID：`uuid.uuid5(uuid.NAMESPACE_URL, f'{doc_path}::{page}::{chunk_index}')`（`doc_path` 用 `relative_to(raw_dir).as_posix()`，避免同名不同目录撞 ID）。
- 先删后写防孤儿：先 `delete_by_doc_path`（`FilterSelector(Filter(must=[FieldCondition(key='doc_path', match=MatchValue(...))]))`）清旧点，再 upsert 新点。
- 失败原子性窗口最小化：先**全部批次在内存编码并构造好 PointStruct 列表**（失败则走 except 不删旧数据），再紧邻执行 delete + add。
- 分批编码、统一 upsert：批次循环内用 `points.extend(...)` 累加（不能用 `=` 覆盖，否则只剩最后一批）。
- 文件级异常隔离：单文件失败记入 `fail_files` 不中断全局；统计口径 `file_count = len(pdfs)`，保证 `总数 = 成功 + 失败`。

### 工程细节备忘

- 入口命令：模块方式运行 `uv run python -m scripts.ingest` / `-m scripts.search`（直接 `python scripts/ingest.py` 会把 `scripts/` 放进 `sys.path[0]` 导致找不到 `app`）。
- 日志：`app/logging.py` 封装 `setup_logging()`（挂 StreamHandler、防重复 handler、`setLevel`）保证 `logger.info` 可见（默认 root WARNING 会吞掉 info）。
- `QdrantClient.__del__` 退出时报 `sys.meta_path is None`：解释器关闭拆导入器早于对象析构的噪音，upsert `wait=True` 已落盘；显式加 `store.close()`（包 `client.close()`）在退出前主动关库释放文件锁。
- Mock 测试三件套：`MagicMock` 配 `.return_value`、`.assert_not_called()` / `.assert_called_once_with()`（**本身就是断言不能套 assert**）、`types.SimpleNamespace` 模拟 Qdrant `ScoredPoint` 的 `.payload` / `.score` 点属性结构。

### Day 5 沉淀（口诀）

1. Encoder 管向量口径，Retriever 管查法与排序。
2. 先编码备好全量点，再删旧写新——失败别把库清空了。
3. 批次循环用 extend 累加，用 `=` 只剩最后一批。
4. `assert_not_called()` 自己就是断言，套 assert 恒失败。
5. 显式 `close()` 关本地库，别把收尾留给解释器析构。

## Day 6：检索效果评估、跨语言特性与清洗改进对照

### 评测指标口径（分母必须固定）

- 来源命中率（客观）：期望 `source` 出现在前 K 条。衡量“找没找到对文件”。
- 内容相关性命中率（人工判）：前 K 条文本里至少 1 条真正答出该问题。衡量“答案段有没有被召回”。
- 二者差异就是诊断抓手：本次实测来源命中 Top-1/3/5 = 80.0% / 86.7% / 93.3%，人工内容相关性只有 60.0% / 73.3% / 80.0%——差出 13~20pp 的典型是“文件对了、切出来的那一段没装答案”（Q05）或“代码答案在外部文件里根本没入库”（Q01）。
- Top-K 相关口径一旦定好（前 K 至少 1 条命中）全程不改；考题文件在改进实验中一字不改，防止改题刷分。

### 清洗改进对照实验的三个结论

1. 只看来源命中率会误判改进无效：clean_markup 清洗前后来源命中 12/13/14 纹丝不动，但内容相关性提升到 11/12/13（Top-1 +13.3pp）——总量指标会掩盖结构内部的此消彼长（Q08 从全灭救到 Top-1，Q10 的原文块从第 2 跌到第 4）。
2. Garbage in, garbage out：FastAPI 源码 .md 里的代码是外部引用 `{* ../../docs_src/*.py *}`，没拷 `docs_src` 就拷不来示例代码；清洗删掉占位符去掉了噪音，但变不出库里本不存在的代码。
3. 中文 Embedding 模型的跨语言分数偏移：同一目标文档，英文问 Top-1 约 0.64~0.70，中文问降到约 0.50~0.55（低 0.10~0.17）；跨语言检索不是完全找不到，而是分数整体下移、无关代码块更易混进 Top-K——跨语言不可用单一固定阈值一刀切拒答。

### Day 6 沉淀（口诀）

1. 来源命中不等于内容答对，两套指标分开记。
2. 改清洗前后考题不动、旧结果先备份；看总分也要看逐题 delta。
3. 检索不到答案先查语料有没有原文，再怀疑向量模型和切分器。
4. 删 JSX 标签壳删不掉标签里的代码块内容；跨语言掉分是模型边界不是清洗能救的。



