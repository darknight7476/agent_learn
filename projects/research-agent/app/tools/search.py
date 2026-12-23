import logging
from tavily.errors import ForbiddenError, TimeoutError
from app.config.settings import setting
from tavily import TavilyClient, BadRequestError, InvalidAPIKeyError, UsageLimitExceededError

logger = logging.getLogger(__name__)


def search_web(query: str, max_results: int = 5) -> list[dict]:
    # 校验 query 非空、max_results 夹在 1..5（或你的上限）
    if not query.strip():
        raise ValueError("查询内容不能为空")
    if max_results < 1 or max_results > 5:
        raise ValueError(f"max_results:{max_results}超出限制")
    # setting.TAVILY_API_KEY 为空 → 抛/报清楚
    if not setting.TAVILY_API_KEY:
        raise ValueError("不存在TAVILY_API_KEY")
    # TavilyClient.search(query=..., max_results=..., search_depth="basic")
    try:
        tavily_client = TavilyClient(api_key=setting.TAVILY_API_KEY)
        result = tavily_client.search(query=query, max_results=max_results, search_depth='basic')
        # 归一化成 [{"title","url","content"}]，缺字段给空串；**捕获异常**，失败返回 [] 并记日志
        items = result.get("results", [])
        logger.info("query=%s results=%d", query, len(items))
        return [
            {
                'title': res.get('title') or '',
                'url': res.get('url') or '',
                'content': res.get('content') or '',
            }
            for res in items
        ]
    except (BadRequestError, InvalidAPIKeyError, UsageLimitExceededError, ForbiddenError, TimeoutError):
        logger.exception("search failed query=%s", query)
        return []
