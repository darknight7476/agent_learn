import re

import pytest

from app.ingestion.cleaner import clean_text
from app.ingestion.parser import parse_file


def test_parse_markdown_utf8(tmp_path):
    f = tmp_path / "demo.md"
    f.write_text("# 标题一\n\n这是中文内容。\n- 列表1\n- 列表2", encoding="utf-8")
    pages = parse_file(str(f))
    # 断言 len(pages) == 1、pages[0]["page"] == 1、pages[0]["source"] == "demo.md"、内容含中文
    assert len(pages) == 1
    assert pages[0]['page'] == 1
    assert pages[0]['source'] == 'demo.md'
    assert len(re.findall(r"[\u4e00-\u9fff\u3000-\u303f\uff00-\uffef]", pages[0]['text'])) != 0


def test_parse_file_unsupported(tmp_path):
    f = tmp_path / "bad.rst"
    f.write_text("hello", encoding="utf-8")
    # 用 with pytest.raises(ValueError): 断言 parse_file(str(f)) 抛错
    with pytest.raises(ValueError):
        parse_file(str(f))


def test_clean_markdown_preserves_newlines():
    # 调 clean_text("# 标题\n\n- A\n- B", merge_lines=False)，断言结果里保留 "\n- A" 和 "\n- B"（没把列表焊死）
    res = clean_text("# 标题\n\n- A\n- B", merge_line=False)
    assert "\n- A" in res
    assert "\n- B" in res
