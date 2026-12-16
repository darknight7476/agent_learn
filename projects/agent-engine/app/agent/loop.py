import json
from app.agent.state import AgentState


class AgentLoop:
    def __init__(self, llm, executor, max_steps=5):
        self.llm = llm
        self.executor = executor
        self.max_steps = max_steps

    def run(self, user_input, tool_schema):
        # 新建 State(每次 run 一份,不跨运行复用)
        state = AgentState(user_input=user_input, tools=tool_schema)
        # for 循环 max_steps 次:
        #   1. state.next_step()
        #   2. message = llm.chat(state.messages, tools=state.tools)   # 每轮都带!
        #   3. if 没有 tool_calls: return message          ← 模型决定的正常退出
        #   4. state.append_message(message)
        #   5. 遍历每个 tool_call:json.loads 参数 → executor.execute → record_tool_call → append tool 消息
        # 循环耗尽(正常结束都没 return):
        #   兜底 = 再调一次 llm.chat(messages, 不带 tools)   ← 你 Day 4 的语义,用对地方了
        #   return 兜底结果
        for _ in range(self.max_steps):
            state.next_step()
            message = self.llm.chat(state.messages, tools=state.tools)
            if message.tool_calls:
                state.append_message(message)
                for tool_call in message.tool_calls:
                    tool_name = tool_call.function.name
                    tool_id = tool_call.id
                    args = tool_call.function.arguments
                    try:
                        args = json.loads(args)
                        result = json.dumps(
                            self.executor.execute(
                                tool_name=tool_name,
                                arguments=args,
                            ), ensure_ascii=False
                        )
                    except Exception as e:
                        result = json.dumps(
                            {
                                'success': False,
                                'error': f'{type(e).__name__}: {e}'
                            }
                        )
                    state.record_tool_call(
                        name=tool_name,
                        args=args,
                        result=result,
                    )
                    state.append_message(
                        {
                            'role': 'tool',
                            'tool_call_id': tool_id,
                            'content': result,
                        }
                    )
            else:
                return message

        response = self.llm.chat(state.messages)
        return response
