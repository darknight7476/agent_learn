# Knowledge Base（本地知识库检索原型）

第 8 周项目：不依赖 LangChain 等高层 RAG 框架，用底层组件手搓一条可运行、可测试、可评估的本地知识库检索链路（文档解析 → 清洗 → 分块 → Embedding → Qdrant 向量库 → Top-K 检索）。

支持格式：`.pdf`、`.md`、`.markdown`、`.txt`、`.mdx`（MDX 按纯文本读取并做标记清洗）。

## 1. 技术栈

- **语言与包管理**：Python 3.11 + `uv`（唯一依赖真源：`pyproject.toml` + `uv.lock`，不用 pip/requirements.txt）
- **解析与清洗**：PyMuPDF（PDF 按页提取，页码 `page.number + 1`）+ 自研清洗与滑窗分块
- **Embedding**：`sentence-transformers` 加载 `BAAI/bge-small-zh-v1.5`（512 维、L2 归一化；查询侧拼 BGE 中文检索指令前缀，文档侧不加前缀）
- **向量库**：Qdrant 本地嵌入模式（`QdrantClient(path=...)`，`Distance.COSINE`，无需单独启动 Docker 服务）
- **工程配套**：`pydantic-settings` 读 `.env`、`logging` 日志、`pytest` + `ruff`
- **硬件说明**：`pyproject.toml` 中 `torch` 绑定 `pytorch-cu130` 索引，且 `EmbeddingEncoder` 默认 `device="cuda"`——默认面向 **NVIDIA GPU** 机器。纯 CPU 机器需修改 `pyproject.toml` 的 `[tool.uv.sources]` 为 PyTorch CPU 索引，并在初始化 `EmbeddingEncoder` 时传 `device="cpu"`。

## 2. 目录结构与模块边界

```text
knowledge-base/
├── app/
│   ├── config.py                  # pydantic-settings 读取 .env 中的 7 个必填配置项
│   ├── logging.py                 # 统一 setup_logging / get_logger
│   ├── embedding/encoder.py       # EmbeddingEncoder：唯一管向量口径（模型、device、归一化、查询前缀）
│   ├── ingestion/
│   │   ├── parser.py              # parse_pdf / parse_text_file / parse_file（按后缀分发）
│   │   ├── cleaner.py             # clean_text（merge_line 区分 PDF 折行与 Markdown 换行）+ clean_markup（去 MD/MDX 标记噪音）
│   │   └── chunker.py             # TextChunker：固定步长滑窗 + 尾块合并策略，生成连续 chunk_index 与字符串 chunk_id
│   ├── vectorstore/qdrant_store.py# QdrantStore：唯一封装 Qdrant API 的层（建/删表、upsert、search、按 doc_path 删点、close）
│   └── retrieval/retriever.py     # Retriever(encoder, store)：依赖注入，拼向量检索并格式化 text/source/page/score
├── scripts/
│   ├── ingest.py                  # 批量入库 CLI（文件级异常隔离、先编码后删旧写新、统计日志）
│   ├── search.py                  # 检索 CLI（支持命令行参数单次查询与交互循环，输入 q 退出）
│   └── evaluate.py                # 15 题批量检索评测脚本（导出原始 JSON 与人工判卷 Markdown）
├── tests/                         # 单测（纯单测 + Mock）与标记为 integration 的模型集成测试
├── examples/                      # Day 1 等探索性小实验
├── pyproject.toml / uv.lock       # uv 项目与依赖锁文件
└── .env.example                   # 环境变量模板（真实 .env 已被 .gitignore 忽略）
```

边界原则：**向量长什么样归 Encoder 管；拿什么文本去查、查回来怎么排归 Retriever 管；Qdrant API 只出现在 vectorstore 层。**

## 3. 快速开始

### 3.1 安装依赖

```powershell
# 在项目根目录 knowledge-base/ 下执行（需本机已安装 uv）
uv sync
```

说明：
- 首次运行如果本地没有 `BAAI/bge-small-zh-v1.5` 缓存，会自动从 Hugging Face 下载；国内可提前设置镜像环境变量：`$env:HF_ENDPOINT="https://hf-mirror.com"`。
- 没有 cu130 对应 NVIDIA 驱动的机器，参考「1. 技术栈」中的 CPU 适配说明。

### 3.2 配置环境变量

```powershell
Copy-Item .env.example .env
# 按需编辑 .env（全部 7 个键在 Setting 中均为必填，缺少任意一个都会报 ValidationError）
```

### 3.3 准备语料与入库

1. 将 `.pdf` / `.md` / `.markdown` / `.txt` / `.mdx` 放入 `data/raw/`（支持子目录分类，子目录相对路径会记入 payload 的 `doc_path`）。
2. 运行入库（**必须从项目根目录用 `-m` 模块方式运行**，直接 `python scripts/ingest.py` 会因 `sys.path` 找不到 `app`）：

```powershell
uv run python -m scripts.ingest
```

入库幂等策略：
- 主键用 `uuid5(NAMESPACE_URL, "{doc_path}::{page}::{chunk_index}")` 生成，同一文件同一块位置重复入库不会新增点。
- 单文件内先全量编码攒批构造好全部 `PointStruct`，再执行 `delete_by_doc_path` + `upsert`，缩小“已删旧但新未写入”的失败窗口；单文件异常被捕获记入失败列表，不中断全局。
- 默认 `ingest(rebuild=False)` 按文件增量覆盖；若源文件被删除、移动目录导致旧 `doc_path` 残留为孤儿点，或在代码中调用 `ingest(rebuild=True)` 清空 collection 全量重建。

### 3.4 检索

```powershell
# 方式一：命令行直接带问题（不加引号也可以，脚本会自动拼接 argv）
uv run python -m scripts.search FastAPI 如何声明请求体

# 方式二：不带参数进入交互循环（输入 q / quit / 空行退出并关闭本地库连接）
uv run python -m scripts.search
```

> **注意**：本地嵌入式 Qdrant 对存储目录有**单进程文件锁**——同一时间不要一边开着 `search.py` 交互循环，一边跑 `ingest.py`（否则报目录被占用/锁冲突）。先退出一个再运行另一个。

## 4. 检索效果评测

### 4.1 实验设置

- **语料**：`data/raw` 下共 **29 份**文档（FastAPI 中文 `.md` × 8、LangChain/LangGraph 英文 `.mdx` × 19、无关主题中文 `.pdf` × 2 作为干扰库）。清洗前 2 份 PDF 入库为 197 chunks，29 份全量（清洗前）为 **2610 chunks**（幂等连跑两次库内向量总数恒为 2610）。
- **考题**：固定 15 道问题（含中文常规、口语换述、英文、中文问英文文档的跨语言对照、干扰库命中测试；`data/eval_questions.json` 本地文件不入 git），改进前后考题一字不改。
- **评判口径**：Top-K 相关 = 前 K 条文本中至少有 1 条真正答出该问题（与“期望来源文件是否在前 K”分开统计）。

### 4.2 清洗改进前后对比（分母均为 15）

改进内容：在清洗层加入 `clean_markup`——删除 FastAPI 外部代码引用占位符 `{* ... *}`、MDX 文件头 YAML frontmatter、常见 JSX 组件标签壳（`<Note>`、`<CodeGroup>` 等）与 `{/* ... */}` 注释，并压缩非 PDF 连续空行。

| 指标 | 改进前 Top-1 / Top-3 / Top-5 | 改进后 Top-1 / Top-3 / Top-5 | 变化 |
|---|---|---|---|
| 期望来源命中率（客观比对文件名） | 80.0% (12) / 86.7% (13) / 93.3% (14) | 80.0% (12) / 86.7% (13) / 93.3% (14) | 持平 |
| 人工内容相关性（文本真答出问题） | 60.0% (9) / 73.3% (11) / 80.0% (12) | **73.3% (11)** / **80.0% (12)** / **86.7% (13)** | **+13.3pp / +6.7pp / +6.7pp** |

### 4.3 实验结论

1. **只看来源命中率会误判改进无效**：三项来源命中率完全不变，但内容相关性显著提升——因为期望文件原本就在前 K，只是前 K 里混着无答案块或占位符噪音。
2. **局部此消彼长，不能只看总分**：清洗后 Q08（英文问工具定义）从 Top-5 未进目标文件直接提升到 Top-1 命中（0.691），Q05（禁额外 Cookie）Top-1 从讲 JS 无关段落变为命中“禁止额外的 Cookie”方法段；但 Q10 的 `approve/edit/reject` 原文块从第 2 名掉到第 4 名，Q14 的 Top-1 变成安装命令代码块。
3. **跨语言检索分数系统性下移**：英文查询目标文档 Top-1 分数约 0.64~0.70，中文问同一英文目标约 0.50~0.55（低约 0.10~0.17）——BGE-small-zh 是中文优化模型，跨语言检索不能靠单一固定相似度阈值硬切拒答。

## 5. 当前已知局限与后续方向

1. **语料源头缺代码（Garbage in, garbage out）**：FastAPI 官方源码 `.md` 用 `{* ../../docs_src/*.py *}` 外部引用示例代码；只拷 `.md` 未拷 `docs_src/` 导致代码示例未入库。清洗能删掉路径占位符噪音，但补不回缺失的代码（Q01 改进后内容相关性仍为 0）。后续应解析内嵌引用代码或解析渲染后的 HTML。
2. **MDX 标记只删了标签壳**：`clean_markup` 未删除标签内部的 `pip/npm` 安装代码文本，仍残留 `:::python`、`<dfn>`、HTML 图片标签、标题锚点 `{ #id }` 与 FastAPI 自定义 `/// note ... ///` 语法；相关噪音块仍会抢占 Top-K。
3. **跨语言检索模型瓶颈**：中文模型查英文 `.mdx` 区分度下降（Q13 改进后 Top-5 仍未命中目标文件）。后续方向：换多语言 Embedding 模型（如 BGE-M3 / multilingual-e5）在同一套考题上做对照实验。
4. **固定窗口切割与相邻块扎堆**：500 字符硬切会切断单词与代码上下文；相邻重叠 100 字的 chunk 同时进 Top-5（如 Q02 前 5 全部来自同一文件），Top-1 与 Top-5 分差常仅 0.03~0.09。后续方向：按段落边界切分、同文档相邻块合并或限制单文档占位名额、引入 Reranker。
5. **本地部署限制**：本地 Qdrant 目录单进程锁；增量模式不自动清理已删除/已移动源文件的旧 `doc_path` 点（需全量重建或全库 `doc_path` 清单 diff 清理孤儿点）。

## 6. 测试与代码检查

```powershell
# 跑纯单测与 Mock 测试（pyproject.toml 默认 addopts = ['-m not integration']，自动排除模型集成测试）
uv run pytest tests/

# 单独跑模型集成测试（需要本机 CUDA GPU 与已缓存模型）
uv run pytest tests/test_encoder.py -m integration

# ruff 静态检查
uv run ruff check app scripts tests
```
