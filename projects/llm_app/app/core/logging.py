"""
统一日志配置
"""

import logging


def setup_logging(level: str = "INFO"):
    handler = logging.StreamHandler()  # 输出 stdout,容器靠它收集
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    root = logging.getLogger()
    if not root.handlers:  # 防重复:重复调用会叠加多个 handler,日志打两遍
        root.addHandler(handler)
    root.setLevel(
        getattr(logging, level.upper(), logging.INFO)
    )  # 字符串→级别常量,非法值兜底
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        lg = logging.getLogger(name)
        lg.handlers = []
        lg.propagate = True


def get_logger(name: str = "app"):
    return logging.getLogger(name)
