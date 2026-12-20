from app.agent.graph import build_task_graph
from langgraph.checkpoint.sqlite import SqliteSaver


with SqliteSaver.from_conn_string("../data/checkpoints.db") as checkpoints:
    agent = build_task_graph(checkpointer=checkpoints)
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
