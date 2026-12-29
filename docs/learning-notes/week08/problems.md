# 问题、错误和解决方案

## Day 1：Embedding 原理与余弦相似度

### 1. 单条 encode 的 shape 答成 (1, 512)，实为一维 (512,)

- 现象：阅读检查 Q-R2 答 `model.encode("一句话")` 返回 `(1, 512)`，传列表返回 `(2, 512)`。
- 原因：把"二维矩阵的第一行"和"一维向量"混了；`encode` 源码末尾对单字符串输入有 `if is_singular_input: all_embeddings = all_embeddings[0]`，显式去掉了第 0 维。
- 解决：修正为"单条 `(dim,)`、列表 `(N, dim)`"；Day 2 在 `test_encoder.py` 用 `assert embedding.shape == (512,)` 落地验证。
- 教训：向量形状别凭空间想象，看源码怎么对返回值做切片/降维；进 Qdrant 前 `(512,)` 直接 `.tolist()` 才是一维 `list[float]`。

### 2. 把 `encode` 和 `cos_sim` 的返回值归属混在一起

- 现象：Q-R3 答"`cos_sim` 接收 numpy，`convert_to_tensor=True` 保证返回 tensor 类型"。
- 原因：把 `encode()` 的输出类型参数当成了 `cos_sim()` 的返回保证；没看官方函数签名的输入类型标注。
- 解决：核对官方签名 `cos_sim(a: list | ndarray | Tensor, b: list | ndarray | Tensor) -> Tensor`——list/numpy/Tensor 三种都能传，恒返回二维相似度矩阵；`convert_to_tensor=True` 只管 `encode()` 返回 torch.Tensor（默认返回 numpy）。
- 教训：区分"谁的参数、控制谁的输出"；查函数先看签名 `(...) -> ReturnType` 这一行。

### 3. 由"余弦不受模长影响"推出"句长和词频对检索没影响"（推过头）

- 现象：Q4 答余弦对缩放免疫是对的，但接着推出"出现频率高、语句长短对检索就不会有影响"。
- 原因：混淆了"向量整体乘常数"（纯模长变化）与"文本词频/长度变化"（向量内容组成变化→方向也变）。
- 解决：口诀修正为"**余弦消的是模长，消不掉内容偏移**"。
- 教训：数学性质成立的前提范围不能外推；判断时先问"是只缩放了，还是内容本身变了"。

### 4. 把 Qdrant 的 `size` 和 `distance` 混为一谈

- 现象：Q5 答 `distance` 参数"决定了 Embedding 的编码向量长度"。
- 原因：把两个 collection 级参数的作用域混在一起。
- 解决：`size` 管向量维度（由模型输出决定），`distance` 管相似度算法（不改变向量长度）；二者创建后不可改。
- 教训：建表参数逐个对照"它约束谁（向量长度还是检索公式）"。

## Day 2：Sentence Transformers 与 EmbeddingEncoder

### 1. 封装了"统一配置"，却在 `encode_batch` 里忘了归一化

- 现象：`encode_text` 传了 `normalize_embeddings=True`，`encode_batch`（第 17 行）漏传，同一类两种口径。
- 原因：刚在理解检查 Q3 里说封装是为了"统一配置避免某次遗忘"，实现时两条独立路径各自调用 `self.model.encode`，结构上仍会漏。
- 解决：两处都显式补 `normalize_embeddings=True`，并用逐行范数断言验证。
- 教训：COSINE 下混用不报错（余弦各自缩放不变），DOT 下才炸且分数悄悄变差——**归一化统一为未来度量，不是现在的**；理想做法是两条路径共用一个私有编码出口。

### 2. 留了空的 `if __name__ == '__main__':` 块导致 IndentationError

- 现象：文件 `if __name__ == '__main__':` 下没有语句，解释器一跑就报 IndentationError。
- 原因：先搭骨架留空壳，测试留到"以后写"，交付前没跑过一次真实执行。
- 解决：填进验收 2–5 的打印与断言，跑通模块入口。
- 教训：改完代码**真的跑一次**——最低成本的 `python -m 模块` 就能拦下所有语法/空块错误。

### 3. `__init__` 收了参数却在内部硬编码

- 现象：`__init__(self, model_name, device="cuda")` 内部两处 `SentenceTransformer(...)` 写死 `"BAAI/bge-small-zh-v1.5"` 和 `"cuda"`，调用方传参完全无效（我 review 重读才发现）。
- 原因：把示例代码直接抄进类体，忘了把形参接线进去。
- 解决：两处构造都改用 `model_name` 和 `device` 参数。
- 教训：封装类写完第一眼检查"形参有没有真的传进底层调用"——签名里声明了不代表内部用了。

### 4. 验收假阳性：用单条方法跑批量 + 算错范数

- 现象：①批量验收写的是 `encode_text(text)`（`text` 实为列表），靠 SBERT 多态静默返回 `(2, 512)` 冒充 `encode_batch` 的验收，新修的 `encode_batch` 零覆盖；②打印范数得 `1.4142135`（≈√2）以为能证明归一化。
- 原因：①变量名 `text` 装列表把自己误导了；②对二维矩阵直接 `np.linalg.norm` 算的是 Frobenius 范数（全部元素平方和开根 = √(1²+1²)），不是逐行范数。
- 解决：批量行改调 `encode_batch(text)`（变量改名 `text_list`）；范数改 `np.linalg.norm(embedding, axis=1)` 得 `[1.0, 0.99999994]`。
- 教训：验收指标要对应被测函数本身（`encode_batch` 必须真的被调到）；拿到"怪数字"先反推它的数学含义，1.414 恰好是 √2 反而证实了归一化成功。

## Day 3：PDF 解析、清洗与 Chunking

### 1. overlap 步长算成 size - overlap - 1（差一错误）

- 现象：理解检查答 chunk i+1 起点为 `size - overlap - 1`（399）。
- 原因：以为“保证重叠”要再减 1；区间从 0 数、左闭右开时，重叠长度恰好就是步长差的补数。
- 解决：写死 `step = chunk_size - chunk_overlap = 400`，起点 0/400/800；实测相邻块末尾 100 字 == 下一块开头 100 字。
- 教训：差一错误不报错，只静默改变重叠长度；先用切片伪代码把边界写死再写循环。

### 2. 用 `file_path.strip('/')[-1]` 取文件名

- 现象：metadata 里的 `source` 变成文件名最后一个字符（如 `'f'`），不报错。
- 原因：`strip` 参数是字符集合不是子串，且 Windows 路径分隔符是 `\`；`[-1]` 取的是字符串最后一个字符。
- 解决：改 `pathlib.Path(file_path).name`。
- 教训：路径处理一律用 `pathlib`，不要手写字符串切割；这类 bug 只有打印中间结果或断言字段值才能发现。

### 3. chunker 短文本 IndexError 与字段契约错位

- 现象：`split_text('短'*20)` 抛 `IndexError`（实测复现）；`chunk_index` 被写成字符串 ID，`chunk_id` 字段缺失。
- 原因：合并尾部直接 `res[-1]`，默认 `res` 非空；把骨架里 `chunk_id` 和 `chunk_index` 两个 TODO 合并成了一个键。
- 解决：`if len(chunk) < min_chunk and res:` 加非空判断，首块短文本独立保留；拆开 `chunk_id`（字符串）与 `chunk_index`（`len(res)` 整数）。
- 教训：只写 happy path 测试（1200 字）漏掉边界——单测必须包含空输入、小于阈值的输入和字段类型断言。

### 4. 尾部小块拼回上一块导致文本重复（420 字变 440 字）

- 现象：420 字不同汉字原文产出 1 块长度 440 的 chunk，末尾 20 字在同一块里出现两遍。
- 原因：上块覆盖区间 `start-400` 到 `start+100`；尾块 `< min_chunk(50) < overlap(100)` 时它已完整落在上块内，直接 `+=` 造成重复拼接。
- 解决：仅当尾块长度 `> overlap`（确实有超出上块末尾的新字符）时才 `+=`，否则直接 `break`；补 `test_last_chunk` 并跑 1..1999 长度全扫描 0 异常。
- 教训：“合并小块”听起来天经地义，但滑窗有重叠时尾块可能已经在上一块里——改数据前先想清楚覆盖区间。

## Day 4：Qdrant 基础与 QdrantStore

### 1. 测试名为 `no_duplicate` 却只做了一次插入

- 现象：`test_upsert_no_duplicate` 首次 `add_points` 后断言 `count == 3`，第二次重复 upsert 没写，payload 也没读回验证。
- 原因：测试名与函数体脱节；第一次插入当然等于 3，即使 `add_points` 每次换随机 id 插入的错误实现也能 PASS。
- 解决：同一批 `point` 调两次 `add_points`，中间改一条的 payload；断言 `count == 3` 且 `retrieve` 取回新 payload（证明覆盖而非跳过）。
- 教训：测试名写的性质必须真被断言到；测幂等要验证“多调用一次后状态不变”，不是“调用一次状态对”。

### 2. 向量写成 `[np.random.random()] * 512` + 随机种子丢弃

- 现象：列表乘整数导致 512 维全是同一个随机数（方向完全相同）；`np.random.default_rng(42)` 创建后未赋值，实际用的是未播种的全局随机。
- 原因：把列表重复 `*` 当成逐元素数值生成；生成器实例未保存。
- 解决：`rng = np.random.default_rng(42)`，向量写 `rng.random(512).tolist()`，payload `text` 放真实字符串。
- 教训：列表 `* N` 是复制不是运算；测试向量要有方向区分度，否则以后检索测试全是 1.0 相似度、掩盖检索逻辑错误。

### 3. 误以为改 `distance` 代码重跑即生效、参数存 txt

- 现象：延伸题答“参数存专用 txt 文件，改 distance 重跑 create_collection 新参数生效”。
- 原因：忽略了 `create_collection` 开头幂等检查的 `return` 拦截，且不知配置存储位置。
- 解决：实测 `get_collection_info().config.params.vectors` 可读回元数据；理解已存在时函数提前 return，改 size/distance 必须删 collection 重建或换名。
- 教训：配置改了没生效先查“代码走到执行那一步了吗”——幂等 return / 缓存 / 存在性判断是最常见的拦截点。

## Day 5：端到端串联与排错

### 1. 三处小错叠加成“静默全失败”（math= 拼错 + except 吞异常 + logger.info 不输出）

- 现象：未实测前代码若直接跑 ingest，`FieldCondition(math=...)` 必抛 ValidationError（实测验证），被单文件 `except Exception` 全收进 `fail_files`，而 logger 默认级别 WARNING 导致结果一行不打印——表现是“跑完了、没报错、库里空的”。
- 原因：三个局部看似无害的问题在同一链路上叠加；异常隔离机制掩盖了全量失败。
- 解决：`math` 改 `match`；用 `app/logging.py` 配好 StreamHandler 与 INFO 级别；失败列表打印具体 `error` 信息。
- 教训：排错口诀实战——不要凭感觉改，先让失败“可见”（打印 fail_files 原始原因）；批处理吞异常时必须配套失败原因日志或失败率告警。

### 2. 批次列表在循环里用 `=` 重新赋值，只入库最后一批

- 现象：`for start in range(...)` 内写 `points = [PointStruct(...)]`，循环外一次 `add_points(points)`——100 块只进最后一批。
- 原因：覆盖了累积变量，而日志统计的 `chunk_count` 却是全量，数据残缺不易察觉。
- 解决：循环外 `points = []`，循环内 `points.extend([...])`，非空检查后统一 delete + add。
- 教训：分清“单文件累积列表”与“单批次切片列表”的作用域；入库后核对 `库里 count 增量 == chunk 总数` 是最直接的护栏。

### 3. mock 断言外层套 assert 与空壳测试函数

- 现象：`assert encoder.encode_query.assert_not_called()` 恒失败；`def test_retrieve_formats_hits():` 空壳导致 IndentationError（空 `__main__` 块后第二次犯）。
- 原因：`assert_not_called()` 成功返回 None，外层 `assert None` 为假；测试没写完先交差。
- 解决：去掉外层 assert 直接裸调断言方法；补齐 `MagicMock` 返回值配置与字段字典相等断言（实测 10 passed in 1.33s）。
- 教训：mock 的 `assert_*` 方法是“执行断言”不是“返回布尔值”；写完函数先写 `pass` 或最小断言保证文件随时可编译可跑。

## Day 6：评测脚本与语料清洗排错

### 1. 评测脚本漏收 source + 勾选框写在内层循环

- 现象：第一版 `evaluate.py` 生成的 `eval_review.md` 每行 `source=None`，且每道题下面重复印了 5 组 Top-1/3/5 勾选框（文件膨胀到 982 行），无法判卷；标题写成 `##Q01`（`##` 后没空格不渲染为标题）。
- 原因：收集结果字典时漏了 `'source': result['source']`，后面 `.get('source', None)` 全取默认值；勾选框四行缩进在了 `for item in res[i-1]:` 内层循环里；text 未把 `\n` 换成空格导致单行条目散成十几行。
- 解决：字典补 `source`；勾选框挪到内层循环外（每题一组）；预览文本 `.replace('\n', ' ')[:160]`；标题改 `## Q01` 并补一行目标来源。
- 教训：批量脚本先生成小样（跑 2 题）检查排版和字段非空，再跑全量人工判卷；英文预览换行应替换为空格而非空串（`replace('\n','')` 会把英文换行两侧单词焊死）。

### 2. FastAPI 拷来的 .md 全是 {* ... *} 路径占位符、没有代码

- 现象：Q01 问怎么声明请求体模型，Top-5 全是概念段和 `body/tutorial003.py hl[15:16] *}` 路径碎片，Top-3 开头切剩 `ydantic`；Q05 问禁止额外 Cookie，命中段只有“你可以使用 Pydantic 模型配置来禁止…”而冒号后代码空白。
- 原因：FastAPI 官方 .md 的示例代码写在外部 `docs_src/` 目录里用 `{* path *}` 指令引用，构建时才嵌入；只克隆/拷了教程 `.md` 没带 `docs_src`；500 字固定滑窗又把外围讲解和路径碎片切进向量。
- 解决：本轮清洗层用 `re.sub(r'\{\*.*?\*\}', '', text, flags=re.DOTALL)` 删除占位符并压多余空行（Top-1 内容相关性从 60% 升到 73.3%）；代码本体缺失记为已知局限，留待后续解析内嵌代码或换渲染后文档。
- 教训：解析上游语料格式时先看几页原始 `.md` 源码怎么嵌代码/图片——源码格式（source Markdown）不等于最终读者看到的渲染文档。

### 3. MDX 清洗只删了标签壳，安装代码块照样抢占 Top-K + 跨语言回退

- 现象：clean_markup 后 Q08（英文问）Top-1 成功命中 `tools.mdx`（0.691），但 Q14 的 Top-1 变成了 `uv add langgraph / npm install` 代码块（0.558），中文跨语言题 Q13 的 Top-5 来源命中反而丢了。
- 原因：正则只删了 `<CodeGroup>`、`</CodeGroup>` 标签字符串，标签里的 `pip/npm` 安装文本原样保留（还残留 `:::python`、`::::::js` 指令）；清洗改变了 chunk 切分位置，引起排名重排；跨语言查询本身在中文模型下区分度弱。
- 解决：本轮如实记录“总分持平、局部一升一降”的实验结果不过度调参刷题；后续候选改进为清理 `:::` 指令、评估是否剔除纯安装命令代码块，并用多语言模型对比跨语言。
- 教训：清洗规则要针对“噪音内容”而不只是“标签符号”；改动清洗等于改变所有 chunk 边界，必须固定考题重跑全量对照，不能只看一两道变好的题就收工。




