from types import SimpleNamespace
from unittest.mock import MagicMock

import numpy as np
import pytest

from app.retrieval.reranker import CrossEncoderReranker


def test_reranker():
    model = MagicMock()
    model.compute_score.return_value = np.array([0.8, 0.6, 0.1])
    test_input = [
        SimpleNamespace(
            id='1',
            content="Python 是一种编程语言",
            metadata={"source": "python.pdf", "page": 3},
            score=0.86,
        ),
        SimpleNamespace(
            id='2',
            content="后端开发常用 PHP",
            metadata={"source": "web.pdf", "page": 7},
            score=0.52,
        ),
        SimpleNamespace(
            id='3',
            content="后端开发常用 C++",
            metadata={"source": "web.pdf", "page": 7},
            score=0.6,
        ),

    ]
    Reranker = CrossEncoderReranker(model_name='13',model=model)
    result = Reranker.rerank(query='你好', documents=test_input, top_k=2)
    assert result[0].score == 0.8
    assert result[1].score == 0.6
    assert result[0].id == '1'
    assert result[0].metadata['retrieval_score'] == 0.86
    assert len(result) == 2

def test_empty():
    model = MagicMock()
    model.predict.return_value = np.array([0.8, 0.6, 0.1])
    Reranker = CrossEncoderReranker(model_name='13',model=model)
    test_input = [
        SimpleNamespace(
            id='1',
            content="Python 是一种编程语言",
            metadata={"source": "python.pdf", "page": 3},
            score=0.86,
        ),
        SimpleNamespace(
            id='2',
            content="后端开发常用 PHP",
            metadata={"source": "web.pdf", "page": 7},
            score=0.52,
        ),
        SimpleNamespace(
            id='3',
            content="后端开发常用 C++",
            metadata={"source": "web.pdf", "page": 7},
            score=0.6,
        ),

    ]
    with pytest.raises(ValueError):
        result = Reranker.rerank(query='', documents=test_input, top_k=2)