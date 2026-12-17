def add(a: float, b: float):
    """加法运算，将两数相加"""
    return a + b


def sub(a: float, b: float):
    """减法运算，计算a - b"""
    return a - b


def mul(a: float, b: float):
    """乘法运算，计算两数乘积"""
    return a * b


def div(a: float, b: float):
    """除法运算，计算a 除以 b"""
    if b == 0:
        raise ValueError("除数不能为0")
    return a / b


def calculator(operation: str, a: float, b: float):
    way = {
        "add": add,
        'sub': sub,
        'mul': mul,
        'div': div,
    }
    if operation not in way:
        raise ValueError(f"不支持的运算: {operation}")
    return way[operation](a, b)
