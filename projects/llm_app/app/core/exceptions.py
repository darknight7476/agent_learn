"""
业务异常定义——service 层抛这些，API 层翻译
"""


class ModelCallError(Exception):
    """模型调用失败（网络/超时/上游 5xx）——service 层抛出,API 层翻译成 502"""

    def __init__(self, message: str, cause: Exception | None = None):
        super().__init__(message)
        self.cause = cause  # 保留原始异常,API 层记日志用(别把堆栈泄给客户端)


class CacheError(Exception):
    """缓存操作失败（Redis 不可用等）——降级用，不应中断聊天"""

    ...
