# 自己实现的功能和代码

asyncio测试实例通过一个简单案例应用了一下

学习了SQLAlchemy简单实践了如何使用SQLAlchemy进行增删改查

[agent数据库搭建](../../../projects/app/db)使用ORM搭建了一个简单的agent数据库记录用户、会话、消息三张表

重构了项目结构[加入了对应的service层](../../../projects/app/service)将api所需实现功能和异常处理全都放在该层做

[数据库CRUD层](../../../projects/app/service/db_curd.py)实现会话归属校验（一条select同时校验存在+归属，统一404）、历史消息查询（分页+Cache-Aside接入）

[聊天持久化](../../../projects/app/service/chat_service.py)实现两次commit事务边界：用户消息先落库再调模型，失败保留现场可重试；写入后失效对应缓存

[缓存服务](../../../projects/app/service/cache_service.py)实现通用CacheService（get/set/delete + TTL），RedisError统一降级+日志，key由函数统一管理

[连接管理](../../../projects/app/db/database.py)实现lifespan管理的异步PG引擎和Redis客户端，get_db/get_redis依赖注入

[API层](../../../projects/app/api)实现/conversations创建会话、/conversations/{id}/messages查历史（Query参数+from_attributes ORM转换）、/chat/history/chat聊天接口

并发测试实现10并发聊天（2.00s全部成功）+10并发缓存查询（0.28s平均28ms）两组测试
