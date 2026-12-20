from app.agent.graph import build_task_graph
from langgraph.types import Command
from langgraph.checkpoint.memory import InMemorySaver

agent = build_task_graph(InMemorySaver())
config = {"configurable": {"thread_id": '1'}}
response = agent.invoke(
    {
        "user_id": "user_001",
        "task": "生成项目分析报告",
        "plan": "",
        "approved": None,
        "task_status": "pending",
        "task_result": "",
    },
    config=config,
)
print("中断信息：")
print(response['__interrupt__'])
result = agent.invoke(
    Command(
        resume={
            'approved': True
        }
    ),
    config
)
print("恢复执行结果：")
print(result)
config = {"configurable": {"thread_id": '2'}}

response = agent.invoke(
    {
        "user_id": "user_001",
        "task": "生成项目分析报告",
        "plan": "",
        "approved": None,
        "task_status": "pending",
        "task_result": "",
    },
    config=config,
)
print("中断信息：")
print(response['__interrupt__'])
result = agent.invoke(
    Command(
        resume={
            'approved': False
        }
    ),
    config
)
print("执行结果：")
print(result)