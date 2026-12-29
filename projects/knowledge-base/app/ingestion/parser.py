from pathlib import Path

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
                    'source': Path(file_path).name,
                })
    except Exception as e:
        # 文件不存在/不是合法 PDF 时，抛出带信息的异常而不是让库的原始报错裸奔
        raise ValueError(f"{file_path}文件不存在/不是合法PDF") from e
    return res


def parse_text_file(file_path: str) -> list[dict]:
    """读取 .md/.txt → [{'page': 1, 'text': ..., 'source': 文件名}]。
    page=1 为占位（纯文本无物理页）。必须显式指定编码，不能用 Windows 默认 GBK。
    """
    # 用 Path(file_path).read_text(encoding="utf-8-sig") 读取
    # （utf-8-sig 能同时兼容带 BOM 的 Windows 保存文件和普通 UTF-8；不能用默认编码！）
    res = []
    try:
        text = Path(file_path).read_text(encoding='utf-8-sig')
        res.append({
            "page": 1,
            "text": text,
            "source": Path(file_path).name
        })
    # 异常处理照 parse_pdf 的写法：except Exception as e: raise ValueError(f"...{file_path}...") from e
    except Exception as e:
        # 文件不存在时，抛出带信息的异常而不是让库的原始报错裸奔
        raise ValueError(f"{file_path}文件不存在") from e
    return res



def parse_file(file_path: str) -> list[dict]:
    """按后缀分发解析：.pdf → parse_pdf；.md/.markdown/.txt/ .mdx → parse_text_file；其它抛 ValueError。"""
    # suffix = Path(file_path).suffix.lower()（.lower() 兼容 .PDF/.MD）
    suffix = Path(file_path).suffix.lower()
    # 按分支返回；不支持的 suffix 抛 ValueError(f"不支持的格式: {suffix} ...")
    if suffix in ['.pdf']:
        res = parse_pdf(file_path)
    elif suffix in ['.md', '.markdown', '.txt', '.mdx']:
        res = parse_text_file(file_path)
    else:
        raise ValueError(f"不支持的格式：{suffix}")
    return res

