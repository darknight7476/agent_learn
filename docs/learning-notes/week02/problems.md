# 问题、错误和解决方案

## 问题1

现象：在测试并发Task.Group和as_completed时，整体速度比gather慢几秒

原因：使用同步循环去获取result过程中存在并发串行化问题，即在循环中获取结果

## 问题2

现象：在进行异步增删改查的时候一个session只能执行一次操作

原因：实际调用一个session只能支持一个begin顶级事务的绑定，所以再第二次使用begin创建就会抛出错误

## 问题3

在构建ORM对象时使用`user`这个保留关键字作为表名和列名，这在postgresql中是不建议的

原因：因为`USER`是postgresql的内置函数，如果用这个作为表名时任何地方写原生SQL需要加上双引号

## 问题4

设计ORMModel时，Messages的content属性设计为允许为空，本身是出于思维链content为空设计，但是在role为‘user’时空信息代表垃圾信息不应该存储

解决方案：content 改为 `nullable=False`，模型未返回内容时存空字符串；修改列约束后 `create_all` 不会改已有表，需要 drop_all + create_all 重建

## 问题5

现象：调用协程函数 `call_deepseek(messages)` 后直接访问 `response.choices`，报 AttributeError / 拿到协程对象

原因：调用协程函数只会得到协程对象，必须 `await` 它才有真正的返回值

## 问题6

现象：非流式响应取 `result.choices[0].delta.content` 报 AttributeError

原因：`.delta` 只存在于流式 chunk（`stream=True` 的 `ChatCompletionChunk`）中；非流式完整响应（`stream=False`）取 `.choices[0].message.content`。两者结构不同，不能混用

## 问题7

现象：`db.scalars(select(...))` 的返回值直接和 `None` 比较，导致"会话不存在"的 404 校验永远不触发

原因：`db.scalars()` 返回的是 ScalarResult 结果集（可迭代），不是单个对象，永远不会是 None。取单个值应使用 `db.scalar()`（= scalars + first 的合体）或对结果集调用 `.first()` / `.all()`

## 问题8

现象：`select(Messages.role, Messages.content)` 配合 `scalars()` 查询，返回的全是字符串，content 丢失

原因：select 多列返回的是 Row 元组，而 `scalars()` 对多列查询只取每行第一列。要拿完整 ORM 对象应写 `select(Messages)`；列名也要写对（`Messages.conversation_id` 而不是借 Conversations 表过滤，后者会引入隐式笛卡尔积）

## 问题9

现象：历史消息查询用 `order_by(Messages.id.desc())`，拼 LLM 上下文时对话顺序变成"从新到旧"

原因：同一个查询有两个消费方（查历史 API 和拼模型上下文），倒序只满足前者。数据层顺序应符合时间线语义（正序 asc），展示顺序（倒序）留给 API/展示层处理

## 问题10

现象：在 async 函数里写 `yield` 后又在函数末尾 `return` 结果对象，调用方 await 报错

原因：函数一旦有 yield 就变成异步生成器，不再是普通的"返回结果"函数。SSE 流式输出属于 API 层职责，service 层只返回完整结果

## 问题11

现象：`await db.refresh()` 不传参数报错；以及误以为拿自增 id 需要 refresh

原因：refresh 的语义是"重新从数据库 SELECT 加载对象的最新值"，必须传入对象。而自增 id 是在 flush/commit 执行 INSERT 时通过 `RETURNING` 由数据库返回并当场回填到对象上的，配合 `expire_on_commit=False`，commit 后属性直接可用，不需要 refresh

## 问题12

现象：`chat_with_history` 的返回注解写了未 import 的 `Chat`，整个模块 import 时就 NameError

原因：Python 的函数注解在定义时求值，名字不存在会让 import 直接失败，不是运行到才报错

## 问题13

现象：模型调用失败时直接 `raise HTTPException(502)`，原始错误信息丢失；且 except 范围过大，容易把 404 等业务异常也吞成 502

解决方案：`raise ... from e` 保留异常链 + `logger.exception` 记日志；except 尽量收窄为模型相关异常（如 `OpenAIError`、`asyncio.TimeoutError`），避免吞掉校验类异常

## 问题14

现象：conversations 接口 `create_conversation` 返回后客户端拿到的是奇怪结构

原因：async 函数调用少了 `await`，把协程对象丢给了 FastAPI 序列化

## 问题15

现象：GET 接口的路径参数 `conversation_id` 没有类型注解，启动时 FastAPI 报错

原因：FastAPI 靠注解决定参数来源，无注解的参数不会被当成路径参数。GET 请求的习惯做法是用 query 参数（`Annotated[Schema, Query()]`），不要用 GET body，避免工具链兼容问题

## 问题16

现象：`response_model=ResponseQueryMessage`（单对象）与实际返回的 ORM 对象列表不匹配，接口 500

原因：Pydantic 默认不认 ORM 对象，需要 schema 用 `model_config = ConfigDict(from_attributes=True)`，并且 response_model 声明为 `list[MessageOut]`。schema 里建议包含 id 和 created_at，纯 role+content 的历史记录缺少排序和时间信息

## 问题17

现象：conversations 行的 update_at 在插入新消息后没有更新

原因：ORM 的 `onupdate` 是行级触发，只在 conversations 这一行自身发生 UPDATE 时生效；子表（messages）插入不会触碰父表。需要手动 `conv.update_at = func.now()` 让该行变脏并随 commit 提交。另外统一时钟来源：`func.now()` 用数据库服务器时钟（多应用服务器部署时唯一可信），`datetime.now` 用应用服务器时钟，两者不要混用

## 问题18

现象：`call_deepseek(messages)` 内部对已是 dict 的 messages 列表再调 `msg.model_dump()`

原因：重构后入参从 Pydantic 对象换成了 list[dict]，dict 没有 model_dump 方法。函数入参变化后内部转换要同步调整，注解也要改精确（`list[dict]`）

## 问题19

现象：`extra_body={'thinking': thinking}` 从 `{'type': 'disabled'}` 改成 bool

原因：重构时改变了 API 参数的格式约定，调用外部 API 前要核对文档的参数结构，否则可能被拒绝或静默忽略。此次 DeepSeek 接受了 bool，但这属于侥幸，应核对文档确认

## 问题20

现象：mock 参数设计成直接 raise 502（实际是 force_fail），没有真正实现"返回假回复"的 mock

原因：混淆了两个测试意图：mock（不花额度测成功链路）和 force_fail（测失败分支）。参数命名和实现应与测试意图一一对应

## 问题21

现象：service 层的 HTTPException 在被无 HTTP 上下文的场景（CLI、定时任务）复用时不合适

原因：service 层依赖 FastAPI 类型破坏了分层纯度。更干净的做法是 service 抛自定义业务异常，API 层捕获后转成 HTTPException。本周为求简单暂用 HTTPException，已记录权衡
