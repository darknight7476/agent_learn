from collections import Counter

from langchain_core.tools import tool


# @tool 装饰 calculator(a: int, b: int)
#   -> int,docstring 写"计算两个整数的和"
@tool
def calculator(a: int, b: int) -> int:
    """计算两个整数的和"""
    return a + b


@tool
def str_count(a: str) -> dict:
    """统计字符串中每个字符出现的次数，返回 {字符: 次数}"""
    return Counter(a)


tools = [calculator, str_count]
