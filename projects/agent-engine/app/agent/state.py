class AgentState:
    def __init__(self, user_input, tools):
        # messages 初始为 [user 消息]; tools 存菜单快照
        # current_step = 0; tool_calls_history = []
        self.messages = [
            {
                "role": "user",
                "content": user_input,
            }
        ]
        self.tools = tools
        self.current_step = 0
        self.tool_calls_history = []

    def append_message(self, message):
        # 统一追加入口(assistant 对象/tool 消息都走这里),方便将来加日志
        self.messages.append(message)

    def record_tool_call(self, name, args, result):
        # 工具调用记录(name/参数/结果/轮次)
        self.tool_calls_history.append(
            {
                "name": name,
                "args": args,
                "result": result,
                "step": self.current_step,
            }
        )

    def next_step(self):
        self.current_step += 1
