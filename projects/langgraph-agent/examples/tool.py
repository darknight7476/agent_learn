from langchain_core.tools import tool


# @tool 装饰 calculator(a: int, b: int) -> int,docstring 写"计算两个整数的和"
@tool
def calculator(a: int, b: int) -> int:
    """计算两个整数的和"""
    return a + b
