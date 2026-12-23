import logging
import trafilatura

web_content = {}
logger = logging.getLogger(__name__)

def extract_webpage(url: str) -> str | None:
    # 同 URL 已缓存 → 直接返回（缓存存 None 也算"已提取过"，别重复打网络）
    try:
        if url in web_content:
            return web_content[url]
        # trafilatura.fetch_url(url) 拿 HTML；返回 None/空 → 返回 None
        html = trafilatura.fetch_url(url)
        if not html:
            web_content[url] = None
            return None

    # trafilatura.extract(html) 拿正文；无正文 → None
        result = trafilatura.extract(html)
        if not result:
            web_content[url] = None
            return None
        # 截断到上限（比如 5000 字符，写进注释）；异常也要兜住返回 None
        result = result[:5000]
        web_content[url] = result
        return result
    except Exception:
        logger.exception("extract failed url=%s", url)
        return None
