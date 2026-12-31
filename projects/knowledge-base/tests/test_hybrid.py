from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.retrieval.hybrid import HybridRetriever


def test_retrieve_formats_hits():
    dense = MagicMock()
    sparse = MagicMock()
    retriever = HybridRetriever(dense, sparse)

    dense.retrieve.return_value  = [
        SimpleNamespace(
            id='1',
            metadata={"text": "Python 是一种编程语言", "source": "python.pdf", "page": 3},
            score=0.86,
        ),
        SimpleNamespace(
            id='2',
            metadata={"text": "后端开发常用 PHP", "source": "web.pdf", "page": 7},
            score=0.52,
        ),
        SimpleNamespace(
            id='3',
            metadata={"text": "后端开发常用 C++", "source": "web.pdf", "page": 7},
            score=0.6,
        ),

    ]

    sparse.retrieve.return_value = [
        SimpleNamespace(
            id='1',
            metadata={"text": "Python 是一种编程语言", "source": "python.pdf", "page": 3},
            score=0.16,
        ),
        SimpleNamespace(
            id='2',
            metadata={"text": "后端开发常用 PHP", "source": "web.pdf", "page": 7},
            score=0.72,
        ),
        SimpleNamespace(
            id='4',
            metadata={"text": "后端开发常用 C#", "source": "web.pdf", "page": 7},
            score=0.52,
        ),
    ]

    # 调被测方法
    results = retriever.retrieve(query="Python 有什么用途？", top_k=10)
    assert results[0].id == '1'
    assert results[1].id == '2'
    assert results[2].id == '3'
    assert results[3].id == '4'

