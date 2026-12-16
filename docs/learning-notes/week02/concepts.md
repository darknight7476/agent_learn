# 本周理论知识

## [同步与异步](../week01/concepts.md)

同步任务是阻塞式顺序串行完成，异步任务会并发等待完成任务消耗时间只取决于最长的任务

| 对比维度       | 同步             | 异步                 |
| -------------- | ---------------- | -------------------- |
| 执行方式       | 按顺序执行       | 任务交替推进         |
| 等待期间       | 通常阻塞当前线程 | 可以执行其他任务     |
| 代码复杂度     | 较低             | 相对较高             |
| I/O 密集型任务 | 效率可能较低     | 通常效率较高         |
| CPU 密集型任务 | 适合直接执行     | 单纯异步不一定有优势 |

## 协程

可以暂停执行并在之后恢复执行的函数

在python中涉及协程的基础库是`asyncio`大多异步框架都基于此进行搭建，使用`async`和`await`标识异步函数，真正允许不能直接调用`main()`，`asyncio`提供了几种方法

```python
# 运行最外层入口函数
asyncio.run() 

# 对协程执行 await
async def main():
    await say_after(1, 'hello')
    await say_after(2, 'world')

# asyncio.create_task()用来并发运行多个协程
async def main():
    task1 = asyncio.create_task(
        say_after(1, 'hello'))
    task2 = asyncio.create_task(
        say_after(2, 'world'))
    await task1
    await task2

# 使用asyncio.TaskGroup类替换
async def main():
    async with asyncio.TaskGroup() as tg:
        task1 = tg.create_task(
            say_after(1, 'hello'))
        task2 = tg.create_task(
            say_after(2, 'world'))
```

能够使用`await`的三类可等待对象

1. 协程
2. 任务
3. Future

>协程包括协程函数(定义为async def的函数)和协程对象(调用协程函数返回的对象)
>
>任务是由 `asyncio.create_task() `等函数封装的协程，能够自动并发调度协程
>
>Future表示一个异步操作的结果

## 创建任务

`asyncio.create_task(coro, ***, name=None, context=None)`函数被用来将协程封装为Task并调度执行

`asyncio.TaskGroup.create_task()` 可允许方便地等待包含多个相关任务的分组

```python
async with asyncio.TaskGroup() as tg:
        task1 = tg.create_task(some_coro(...))
        task2 = tg.create_task(another_coro(...))
    print("Both tasks have completed now.")
```

>`async with` 语句将等待分组中的所有任务结束。在等待期间，仍可将新任务添加到分组中,一旦最后的任务完成并退出 `async with` 代码块，将无法再向分组添加新任务
>
>保存一个指向此函数的结果的引用，以避免任务在执行过程中消失。事件循环将只保留对任务的弱引用，未在其他地方被引用的任务可能在任何时候被作为垃圾回收

`asyncio.gather(*aws, return_exceptions=False)`可以并发运行aws序列中的可等待对象，如果所有可等待对象都成功完成，结果将是一个由所有返回值聚合而成的列表。结果值的顺序与aws 中可等待对象的顺序一致可以被`Task.Group`取代，出现异常不会直接取消全部任务

`coroutine asyncio.to_thread(func, /, **args, ***kwargs)`在不同的线程中异步地运行函数 *func*，避免在协程中阻塞事件循环

> 协程和Task的区别	
>
> 协程的特点：
>
> - 是惰性的，创建后不会自动执行
> - 需要被 `await`，或者被包装成 `Task` 才会运行
>
> `Task` 是 asyncio 中的调度单位其特点为：
>
> - 包装协程
> - 可被事件循环调度(在创建完的那一刻就已经在事件循环中开始执行了)
> - 可以并发运行
> - 可以 `await`(这里await作用不再是启动，而是为了等待结束并获取结果)
>
> > 协程是“要做的事情”，Task 是“已经交给事件循环去安排执行的事情”

`asyncio.wait_for(aw, timeout)`等待aw完成，timeout秒后超时，aw是协程会自动执行,注意超时后会等待aw协程真正被取消

`asyncio.wait(aws, *, timeout=None, return_when=ALL_COMPLETED)`并发地运行*可迭代对象aws中的实例*并进入阻塞状态直到满足 *return_when* 所指定的条件：`FIRST_COMPLETED`、`FIRST_EXCEPTION`、`ALL_COMPLETED`

`asyncio.as_completed(aws, *, timeout=None)`(产生任务的生成器不可被用作 aws 可迭代对象)返回一个产生协程的迭代器，谁先完成就先处理谁。

## 事件循环

它负责：

1. 管理多个协程任务
2. 调度协程开始执行
3. 检查哪些任务正在等待
4. 当等待条件满足时，恢复相应任务
5. 不断循环，直到任务完成

| 结构                      | 作用                                             |
| :------------------------ | :----------------------------------------------- |
| **就绪队列 ready queue**  | 存放“现在就可以执行”的回调（callback）           |
| **定时器堆 timer heap**   | 存放 `call_later` / `sleep` 这类定时任务         |
| **I/O 多路复用 selector** | 监听 socket 等 I/O 事件（epoll / kqueue / IOCP） |

```python
while True:
    # 1. 计算最近的定时器还有多久到期，作为 select 的超时时间
    timeout = 计算到下一个定时器的剩余时间()

    # 2. 等待 I/O 事件，最多等 timeout
    events = selector.select(timeout)

    # 3. 把到期的定时器回调、I/O 回调放进就绪队列
    把到期的定时器回调加入 ready
    把就绪的 I/O 回调加入 ready

    # 4. 依次执行就绪队列里的所有回调
    for callback in ready:
        callback()
```

本身协程的执行还是由Task内部进行完成，示例如下：

```text
asyncio.run(main())
  └─ 创建事件循环，把 main 协程包装成 Task，放入就绪队列

事件循环 run_forever()
  └─ 从 ready 取出 main 的 Task.__step
       └─ main_coro.send(None)
            ├─ create_task(A)  → A 的 Task.__step 加入 ready
            ├─ create_task(B)  → B 的 Task.__step 加入 ready
            ├─ print("任务已经创建")
            └─ await task1  → main 挂起，等 task1 完成

事件循环继续
  └─ 取出 A 的 Task.__step → A_coro.send(None) → 执行到 sleep(2)，注册定时器，挂起
  └─ 取出 B 的 Task.__step → B_coro.send(None) → 执行到 sleep(1)，注册定时器，挂起
  └─ 就绪队列空了，selector.select(超时=1s)

1 秒后
  └─ B 的定时器到期 → 把 B 的 __wakeup 放入 ready
  └─ 取出 B 的 __wakeup → B_coro.send(None) → 打印 "B: 完成" → 协程结束 → task2 设置结果
       └─ task2 完成 → 触发 main 上挂的 await task2 的回调（但 main 还在等 task1）

2 秒后
  └─ A 的定时器到期 → 把 A 的 __wakeup 放入 ready
  └─ 取出 A 的 __wakeup → A_coro.send(None) → 打印 "A: 完成" → 协程结束 → task1 设置结果
       └─ task1 完成 → main 被唤醒，加入 ready

事件循环取出 main 的 __wakeup
  └─ main_coro.send(None) → await task1 返回 → 执行 await task2（已完成，立即返回）→ main 结束
```

## 同步原语

`asyncio.Lock`实现互斥锁的类保证对共享资源的独占

- **acquire**()：获取锁。一个以上的协程在等待锁，被执行的协程将是第一个开始等待锁的协程

- **release**()

  释放锁。当锁为 *locked* 时，将其设为 *unlocked* 并返回

- **locked**()

  如果锁为 *locked* 则返回 `True`

```python
lock = asyncio.Lock()

# ... later
async with lock:
    # access shared state
```

`asyncio.Semaphore` 管理一个内部计数器，每次 `acquire()` 减一，`release()` 加一，计数器为 0 时后续 `acquire()` 会阻塞等待。

解决的是“**同时最多跑 N 个**”的问题，而不是“每秒最多跑 N 个”

```python
semaphore = asyncio.Semaphore(3)

async with semaphore:
    print(f"用户 {user_id} 开始请求")
```

## SQLAlchemy(ORM)

直接使用数据库需要编写大量的SQL语句，这是极其不健康的，为了简化这个过程同时屏蔽不同数据库之间的差异，ORM采用抽象对象的方式代替数据库原生SQL操作

中间存在以下映射：

1. 数据库表--->python类
2. 数据库记录--->python对象
3. 数据库字段--->python对象属性

```python
# 将表映射为一个类
class User(Base):
    # 表的名称
    __tablename__ = "user_account"
	# 声明表的列
    # 名称对应数据库中列名
    # 每列的数据类型由Mapped[]注释的类型决定
    # 每个表都需要有一个主键，在类中体现为必须有个设置为primary_key=True的属性
    id: Mapped[int] = mapped_column(primary_key=True)
    # mapped_column可以自定义更细致的列的属性
    name: Mapped[str] = mapped_column(String(30))
    fullname: Mapped[Optional[str]]
	# relationship表示两个表之间的关联关系
    addresses: Mapped[List["Address"]] = relationship(
         back_populates="user", cascade="all, delete-orphan"
     )
```

### Core API

#### 建立连接

首先需要构建数据库连接字符串，利用`create_engine`构建连接后才能进行后续操作(其本身只是一个管理者，重复创建没有收益)

```python
'''
dialect+driver://username:password@host:port/database 
dialect: 数据库类型，如 mysql, postgresql
driver: 使用的驱动，如 pymysql, psycopg2
username/password: 数据库的用户名和密码
host/port: 数据库服务器地址和端口
database: 要连接的数据库名称
'''
postgresql_url = "postgresql+psycopg2://user:password@localhost:5432/mydatabase"
postgresql_engine = create_engine(postgresql_url, echo=True)
```

在创建`engine`时还会创建数据库连接池，最好一个模块创建一个全局连接，多次重复创建会出现污染连接池、连接泄露等问题

> 数据库连接池：**预先创建并维护一组数据库连接，应用需要时从池中借用，用完归还，从而避免频繁创建和销毁连接，并控制数据库连接数量**，基本流程如下
>
> ```python
> 应用请求数据库
>   -> 从连接池借一个连接
>   -> 执行 SQL / ORM 操作
>   -> 提交或回滚事务
>   -> 连接归还连接池
> ```

#### 定义表

数据库中的表可以通过`Table`对象描述

```python
# 建立连接
postgresql_url = 'postgresql+psycopg2://postgres:postgre123@localhost:5432/mydb'
postgresql_engine = create_engine(postgresql_url, echo=True)
metadata = MetaData()

# 定义一个users表
users_table = Table(
    'users', metadata,
    Column('id', Integer, primary_key=True),
    Column('name', String(50), nullable=True),
    Column('email', String(100), unique=True),
)

# metadata.create_all() 会检查所有与此 metadata 关联的表，并在数据库中创建它们
metadata.create_all(postgresql_engine)
```

#### 增删改查

```python
# 增删改查
stmt_add = insert(users_table).values(name='Alice', email='alice@examples.com')
with postgresql_engine.connect() as conn:
    conn.execute(delete(users_table).where(users_table.c.email == "alice@examples.com"))
    result = conn.execute(stmt_add)
    conn.commit() # Core API 需要手动提交事务
    print(f"插入成功，主键 ID: {result.inserted_primary_key}")

stmt_find = select(users_table)
stmt_where = select(users_table).where(users_table.c.name == 'Alice')
with postgresql_engine.connect() as conn:
    # 执行查询并获取所有结果
    results = conn.execute(stmt_find).fetchall()
    for row in results:
        print(f"ID: {row.id}, Name: {row.name}, Email: {row.email}")

    result = conn.execute(stmt_where).first()
    if result:
        print(f"查询到 Alice: {result}")

stmt_update = (
    update(users_table)
    .where(users_table.c.name == 'Alice')
    .values(email='alice_new@examples.com')
)

with postgresql_engine.connect() as conn:
    conn.execute(stmt_update)
    conn.commit()
    print("Alice 的邮箱已更新。")

stmt_delete = delete(users_table).where(users_table.c.name == 'Alice')

with postgresql_engine.connect() as conn:
    conn.execute(stmt_delete)
    conn.commit()
    print("Alice 的记录已删除。")
```

### ORM API

ORM与Core不同是将数据库表映射为类，能够以面向对象的方法去处理数据库

#### 声明模型

常见方式利用超类`declarative_base`创建一个基类，所有的ORM都是从该基类派生的子类，具体的映射方法都被写好在基类当中，在子类中只需要定义列即可

```python
# 创建基类
Base = declarative_base()
# 目前更推荐这种方式
class Base(DeclarativeBase):
    pass

# 定义User模型类,继承Base
class User(Base):
    # 指定该类映射到哪张表
    __tablename__ = 'users'  # 数据库表名

    # 使用Mapped和mapped_column进行类型注解
    # Mapped主要用于类型检查
    # mapped_column定义数据库层面列的属性
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    email: Mapped[str] = mapped_column(String(100), unique=True)

    def __repr__(self):
        return f"<User(id={self.id}, name='{self.name}', email='{self.email}')>"

# 创建表
Base.metadata.create_all(postgresql_engine)
```

声明式基类主要用来告诉SQLAlchemy哪些类是数据库表类，主要完成：

1. **收集映射信息**：读取类中定义的 `__tablename__`、`mapped_column` 等属性
2. **构建 `Table` 对象**：在底层的 `MetaData` 集合中，为 `User` 类创建对应的数据库表结构定义
3. **注册映射器**：将该类与数据库表之间的转换逻辑（Mapper）注册到 SQLAlchemy 的 `registry` 中

> ​	其它类全都继承Base类，所以`Base.metadata`保存了子类所有关于数据库表结构定义的元数据，所以可以只对Base进行`create_all`操作即可创建所有不存在的表，如果是对已知表进行结构变更等操作需要使用`Alembic`迁移
>
> ​	必须要先定义模型再建表，不然Base的元数据中不会注册子类

#### Session

ORM中的工作区，所有增删改查都要现在Sesison中记录在统一commit，用于管理ORM对象以及事务

> 一个session只能支持一个begin顶级事务块的绑定如果同时存在多个begin的创建，那么第二个开始就会抛出错误，可以使用begin_nested创建保存点来在内部替换，但是begin_nested只会在创建的时候进行flush，需要内部手动flush不然错误会传到下一个操作导致操作原子性受到影响

> session中主要是add、flush、commit，整个流程如下所示：
>
> ```python
> transient（游离，未关联 Session）
>    │ add() / add_all()
>    ▼
> pending（已登记，尚无主键，未发 SQL）
>    │ flush()（自动或手动）
>    ▼
> persistent（已写入当前事务，有主键，可被查询命中）
>    │ commit()
>    ▼
> （提交后默认 expire，对象属性过期；Session 关闭后变 detached）
> ```
>
> 需要注意的是`add`并没有写入库，同时同一对象重复插入是不行的，add一个对象会触发级联连带着关联对象一起添加，此时还没写入库无主键
>
> flush会把前面的更改全都同步到数据库当前session中,此时还没有完成持久化，其它会话还读不到，同时注意query和execute之前会自动flush一次
>
> commit=flush+数据库commit，但是执行过后所有对象都会被标为过期，想要访问之前的对象需要重新发送

> update
>
> ```python
> session.get() → 对象进入 identity map（被 Session 跟踪）
>        │
> obj.attr = x → 属性 setter 被拦截，对象标记 dirty，记入 attribute history
>        │        （仅改内存，无 SQL）
>        ▼
> flush() → Unit of Work 比对 history，只对变化的列发 UPDATE（在事务内）
>        │
> commit() → 结束事务，改动持久化、对其他会话可见
> ```
>
> SQLAlchemy维护`session.new`（pending）、`session.dirty`（已跟踪且被改）、`session.deleted`三类集合
>
> attribute history以`(added, unchanged, deleted)`形式记录修改，每次只会改变被修改的列
>
> 如果修改完后不commit，事务结束后修改也会丢失

> delete是反方向的add
>
> ```text
> session.delete(obj) → 对象标记 deleted，加入 session.deleted（仅内存，无 SQL）
>        │
> flush() → 发 DELETE 语句（在当前事务内），对象从 identity map 移除
>        │
> commit() → 事务提交，删除对其他会话可见，对象变 detached
>    （若 rollback → DELETE 被撤销，对象恢复 persistent）
> ```
>
> 同时delete智能不能针对刚add还未flush的对象，不会级联删除，同时delete后对象属性仍可访问

```python
# 会话类创建
Session = sessionmaker(bind=postgresql_engine)

# 增删改查
# 创建Session实例
with Session() as session:
    # 创建User对象
    new_user = User(name= 'Bob',email='bob@examples.com')

    # 添加对象到Session
    session.add(new_user)

    # 提交事务，将更改写入数据库
    session.commit()
    print(f"新用户已创建: {new_user}")

with Session() as session:
    # 查询所有用户
    all_users = session.query(User).all()
    print(f"所有用户: {all_users}")

    # 按条件查询
    bob = session.query(User).filter_by(name='Bob').first()
    print(f"查询到的 Bob: {bob}")
	
    # 推荐做法
    stmt = select(User).where(User.name == 'Bob')
    bob = session.execute(stmt).scalar_one_or_none()
    print(f"2.0 风格查询到的 Bob: {bob}")

with Session() as session:
    #get
    # 根据主键查询对象
	user_update = session.get(User, 1)
    # query
    user_update = session.query(User).filter_by(name= 'Bob').first()
    if user_update:
        user_update.email = 'bob_new@examples.com'
        session.commit()
        print("Bob 的邮箱已更新。")

with Session() as session:
    user_delete = session.query(User).filter_by(name= 'Bob').first()
    if user_delete:
        session.delete(user_delete)
        session.commit()
        print("Bob 的记录已删除。")
```

session最好通过`with`上下文管理器使用保证会话在结束后被正确关闭

sessionmarker只是一个可以批量生成相同配置session的一个工厂，因为每次操作都应该使用独立的session避免相互影响，所以为了避免重复创建操作设计了这样的方式进行配置复用

> execute返回Result，scalars返回ORM对象

#### 数据库迁移

数据库表结构发生变化需要更新，手动更新容易出错，为此可使用`Alembic`自动检测变化并生成迁移脚本

#### 关系定义

ORM还可以处理表之间的关系

> 注意区分
>
> | ForeignKey     | 外键，建立数据库层面的关联      |
> | -------------- | ------------------------------- |
> | relationship   | 建立 Python 对象之间的关联      |
> | back_populates | 在两个 ORM 属性之间建立双向关系 |

```python
class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = 'user'
    id: Mapped[int] = mapped_column(primary_key=True)
    chats: Mapped[list['ChatHistory']] = relationship(
        back_populates='user'
    )

class ChatHistory(Base):
    __tablename__ = 'chathistory'

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('user.id'))
    session_id: Mapped[int] = mapped_column(nullable=False)
    role: Mapped[Literal['user', 'system', 'assistant']] = mapped_column(String(20),nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    user: Mapped['User'] = relationship(
        back_populates='chats'
    )
```

```text
users (一)                          chat_history (多)
┌──────────┐                       ┌──────────────────────┐
│ id (PK)  │◄──────────────────────│ user_id (FK → users.id)│
└──────────┘   物理外键在"多"方     │ id (PK)               │
                                    │ content               │
                                    └──────────────────────┘

ORM 层：
User.chats        → Mapped[list[ChatHistory]]  （集合侧，一对多）
ChatHistory.user  → Mapped["User"]             （标量侧，多对一）
两者通过 back_populates 配对成同一个关系的两端
```

关系型数据库要求**"多"的一方必须持有指向"一"的一方的主键**，所以外键必须写在`ChatHistory`

Mapped不同推断出的关系方向以及类型就不同

back_populates能够自动实现内存同步

## 异步ORM

异步engine需要使用`create_async_engine`

```python
engine = create_async_engine(
    DATABASE_URL,
    pool_size=10,        # 池里常驻连接数
    max_overflow=20,     # 高峰期最多再临时建 20 个（超出就排队）
    pool_timeout=30,     # 借不到连接最多等 30s，超时抛 TimeoutError
    pool_recycle=1800,   # 连接用满 30 分钟强制回收重建（防止服务端/防火墙悄悄断开）
    pool_pre_ping=True,  # 借出前先 SELECT 1 探活，死了自动换新的
)
```

## 依赖注入

使用依赖的方式将重复执行的代码采用更简洁的形式加入函数执行中，使用逻辑同`Body`,但是传入的对象是类似函数的可调用对象（不止函数，类也可以），不需要加()

> 使用类时，fastapi会自动获取参数进行创建类
>
> 同时支持任意深度的嵌套定义的可调用对象

```python
from typing import Annotated
from fastapi import Depends, FastAPI

app = FastAPI()

async def common_parameters(q: str | None = None, skip: int = 0, limit: int = 100):
    return {"q": q, "skip": skip, "limit": limit}

@app.get("/items/")
async def read_items(commons: Annotated[dict, Depends(common_parameters)]):
    return commons

@app.get("/users/")
async def read_users(commons: Annotated[dict, Depends(common_parameters)]):
    return commons
```

当然不是所有的依赖都是路径操作函数需要的，装饰器	和应用同样可以设置依赖项

```python
async def verify_token(x_token: Annotated[str, Header()]):
    if x_token != "fake-super-secret-token":
        raise HTTPException(status_code=400, detail="X-Token header invalid")


async def verify_key(x_key: Annotated[str, Header()]):
    if x_key != "fake-super-secret-key":
        raise HTTPException(status_code=400, detail="X-Key header invalid")
    return x_key

app = FastAPI(dependencies=[Depends(verify_token), Depends(verify_key)])

# dependencies参数控制
@app.get("/items/", dependencies=[Depends(verify_token), Depends(verify_key)])
async def read_items():
    return [{"item": "Foo"}, {"item": "Bar"}]
```

`Depends`最常见的落地场景就是给每个请求注入独立的数据库Session：请求开始时创建，请求结束后自动关闭，一次HTTP请求 = 一个事务边界 = 一个Session，Session绝不跨请求共享

## Redis数据类型

### string

用于存储连续的字节数据(不局限于字符串数据，但是最大只能512MB），常被用于缓存操作。

> Redis中键都是字符串类型，所以使用时实际是字符串之间的映射，使用`SET`、`GET`设置或获取字符串，`SET`会覆盖已存储的键值；如果想要同时设置/获取多个键值可以使用`MSET`、`MGET`；如果想要设置新值同时获取旧值用`GETSET`;`SET`的nx/xx选项可以设置仅在该键不存在/已存在操作，ifeq只有和预期值一致才能继续处理，ifne撤销之前的检查操作，ifdeq和ifdne比较值的哈希摘要
>
> 此外string使用`INCR`是原子操作(不可分割、不可打断)

### Hash

采用字段-值对构建，字段数量没有限制只取决于内存(小型哈希值内存效率高)

> 构建/查询使用`HSET`、`HGET`；`HINCRBY`对单个处理。单个哈希字段可以制定TTL
>
> 常用于事件跟踪、欺诈检测、客户会话管理、活动会话跟踪
>
> 紧凑哈希通过一次性存储共享字段名，然后只保留字段值和少量引用占用内存更少，适用于稳定的多键共享的情况

### JSON

> 对内部数据没有要求，支持嵌套

### List

采用字符串值的链表结构，常用于实现栈和队列

> 链表相较于数据在增加数据上更加方便

### Set

用于跟踪独特项目、执行常见的集合运算、表示关系

# 实践过程中遇到的知识点(AI)

## execute / scalars / scalar 的区别

AsyncSession 执行查询有三个容易混淆的入口，返回的东西完全不同：

| API | 返回什么 | 典型用法 |
| --- | --- | --- |
| `await db.execute(stmt)` | Result（整行 Row） | 需要整行或多列时，配合 `.scalars()` / `.all()` |
| `await db.scalars(stmt)` | ScalarResult（结果集迭代器） | 拿 ORM 对象列表：`(await db.scalars(stmt)).all()`；取第一个用 `.first()` |
| `await db.scalar(stmt)` | 第一行第一列的值，没有则 `None` | exists 判断、count、按条件取单个对象（= scalars + first 的合体） |

最容易踩的坑：`db.scalars()` 的返回值是结果集，**永远不会是 None**，直接 `if result is None` 判空永远为 False，404 校验会静默失效。判空场景必须用 `db.scalar()`

另一个坑：`select(A.col1, A.col2)` 多列查询返回的是 Row 元组，而 `scalars()` 对多列只取每行**第一列**，其余列全部丢失。要拿完整 ORM 对象必须写 `select(Model)`，不要选列

where 条件必须引用真实列名（如 `Messages.conversation_id`），借用另一张表的列过滤会引入隐式 JOIN 笛卡尔积，结果"碰巧看起来对"但语义错误

## INSERT RETURNING：自增主键的回填机制

PostgreSQL 执行 INSERT 时带 `RETURNING messages.id`，数据库把生成的自增主键随结果返回，SQLAlchemy 驱动**当场回填到 Python 对象上**：

```python
db.add(obj)          # 此刻 obj.id == None
await db.commit()    # 内部隐式 flush，INSERT + RETURNING 执行，id 回填
print(obj.id)        # 数据库分配的真实主键，无需任何额外操作
```

`refresh()` 的语义是"丢弃对象内存属性，重新发 SELECT 从数据库加载最新值"，用途是获取最新/缺失的值（别的进程改了这行、`server_default` 生成值某些配置下需要显式拉取），**不是用来首次获取主键的**

`expire_on_commit=False` 时 commit 后属性不被标记过期，对象上的一切保持可用；默认 `True` 时 commit 后访问属性会触发惰性加载（多一次 SELECT），session 关闭后再访问会报 `DetachedInstanceError`

| 操作 | 发生了什么 | 对象状态 |
| --- | --- | --- |
| `db.add(obj)` | 只登记到 session，未发 SQL | id 还是 None |
| `await db.flush()` | INSERT + RETURNING 发出 | **id 已回填**，事务未提交、可回滚 |
| `await db.commit()` | flush + COMMIT | id 已回填；`expire_on_commit=False` 下属性保持可用 |
| `await db.refresh(obj)` | 再发一条 SELECT 重新加载 | 拿 id 场景下属于多余一击 |

记忆口诀：**id 不用 refresh 拿，flush/commit 的 RETURNING 就会送上门；refresh 是"重新拉取"，不是"首次获取"**

## flush 与 commit：事务边界的设计

`flush()` 把 SQL 发给数据库但事务未结束，其它会话读不到、可回滚；`commit()` = flush + 提交事务，改动持久化、不可回滚（commit 内部隐式包含一次 flush，不会发两遍 SQL）

Agent 后端的核心应用是**拆分事务边界**：模型调用可能持续数秒甚至更久，不应让数据库事务一直挂到模型返回。推荐策略：

1. 保存用户消息并 commit（同时拿到 user_message.id）
2. 调用大模型
3. 成功后保存 assistant 消息并 commit
4. 失败时用户消息已落库保留，客户端可重试、可排查

对比单次 commit 策略（flush 拿 id、最后统一 commit）：模型失败时整个事务回滚，用户消息跟着消失，丢失现场

## onupdate 是行级触发，不是关联级

ORM 的 `onupdate=func.now()` 只在**该行自身发生 UPDATE** 时触发。子表（messages）插入新行不会触碰父表（conversations）那一行，所以父表的 `update_at` 不会自动更新

需要手动让父表变脏：`conv.update_at = func.now()`，随下一次 commit 一起发出 UPDATE

另一个要点是**时钟来源统一**：`func.now()` 用数据库服务器时钟，`datetime.now()` 用应用服务器时钟。多台应用服务器部署时本地时钟可能不一致，数据库是唯一可信时钟源，两种写法不要在同一个项目里混用

## 查询排序的语义分层

同一个查询有多个消费方时，排序应该遵循数据语义而不是某个消费方的展示需求：

- 数据层（DB 查询）：按时间线正序 `order_by(id)`，id 单调递增，比 created_at 更稳（无同秒歧义）
- 展示层（查历史 API 想倒序展示"最新在前"）：在 API 层 reverse，不污染数据层语义
- 拼模型上下文：**必须正序**，倒序上下文等于让模型从最新往最老读对话，直接破坏语义

## Pydantic v2 与 ORM 对象的转换：from_attributes

Pydantic 默认不认 ORM 对象（它需要 dict 或显式的属性访问许可）。要让 `response_model` 直接接收 SQLAlchemy 对象列表：

```python
from pydantic import BaseModel, ConfigDict

class MessageOut(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)   # Pydantic v2 的 ORM 模式（v1 叫 orm_mode）
```

API 层声明 `response_model=list[MessageOut]`，直接 `return orm_objects` 即可。注意 response_model 的形状必须和返回值匹配（单对象 schema 配列表返回会 500）。响应 schema 里建议带上 id 和 created_at——纯 role+content 的历史记录缺少排序和时间信息，前端无法使用

## FastAPI 参数注解决定参数来源

FastAPI 靠**类型注解**识别参数从哪来，无注解的参数不会被当成路径参数，启动时就报错：

```python
from typing import Annotated
from fastapi import Query

@router.get('/conversations/{conversation_id}/messages')
async def query_messages(
    conversation_id: int,                                # 路径参数：有注解才识别
    query: Annotated[RequestQueryMessage, Query()],      # GET 用 query 参数
    db: AsyncSession = Depends(database.get_db),
):
```

工程惯例：**GET 请求用 query 参数，不用 GET body**。FastAPI 支持 GET body，但 curl、浏览器、网关对它的支持很差

## 异常穿透与分层

service 层抛出的 HTTPException 可以直接穿透到客户端（FastAPI 自动转状态码），API 层不需要再包一层 try/except。好处是异常策略集中在 service，API 层保持薄转发

写异常处理时两个要点：

1. **保留异常链**：`raise HTTPException(502, "...") from e`，否则原始错误的堆栈信息丢失，只知道失败不知道为什么失败；配合 `logger.exception()` 记完整堆栈
2. **收窄 except 范围**：`except Exception` 会吞掉范围内一切异常（包括别处抛的 404 被错转成 502，客户端看到"模型失败"的假象）。应捕获具体异常如 `except (OpenAIError, asyncio.TimeoutError)`

分层纯度：service 层抛 HTTPException 图简单可以接受，但更干净的做法是 service 抛自定义业务异常，API 层捕获转换——这样 service 被无 HTTP 上下文的场景（CLI、定时任务）复用时不受污染

## mock 与 force_fail 是两种测试意图

- **mock**：不花 API 额度、返回假回复，测**成功链路**（持久化、返回值、上下文拼接）
- **force_fail**：强制抛异常，测**失败分支**（用户消息是否保留、错误码是否正确）

参数命名和实现应与测试意图一一对应，一个 `use_mock=True` 却直接 raise 的实现混淆了两者，测不出真正的 mock 想验证的东西。失败分支测试的完整断言：抛异常后**再查一次数据库**，确认 user 消息已 commit 保留——这正是拆分事务边界要保护的语义

## Python 注解是定义时求值

函数注解在 `def` 执行的那一刻求值，注解里写了未 import 的名字，**import 模块时就抛 NameError**，不是运行到才报错——一个拼错的返回类型注解能让整个应用起不来

## 404 vs 403：不泄露资源存在性

校验"会话存在且属于当前用户"时，查不到统一返回 404，不区分"不存在"和"存在但不是你的"。原因：如果"不是你的"返回 403，攻击者遍历 id 就能通过 403（存在但拒绝）探测哪些 id 真实存在；统一 404 不泄露该信息。实现上用一条 select 同时校验两个条件即可，不需要先 get 再比对

## 保留字表名

PostgreSQL 中 `USER` 是内置函数/保留字，用它做表名任何原生 SQL 都要加双引号，工具链（psql 补全、迁移工具、日志）都可能出问题。"能跑"不等于"该用"，表名用复数 `users` 是工程惯例

## Redis 连接与认证

Redis URL 格式：`redis://:密码@主机:端口/库号`——冒号前是用户名（Redis 通常没有用户名所以留空），`redis-py` 的 `from_url()` 会自动解析密码，不需要再单独传 password 参数

`decode_responses=True`：协议层面的解码选择。不设它 `get()` 返回 bytes（`b'...'`）；设了返回 str。`json.loads` 能直接吃 bytes 所以技术上不设也能跑，但设 True 免去到处面对 bytes 的心智负担，调试输出也不会满屏转义。工程上推荐 True

Redis 也有连接池概念（`max_connections=20`），类比 PG 的 pool_size

## Redis 连接生命周期 ≠ DB Session

这是本周最重要的架构差异之一：

|          | DB Session                           | Redis 客户端                                          |
| -------- | ------------------------------------ | ----------------------------------------------------- |
| 生命周期 | 一次请求一个                         | 应用全局一个（内部是连接池）                          |
| 创建时机 | 每请求通过 Depends 创建+关闭         | 应用启动时创建（FastAPI lifespan），关闭时 `aclose()` |
| 为什么   | Session 绑定事务边界，事务不能跨请求 | 客户端是无状态的连接池管理者，复用才有意义            |

FastAPI lifespan 写法：启动阶段创建全局客户端，yield，关闭阶段释放。全局引用配合 `get_redis()` 依赖提供给 API 层

## Cache-Aside（旁路缓存）完整模式

```
读：先问 Redis（get key）
     ├─ 命中 → 直接返回（跳过 PG，快）
     └─ 未命中 → 查 PG（回源）→ 转 JSON-safe dict → set 回填（ex=TTL）→ 返回
写：写 PG → delete 对应缓存 key（失效）
```

缓存的生命周期：**回填一次 → 命中 N 次 → （TTL 到期 或 写入触发 delete）→ 失效 → 下一次读再回填**。N 可以很大——只要会话"安静"（无写入），所有查询都走 Redis

缓存收益取决于**读写比**：读多写少收益大；每读之前必有一次写的场景（如单人自问自答的聊天链路）收益接近零。缓存不是银弹

## 删除缓存 vs 更新缓存（为什么选删除）

**删除**：写 PG 后只执行 DEL（一条命令，不携带数据），新值等下一次读未命中时自然回源。

两个理由：

1. **时序安全**："更新缓存"需要在写路径里"查最新数据 → 覆盖 Redis"，计算和写入之间有缝隙，并发时另一个请求可能恰好改了 PG → 旧数据被盖进缓存，脏到 TTL 过期。而 DEL 不决定缓存里"是什么"，只决定"没有"，下一次读必然回源最新的库，脏数据窗口从机制上消除
2. **无效开销**：大多数写入对应的缓存值根本不会立刻被读（没人读的会话），更新策略每次写都重算+回写纯属浪费；删除成本≈0，把"要不要重新缓存"的决定推迟给下一次读（真有人读才付回填成本）

一句话：**删除把"保持新鲜"的责任转移给下一次读；更新让自己在写路径上承受所有时序风险**

## 缓存失效与 TTL 的权衡

| TTL  | 优点                       | 代价                      |
| ---- | -------------------------- | ------------------------- |
| 60s  | 新鲜，用户几乎看不到旧列表 | 命中率上不去，PG 减压少   |
| 300s | 命中率高，PG 减压多        | 最长可能看 5 分钟前的数据 |

聊天历史的特殊性：写入路径自己控制（新消息即 delete），"读到旧数据"窗口只出现在"别人给你发消息而你正在刷列表"——学习项目无此场景，300s 安全；生产 IM 窗口真实存在，需短 TTL + 写删双保险

## 缓存击穿

缓存过期的瞬间，N 个并发请求同时未命中、同时回源查 PG——热点 key 失效瞬间数据库被瞬间打满。

本周测试的正确姿势：并发前先单独 GET 一次"预热"（回填缓存），否则 10 个并发同时回源。生产解法：分布式锁 / singleflight（只放一个请求回源，其余等它回填），学习项目量级下接受击穿也可

## 缓存降级：加速器坏了车还得能开

核心原则：**PG 是真相源，缓存只是加速器；加速器故障绝不能让主业务失败**

CacheService 三个操作的统一降级策略（except RedisError + logger.exception）：

| 操作   | 失败时           | 理由                                                         |
| ------ | ---------------- | ------------------------------------------------------------ |
| get    | 返回 None        | 调用方走"未命中"路径回源 PG，天然降级                        |
| set    | 记日志什么都不做 | 这次不缓存而已，下次读再回填，无数据损坏                     |
| delete | 记日志什么都不做 | 旧缓存多活一个 TTL 可接受；对比抛异常会让"消息明明已存 PG"却给用户报错，因果错乱 |

`get` 返回 None 无法区分"真未命中"和"缓存挂了"——行为一致无需区分，但缓存挂了应触发告警、未命中只是正常指标，这个区分靠日志完成

## 缓存序列化边界：谁认识业务对象

CacheService 是通用组件，只管 json.dumps/loads 纯 dict，**不认识 Messages/created_at 等业务概念**。ORM 对象 → JSON-safe dict 的转换（datetime 用 `.isoformat()`）放业务侧（utils），转换后缓存全量字段（id/role/content/created_at）——缓存要能替代那条 PG 查询的全部输出，只存子集（role/content）会让命中路径缺字段还得再查库

两条路径（命中/未命中）返回类型必须一致（都返回 list[dict]），否则下游按二元组解包时会把列表拆开，"命中时拿到单个 dict"就是这么来的

## f-string 里的内置函数名陷阱

`f"/conversations/{id}/messages"`——变量名拼错成内置函数 `id` 时不报错（id 恰好是存在的名字），f-string 把函数对象转成字符串塞进 URL，请求必然 422。排查技巧：把 URL 先 print 出来肉眼看。HTTP 测试脚本的参数：POST 走 `json={...}`，GET 的 query 参数用 `params={...}`
