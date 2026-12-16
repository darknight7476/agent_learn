import os
from dotenv import load_dotenv

from openai import OpenAI

load_dotenv()


def calculator(a: str, b: str):
    """
        计算两数相加
    """
    return float(a) + float(b)


client = OpenAI(
    api_key=os.getenv('DEEPSEEK_API_KEY'),
    base_url=os.getenv("DEEPSEEK_URL")
)

tool = [
    {
        'type': 'function',
        'function': {
            'name': 'calculator',
            'description': '执行两个数字的加法',
            'parameters': {
                'type': 'object',
                'properties': {
                    "a": {
                        'type': 'string',
                        'description': '左加数'
                    },
                    'b': {
                        'type': 'string',
                        'description': '右加数'
                    }
                },
                'required': ['a', 'b'],
            }
        }
    }
]


def send_messages(message):
    response = client.chat.completions.create(
        model='deepseek-flash',
        messages=message,
        tools=tool,
        extra_body={"thinking": {"type": "disabled"}},
    )
    return response.choices[0].message


message = [
    {'role': 'user', 'content': '调用加法工具计算200+100的结果'}
]

response = send_messages(message)
print(type(response))
print(response)
tool_call = response.tool_calls[0]
# message.append(response)

message.append({'role': 'tools', 'tool_call_id': tool_call.id, 'content': '300'})
final_response = send_messages(message)
print(final_response)
message.append({'role': 'assistant', 'content': str(response)})

print(send_messages(message))