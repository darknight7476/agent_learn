import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


class LLMClient:
    def __init__(self):
        # 从环境变量读三个配置(KEY/BASE_URL/MODEL),从 .env 加载
        self.client = OpenAI(
            api_key= os.getenv("DEEPSEEK_API_KEY"),
            base_url= os.getenv("DEEPSEEK_URL"),
        )
        self.model = os.getenv('DEEPSEEK_MODEL')

    def chat(self, messages, tools=None):
        #  组装 kwargs(model/messages 必带;tools 有才带,并加 tool_choice="auto")
        kwargs = {
            'model': self.model,
            'messages': messages,
        }
        if tools:
            kwargs['tools'] = tools
            kwargs['tool_choice'] = 'auto'
        #  调 client.chat.completions.create(**kwargs)
        response = self.client.chat.completions.create(
            **kwargs
        )
        #  只返回 response.choices[0].message —— 一个 message 对象,别的不要
        return response.choices[0].message