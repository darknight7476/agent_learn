# 本周总结

## 同步与异步

1. 同步和异步的区别是什么？

   同步是阻塞式顺序串行完成任务，异步通过协程遇到需要等待的任务先交出控制权继续往下执行，除非明确要求等待再把结果传回来

2. 什么是协程？

   协程是被async修饰的函数，可以暂停、恢复的函数

3. 什么是事件循环？

   负责调度不同的协程决定哪个协程运行

4. `async` 和 `await` 分别起什么作用？

   async声明协程函数；await挂起当前协程等待可等待对象完成

5. `asyncio.run()` 有什么作用？

   异步程序入口，负责创建新的事件循环、把主协程包装为Task、结束后清理

6. `asyncio.create_task()` 和 `asyncio.gather()` 有什么区别？

   create_task()把协程包装为Task直接丢给事件循环，主协程继续工作不等待，同时存在弱引用陷阱；gather批量执行协程阻塞主协程等待结果

7. 为什么调用大模型 API 适合异步？

   因为网络之间需要协议交换等不需要cpu的等待时间长的I/O密集任务，通过异步可以同时处理多个请求，提高利用率

8. Semaphore 解决了什么问题？

   控制了同时进行的任务数量上限，防止资源占满、并发过载

9. asyncio.Lock 和 Semaphore 有什么区别？

   Lock控制的是协程之间的互斥保证同时只能由一个协程运行，是Semaphore(1)的特例

10. 如何设置请求超时？

    使用wait_for

11. 如何处理部分任务失败？

    使用gather(**`return_exceptions=True`**)、使用try/except

12. 并发数量是不是越大越好？

    不是，过大会带来服务端限流、本地资源耗尽、调度开销增加、超时和重试、延迟增加

## 数据库

1. ORM与SQL区别

   ORM是面向对象对SQL的封装，在高层实现了对数据库类型的屏蔽，能够自动将编程语言翻译为SQL语言操作数据库，同时ORM还支持把单条记录的实时修改，变为修改内存对象状态最后统一翻译提交

2. ORM中Engine、Model、Session职责

   Engine：负责管理与数据库之间的通信(全局唯一)，通过维护连接池需要时候分给应用程序一个连接用完回收

   Model：主要是负责设计数据库表的结构、关系(不涉及数据库操作)

   Session：负责管理事务不让用户直接对数据库修改(防止冲突)，对数据库的修改都是在这个沙箱完成，沙箱里出错不会影响到数据库

3. 异步数据库

   与同步底层一致，只是修改了涉及通信的部分需要使用`await`

# 完成情况

## 开发环境

- [x] Conda 环境 agent-week2（实际使用 agent 环境复用第一周依赖）
- [x] 安装全部 Python 依赖（sqlalchemy[asyncpg] / redis / httpx 等）
- [x] 启动 PostgreSQL（本机安装，带密码认证）
- [x] 启动 Redis（本机安装，requirepass 认证）
- [x] 配置 .env 和 .env.example

## 异步编程

- [x] 完成同步与异步对比实验
- [x] 理解协程和事件循环（含事件循环源码级执行流程梳理）
- [x] 使用 gather 并发执行任务
- [x] 使用 Semaphore 限制并发
- [x] 实现超时和异常处理

## 数据库

- [x] 掌握基本 SQL 增删改查（Core API + ORM API 两种风格）
- [x] 理解主键、外键、索引和事务
- [x] 使用 SQLAlchemy 2.0（Mapped/mapped_column 声明式模型）
- [x] 创建 User 模型
- [x] 创建 Conversation 模型
- [x] 创建 Message 模型
- [x] 完成三张表之间的关联（FK + relationship + back_populates + 级联删除验证）

## FastAPI 集成

- [x] 实现数据库依赖注入（get_db，一次请求一个 Session）
- [x] 实现创建会话接口
- [x] 实现发送消息接口（/chat/history/chat）
- [x] 实现历史消息查询接口（分页 limit/offset + 归属校验）
- [x] 实现消息持久化（两次 commit 事务边界：用户消息先落库再调模型）
- [x] 处理数据库异常（模型失败 502 + 用户消息保留可重试）

## Redis 与测试

- [x] 完成 Redis 基础操作（SET/GET/DEL/TTL/EXPIRE + 密码认证）
- [x] 实现异步 Redis 客户端（lifespan 管理连接池 + Depends 注入）
- [x] 实现历史消息缓存（Cache-Aside：回源→回填→命中）
- [x] 实现缓存失效（消息写入后 delete key）
- [x] 实现缓存降级（RedisError 捕获 + 日志 + 不拖垮主流程，超出课程要求）
- [x] 完成 10 个并发聊天请求测试
- [x] 完成 10 个并发缓存查询测试
- [x] 检查并发情况下的数据完整性

## 项目交付

- [x] 编写每日学习总结（concepts.md 20 知识点 / problems.md 21 条踩坑）
- [x] 整理项目目录（api/service/db/schemas/utils/core 分层）
- [x] 完成 README 更新（安装运行说明 + API 文档 + 架构图）
- [x] 提交 Git Commit（按功能模块分次提交）
- [x] 整理本周遇到的问题和解决方案（problems.md）

# 遗留问题清单

1. **同会话并发消息顺序错乱**：并发测试中 assistant_message_id 完全乱序（30,25,24,29,...），原因是大模型响应耗时不同，先发的不一定先写库。解决方向：会话级串行化（每会话同时只处理一条消息，如会话级 asyncio.Lock 或消息队列），注意不能加全局锁否则并发能力归零。
2. **chat 链路的缓存方案 X 未充分验证**：chat_with_history 命中缓存拼上下文时，历史里不含本条新消息（靠手动补最后一行解决），并发场景下"缓存命中了别的请求刚写的旧值"未测试。备选方案 Y：chat 链路不走缓存直接查 PG，缓存只服务纯查询接口。
3. **缓存击穿未防护**：并发测试跳过预热时，10 个请求同时未命中、同时回源查 PG。生产解法：分布式锁/singleflight，或者接受（学习项目量级下无害）。
4. **空列表缓存语义**：`cache.get` 返回 None 表示"未命中或降级"，调用方无法区分"缓存挂了"（应告警）和"正常未命中"（正常指标）。靠日志区分，未来可引入指标。
5. **use_mock 未接入 API 层**：并发压测仍走真实 DeepSeek（消耗了较多额度），接口需要暴露 use_mock 参数。
6. **except 收窄未尽**：chat_service 的模型调用 except Exception 范围偏大（会把非模型异常误转 502），应换成 `(OpenAIError, asyncio.TimeoutError)`。
7. **时钟来源统一**：db_curd.create_messages 用 datetime.now，chat_service 用 func.now()，应统一为 func.now()（数据库时钟）。
8. **Alembic 迁移**：本周用 create_all/drop_all 建表，正式项目需要 Alembic 管理结构变更。
9. **认证系统**：user_id 由客户端明文传入只是学习阶段做法，正式项目需要 JWT 等认证机制。
10. **流式输出与持久化结合**：SSE 流式已在第一周实现但未接持久化，"边流边攒、流完落库"是进阶练习。

# 本周核心指标

- 10 并发聊天：2.00s（对比串行 15-20s，异步收益 ~10x）
- 10 并发缓存查询：0.28s，平均 28ms/请求，命中后跳过 PG
- 事务边界设计：模型调用失败时用户消息 100% 保留（id=8 的失败现场可查证）
- 降级设计：Redis 宕机时系统继续可用，仅损失缓存加速
