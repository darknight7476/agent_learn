import json
from app.core.llm import LLMClient
from app.tools.registry import ToolRegistry
from app.tools.executor import ToolExecutor


class Agent:
    def __init__(self, registry: ToolRegistry, executor: ToolExecutor, client: LLMClient):
        self.registry = registry
        self.executor = executor
        self.client = client

    def llm_with_tool(self, message):
        messages = [message]
        tools = self.registry.get_tool_schemas()
        response = self.client.chat(messages=messages, tools=tools)
        if response.tool_calls:
            messages.append(response)
            for tool_call in response.tool_calls:
                arg = json.loads(tool_call.function.arguments)
                tool_result = self.executor.execute(tool_call.function.name, arg)
                if tool_result['success']:
                    messages.append({'role': 'tool', 'tool_call_id': tool_call.id, 'content': json.dumps(tool_result, ensure_ascii=False)})
                else:
                    messages.append({'role': 'tool', 'tool_call_id': tool_call.id, 'content': json.dumps(tool_result, ensure_ascii=False)})
        return self.client.chat(messages=messages)
