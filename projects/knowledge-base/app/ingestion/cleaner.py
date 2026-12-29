import re

from app.logging import get_logger

logger = get_logger(__name__)


def clean_text(text: str, merge_line: bool = True) -> str:
    """单页文本清洗。"""
    # 统一换行：\r\n、\r → \n
    text = text.replace("\r\n", "\n")
    logger.debug(f"统一换行后：{text}")
    text = text.replace("\r", "\n")
    logger.debug(f"统一后：{text}")
    # 去控制字符（\t 等；注意保留 \n！）
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    logger.debug(f"去控制字符后：{text}")
    # 连续换行（2+）先规整成一个段落分隔符（如 "\n\n"）
    if merge_line:
        text = re.sub(r"\n{2,}", "\x01", text)
        logger.debug(f"规整段落分隔符后：{text}")
        # 段内折行：单个换行——中文直接拼接、英文换成空格
        if len(re.findall(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]", text)) > len(
                re.sub(r"[\s\x01]", "", text)) * 0.8:
            text = text.replace('\n', '')
        else:
            text = text.replace('\n', ' ')
        logger.debug(f"段内折行后：{text}")
        text = re.sub(r"\x01", "\n\n", text)
        logger.debug(f"恢复哨兵后：{text}")
    else:
        text = re.sub(r"\n{3,}", "\n\n", text)
        text = clean_markup(text)
    # 多空格压成一个；strip；全空返回 ""
    text = text.replace('\t', ' ')
    text = re.sub(r"[ ]{2,}", " ", text).strip()
    if not text:
        return ""
    return text


def clean_markup(text: str) -> str:
    text = re.sub(re.compile(r"\{\*.*?\*\}(?:\r?\n[^\S\r\n]*\r?\n)*", re.DOTALL, ), '', text)
    text = re.sub(re.compile(r"\A---\n.*?\n---\s*", re.DOTALL, ), '', text)
    text = re.sub(r"</?(?:Note|Tip|Info|Warning|CardGroup|Card|CodeGroup|Tabs|Tab|Frame)\b[^>]*>", '', text)
    text = re.sub(re.compile(r"\{/\*.*?\*/\}", re.DOTALL, ), '', text)
    return text
