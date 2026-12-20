# 问题、错误和解决方案

## Day 1：SimpleMemory

### 1. get_recent 没实现截取，错误输出被标成「正常」

- 现象：`get_recent('thread_a', 1)` 打印出 2 条消息，输出旁标注「n正常打印」；n=4 打印全部是对的，但那是碰巧。
- 原因：函数只做了 n=0 / 负数判断，截取逻辑没写——`result = self.histories[thread_id]` 原样返回整个历史；核对输出时没对照预测，把不符合预期的结果解释成了符合。
- 解决：`result[-n:]` 只取最后 n 条；改后 n=1 只出 1 条。
- 教训（升级⚠️：week05 复盘已点名「预测与实际不对齐」，第 2 次同类）：每行输出旁边先写预期，不一致当场标 ❌，不解释成符合。

### 2. role 拼写 assailant（行凶者）——应为 assistant

- 现象：两个 thread 的历史里 role 全是 assailant。
- 原因：拼写错误；同类错误 week05 已出现（单复数），第 2 次，升级⚠️。
- 解决：全文替换为 assistant 后真的重跑一遍确认输出，不只口头说改了。
- 教训：改完必须重跑验证；拼写进提交前检查清单。

### 3. n=0 返回 None——返回类型不一致

- 现象：get_recent 有时返回 list 有时返回 None，调用方每次都要判 None。
- 原因：把「没有值」表达成了另一种类型，在接口里埋雷。
- 解决：统一返回 list（n=0 → `[]`）。不能靠 `result[-0:]` 实现：Python 里 `result[-0:] == result[0:]` 返回全部，必须提前返回。
- 教训：函数返回类型永远一致；边界值 0 在切片语义里有陷阱。

### 4. 读不存在的 thread_id 会静默创建幽灵线程

- 现象：get_recent 一个不存在的 thread_id，不报错，但 histories 里多出一个空线程。
- 原因：`defaultdict(list)` 的读访问 = 自动创建；typo 的 thread_id 静默通过，之后遍历 keys / 序列化 / 统计全带上它。
- 解决：读操作用 `self.histories.get(thread_id, [])`；写操作继续依赖 defaultdict 自动创建。
- 教训：defaultdict 的自动创建对写是特性，对读是 bug 温床。

## 经验沉淀

- 口诀沿用：先侦察（证据/行号/最小探针）→ 预测 → 运行 → 对比。新增：review 的确认标准是「重跑后的输出」，不是「我说改好了」。
