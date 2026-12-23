import json
from pathlib import Path
import pytest
from app.tools.search import search_web
from app.tools.extract import extract_webpage
from app.tools.summarize import summarize_document
from urllib.parse import urlparse


def canonical_key(url: str) -> str:
    p = urlparse(url)
    host = p.netloc.lower().removeprefix("m.")
    return f"{host}{p.path}".rstrip("/")

@pytest.mark.integration
def test_day4_pipeline():
    question = "什么是 Agent Memory？当前有哪些主流实现方式？"
    results = search_web(question, max_results=5)
    # 遍历 results 的 url，extract_webpage(url)，收集正文非空的（去重 + 去空）
    result = {
        'question': question,
        'results': []
    }
    for res in results:
        if not res.get('url'):
            continue
        if any(canonical_key(t['url']) == canonical_key(res['url']) for t in result['results']):
            continue
        tmp = extract_webpage(res['url'])
        if not tmp:  # None 或空串都跳过
            continue
        if len(tmp) < 200:
            continue
        result['results'].append({
            'url': res['url'],
            'title': res['title'],
            'content': tmp,
        })
    # 断言至少 3 个页面提取成功、每个正文长度 > 0
    assert len(result['results']) >= 3
    assert all(len(res['content']) > 200 for res in result['results'])
    # 每个页面 summarize_document(question, 正文)，断言每条总结非空
    for res in result['results']:
        tmp = summarize_document(question, res['content'])
        assert tmp.strip()
        res.pop('content')
        res['summary'] = tmp

    # 把 question、每条 {url, title, summary} 存到 outputs/day4_agent_memory.json
    out = Path(__file__).resolve().parents[1] / "outputs" / "day4_agent_memory.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding='utf-8'
    )
    assert out.exists()
    assert len(result["results"]) >= 3
    assert all(len(res['url']) > 0 for res in result["results"])
