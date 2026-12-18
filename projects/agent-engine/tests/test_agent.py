import json

from openai.types.chat import ChatCompletionMessage
from openai.types.chat.chat_completion_message_tool_call import (
    ChatCompletionMessageFunctionToolCall,
    Function,
)

from app.agent.agent import Agent


class MockLLM:
    def __init__(self, scripted):
        self.scripted = list(scripted)
        self.calls = []

    def chat(self, messages, tools=None):
        # 记录 (messages, tools) 快照
        self.calls.append((messages, tools))
        # 按顺序弹出预录制回复
        return self.scripted.pop(0)


def make_final(message):
    return ChatCompletionMessage(
        role="assistant",
        content=message,
    )


def make_tool_call(name, args_json, call_id):
    # 用真 SDK 类型而不是 SimpleNamespace——保真,字段拼错立刻炸
    return ChatCompletionMessage(
        role="assistant",
        content="",
        tool_calls=[
            ChatCompletionMessageFunctionToolCall(
                id=call_id,
                type="function",
                function=Function(name=name, arguments=json.dumps(args_json)),
            )
        ],
    )


def make_agent(scripted, max_steps=5):
    agent = Agent(llm=MockLLM(scripted), max_steps=max_steps)
    return agent, agent.loop.llm


def test_no_tool_call():
    # 预制一条普通 assistant 消息(content="你好",无 tool_calls)
    agent, mock = make_agent(
        [
            make_final("你好"),
        ]
    )
    agent.run("你好")
    assert len(mock.calls) == 1


def test_single_tool_call():
    # 剧本:第 1 轮模型要调 add(100,200),第 2 轮给出最终回答
    first_reply = make_tool_call(
        "calculator", {"operation": "add", "a": 100, "b": 200}, "call_1"
    )
    agent, mock = make_agent(
        [
            first_reply,
            make_final("100 + 200 = 300"),
        ]
    )

    result = agent.run("计算 100 + 200")

    # --- 断言 1:最终回答(行为) ---
    assert result.content == "100 + 200 = 300"

    # --- 断言 2:LLM 恰好被调 2 次(轮次) ---
    assert len(mock.calls) == 2

    # --- 断言 3:第二轮消息历史是完整的(消息传递机制) ---
    # 取 mock.calls[1] 的 messages,验证它包含:
    assert mock.calls[1][0][2]["role"] == "tool"
    assert mock.calls[1][0][2]["tool_call_id"] == "call_1"
    assert mock.calls[1][0][1] is first_reply
    assert mock.calls[1][0][1].tool_calls[0].id == "call_1"
    # --- 断言 4:第二轮仍然带着工具菜单 ---
    assert mock.calls[1][1] is not None


def test_multi_round():
    # 预制三条:[add(100,200)], [mul(300,3)], [final "900"]
    agent, mock = make_agent(
        [
            make_tool_call(
                "calculator", {"operation": "add", "a": 100, "b": 200}, "call_1"
            ),
            make_tool_call(
                "calculator", {"operation": "mul", "a": 300, "b": 3}, "call_2"
            ),
            make_final("(100 + 200) *3 = 900"),
        ]
    )
    result = agent.run("计算(100 + 200) *3")
    assert "900" in result.content
    assert len(mock.calls) == 3
    assert mock.calls[2][0][2]["role"] == "tool"
    assert mock.calls[2][0][2]["tool_call_id"] == "call_1"
    assert mock.calls[2][0][4]["role"] == "tool"
    assert mock.calls[2][0][4]["tool_call_id"] == "call_2"


def test_max_steps_exhausted():
    # max_steps=2 的 agent,预制两条 tool_call + 一条兜底 final
    agent, mock = make_agent(
        [
            make_tool_call(
                "calculator", {"operation": "add", "a": 100, "b": 200}, "call_1"
            ),
            make_tool_call(
                "calculator", {"operation": "mul", "a": 300, "b": 3}, "call_2"
            ),
            make_final("(100 + 200) *3 = 900"),
        ],
        max_steps=2,
    )
    result = agent.run("计算(100 + 200) *3")
    assert result.content == "(100 + 200) *3 = 900"
    assert len(mock.calls) == 3
    assert mock.calls[2][1] is None
    assert mock.calls[2][0][2]["role"] == "tool"
    assert mock.calls[2][0][2]["tool_call_id"] == "call_1"
