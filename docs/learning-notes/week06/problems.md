# 问题、错误和解决方案

## Day 1：SimpleMemory

### 1. get_recent 没实现截取，错误输出被标成「正常」

- 现象：`get_recent('thread_a', 1)` 打印出 2 条消息，输出旁标注「n正常打印」；n=4 打印全部是对的，但那是碰巧。
- 原因：函数只做了 n=0 / 负数判断，截取逻辑没写——`result = self.histories[thread_id]` 原样返回整个历史；核对输出时没对照预测，把不符合预期的结果解释成了符合。
- 解决：`result[-n:]` 只取最后 n 条；改后 n=1 只出 1 条。
- 教训（升级⚠️：week05 复盘已点名「预测与实际不对齐」，第 2 次同类）：每行输出旁边先写预期，不一致当场标 ❌，不解释成符合。

### 2. n=0 返回 None——返回类型不一致

- 现象：get_recent 有时返回 list 有时返回 None，调用方每次都要判 None。
- 原因：把「没有值」表达成了另一种类型，在接口里埋雷。
- 解决：统一返回 list（n=0 → `[]`）。不能靠 `result[-0:]` 实现：Python 里 `result[-0:] == result[0:]` 返回全部，必须提前返回。
- 教训：函数返回类型永远一致；边界值 0 在切片语义里有陷阱。

### 3. 读不存在的 thread_id 会静默创建幽灵线程

- 现象：get_recent 一个不存在的 thread_id，不报错，但 histories 里多出一个空线程。
- 原因：`defaultdict(list)` 的读访问 = 自动创建；typo 的 thread_id 静默通过，之后遍历 keys / 序列化 / 统计全带上它。
- 解决：读操作用 `self.histories.get(thread_id, [])`；写操作继续依赖 defaultdict 自动创建。
- 教训：defaultdict 的自动创建对写是特性，对读是 bug 温床。

## 经验沉淀

- 口诀沿用：先侦察（证据/行号/最小探针）→ 预测 → 运行 → 对比。新增：review 的确认标准是「重跑后的输出」，不是「我说改好了」。
## Day 2：checkpoint_demo

### 1. 又用 conda 环境跑（升级⚠️ 第 2 次）

- 现象：traceback 第一帧路径 `D:\\conda\\envs\\agent\\...`（week05 #4 同款错误，第 2 次）。
- 后果：conda 里 langgraph 版本可能与 venv 1.3.4 不同，源码锚点行号对不上，排查白费劲。
- 解决：`uv run python examples/checkpoint_demo.py`，traceback 变 `.venv\\...`，实测行为一致。
- 教训：跑任何脚本先看 traceback 第一帧路径；写进提交前检查清单。

### 2. 「json 序列化」实际是 msgpack

- 现象：预测写「json 序列化报错」，实际报错 `TypeError: Type is not msgpack serializable`（ormsgpack.packb）。
- 原因：类名 JsonPlusSerializer 带偏了——类名 ≠ 编码格式。
- 教训：报错原文读最后一行，格式词（msgpack/json/pickle）要记准，Day 6 排查 SQLite 报错靠它。

### 3. open("../README.md") FileNotFoundError——相对路径按 cwd 解析

- 现象：从项目根 `uv run`，`../README.md` 指到 projects/ 下不存在；报错炸在节点 h 内部（FileNotFoundError），而不是 put_writes。
- 原因：相对路径以进程 cwd 为基准，不是脚本文件所在目录。
- 教训：同一段代码两次报错形状完全不同（节点层 vs 持久化层）——**炸点位置即层次**，这是定位问题的第一线索。

## 经验沉淀（续）

- 「先预测（写进注释）→ 运行 → 对照」在报错预测上同样有效：TODO 5 的预测「h 跑完才报错」命中，报错类型用词偏差被对照抓出。

