from config import llm
from langchain_core.messages import HumanMessage
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition
from tool import calculator

tool =[calculator]
llm_with_tools = llm.bind_tools(tool)


def chatbot(state: MessagesState):
    response = llm_with_tools.invoke(state["messages"])
    # 因为默认使用的是+ 追加需要两个变量都是list才能追加
    return {"messages": [response]}


builder = StateGraph(MessagesState)
builder.add_node("chatbot", chatbot)
builder.add_node("tools", ToolNode(tool))
# 连线:START→chatbot;add_conditional_edges("chatbot", tools_condition);tools→chatbot 回边
builder.add_edge(START, 'chatbot')
builder.add_conditional_edges('chatbot',
                              tools_condition,
                              {
                                    "tools": 'tools',
                                    '__end__': '__end__'
                              })
builder.add_edge('tools', 'chatbot')
# compile;invoke({"messages": [HumanMessage("123+456")]})
agent = builder.compile()
# response = agent.invoke({"messages": [HumanMessage("我是小明")]})
# print(response)
# messages = response['messages'] + [HumanMessage("我是谁")]
#
# response = agent.invoke({"messages": messages})
# print(response)
# response = agent.invoke({"messages": [HumanMessage("100 x 200")]})
# print(response)
# response = agent.invoke({"messages": [HumanMessage("先计算100+ 200, 再乘3")]})
# print(response)
response = agent.invoke({"messages": [HumanMessage("使用字符串工具str_count把 'abc' 和 'def' 相加")]})
print(response)