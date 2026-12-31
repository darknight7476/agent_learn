from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np

from examples.exam_week8_retriever import TopKFilterRetriever


def test_retriever():
    encoder = MagicMock()
    store = MagicMock()
    retriever = TopKFilterRetriever(encoder, store)
    encoder.encode_query.return_value = np.array([0.1] * 512)

    store.search.return_value = [
        SimpleNamespace(
            payload={"text": "Python 是一种编程语言", "source": "c++.pdf", "page": 3},
            score=0.13,
        ),
        SimpleNamespace(
            payload={"text": "Python比java强", "source": "java.pdf", "page": 3},
            score=0.23,
        ),
        SimpleNamespace(
            payload={"text": "Python 是一种编程语言", "source": "python.pdf", "page": 3},
            score=0.86,
        ),
        SimpleNamespace(
            payload={"text": "Python不如ruff", "source": "python.pdf", "page": 3},
            score=0.66,
        ),
        SimpleNamespace(
            payload={"text": "Python很强", "source": "python.pdf", "page": 3},
            score=0.78,
        ),
        SimpleNamespace(
            payload={"text": "Python速度太慢", "source": "python.pdf", "page": 3},
            score=0.88,
        ),
        SimpleNamespace(
            payload={"text": "Python是大语言模型常用的语言", "source": "usage.pdf", "page": 3},
            score=0.96,
        ),
        SimpleNamespace(
            payload={"text": "Python 是一种编程语言", "source": "C#.pdf", "page": 3},
            score=0.65,
        ),
    ]
    results = retriever.search(query="Python 有什么用途？", top_k=4)
    encoder.encode_query.assert_called_once_with("Python 有什么用途？")
    assert all(result['score'] > 0.55 for result in results)
    assert sum(result['source'] == 'python.pdf' for result in results) <= 2
    assert len(results) == 4
    assert all(results[i-1]['score'] >= results[i]['score'] for i in range(1,len(results)))


def test_low_score_retriever():
    encoder = MagicMock()
    store = MagicMock()
    retriever = TopKFilterRetriever(encoder, store)
    encoder.encode_query.return_value = np.array([0.1] * 512)

    store.search.return_value = [
        SimpleNamespace(
            payload={"text": "Python 是一种编程语言", "source": "c++.pdf", "page": 3},
            score=0.13,
        ),
        SimpleNamespace(
            payload={"text": "Python比java强", "source": "java.pdf", "page": 3},
            score=0.23,
        ),
        SimpleNamespace(
            payload={"text": "Python 是一种编程语言", "source": "python.pdf", "page": 3},
            score=0.16,
        ),
        SimpleNamespace(
            payload={"text": "Python不如ruff", "source": "python.pdf", "page": 3},
            score=0.16,
        ),
        SimpleNamespace(
            payload={"text": "Python很强", "source": "python.pdf", "page": 3},
            score=0.18,
        ),
        SimpleNamespace(
            payload={"text": "Python速度太慢", "source": "python.pdf", "page": 3},
            score=0.18,
        ),
        SimpleNamespace(
            payload={"text": "Python是大语言模型常用的语言", "source": "usage.pdf", "page": 3},
            score=0.16,
        ),
        SimpleNamespace(
            payload={"text": "Python 是一种编程语言", "source": "C#.pdf", "page": 3},
            score=0.15,
        ),
    ]
    results = retriever.search(query="Python 有什么用途？", top_k=4)
    assert results == []