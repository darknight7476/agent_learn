from pathlib import Path

SEARCH_ROOT = Path(__file__).resolve().parents[2]  # 项目根,代码钉死,不从模型来
EXCLUDE_DIRS = {".git", "__pycache__", ".venv", ".pytest_cache"}
_exclude = {d.casefold() for d in EXCLUDE_DIRS}
MAX_RESULTS = 20


def search_files(keyword: str):
    matches: list[str] = []
    #  大小写不敏感匹配
    need = keyword.strip().casefold()
    total = 0
    #  keyword 为空 → 抛 ValueError("关键词不能为空")(由 Executor 转成错误 Observation)
    if not need:
        raise ValueError("关键词不能为空")
    #  SEARCH_ROOT.rglob("*.py") 遍历——只搜 .py,.env 天然不在范围内
    for path in SEARCH_ROOT.rglob("*.py"):
        #  路径任一部分在 EXCLUDE_DIRS 里 → skip
        if _is_exclude(path):
            continue
        try:
            content = path.read_text(encoding="utf-8")
            if need in content.casefold():
                #  结果只收集相对路径字符串;超过 MAX_RESULTS 截断
                total += 1
                if len(matches) < MAX_RESULTS:
                    matches.append(path.relative_to(SEARCH_ROOT).as_posix())

        # 读文件 OSError/UnicodeError → skip
        except (OSError, UnicodeError):
            continue
    #  返回 {"matches": [...], "total": N}
    return {
        "matches": matches,
        "total": total,
        "truncated": total > len(matches),
    }


def _is_exclude(path: Path):
    """路径任一部分（大小写不敏感）命中 EXCLUDE_DIRS。"""
    return any(part.casefold() in _exclude for part in path.parts)
