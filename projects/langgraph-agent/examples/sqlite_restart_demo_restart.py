from app.agent.graph import build_task_graph
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

with SqliteSaver.from_conn_string("../data/checkpoints.db") as checkpoints:
    agent = build_task_graph(checkpointer=checkpoints)
    config = {"configurable": {"thread_id": '1'}}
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
    config = {"configurable": {"thread_id": '2'}}
    result = agent.invoke(
        Command(
            resume={
                'approved': True
            }
        ),
        config
    )
    print("执行结果：")
    print(result)
