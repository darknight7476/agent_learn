from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest

from app.retrieval.retriever import Retriever


def test_empty_query_raises():
    # 每个测试函数自己 new 一套替身，互不污染，不用 fixture 更直观
    encoder = MagicMock()
    store = MagicMock()
    retriever = Retriever(encoder, store)

    with pytest.raises(ValueError):
        retriever.retrieve(query="   ")

    # 断言 encoder.encode_query 没被调用、store.search 也没被调用（裸写两行，别加 assert 前缀）
    encoder.encode_query.assert_not_called()
    store.search.assert_not_called()


def test_retrieve_formats_hits():
    encoder = MagicMock()
    store = MagicMock()
    retriever = Retriever(encoder, store)

    # 配置假 encoder：被调时返回 (512,) 一维 numpy 数组
    encoder.encode_query.return_value = np.array([0.1] * 512)

    # 配置假 store：被调时返回两条带 .payload 和 .score 的假命中对象
    store.search.return_value = [
        SimpleNamespace(
            id='1',
            payload={"text": "Python 是一种编程语言", "source": "python.pdf", "page": 3},
            score=0.86,
        ),
        SimpleNamespace(
            id='2',
            payload={"text": "后端开发常用 Python", "source": "web.pdf", "page": 7},
            score=0.72,
        ),
    ]

    # 调被测方法
    results = retriever.retrieve(query="Python 有什么用途？", top_k=2)

    assert len(results) == 2
    assert results[0].content == "Python 是一种编程语言"
    assert results[0].metadata == {"source": "python.pdf", "page": 3}
    assert results[1].metadata['page'] == 7
    encoder.encode_query.assert_called_once_with("Python 有什么用途？")
    assert len(store.search.call_args.args[0]) == 512
