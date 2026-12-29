import pathlib

import pymupdf


def parse_pdf(file_path: str) -> list[dict]:
    """PDF → [{"page": 1, "text": "原始页文本"}, ...]
    只负责按页取原文，不做任何清洗,空白页保留
    """
    # 打开文档（用 pymupdf，不用历史名 fitz）
    res = []
    try:
        with pymupdf.open(file_path) as doc:
        # 遍历每页取 get_text()；metadata 里页码 = page.number + 1（想清楚为什么 +1）
            for page in doc:
                res.append({
                    'page': page.number + 1,
                    'text': page.get_text(),
                    'source': pathlib.Path(file_path).name,
                })
    except Exception as e:
        # 文件不存在/不是合法 PDF 时，抛出带信息的异常而不是让库的原始报错裸奔
        raise ValueError(f"{file_path}文件不存在/不是合法PDF") from e
    return res