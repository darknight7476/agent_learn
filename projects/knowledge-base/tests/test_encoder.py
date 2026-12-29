import numpy as np
import pytest

from app.embedding.encoder import EmbeddingEncoder


@pytest.mark.integration
def test_encoder():
    encoder = EmbeddingEncoder("BAAI/bge-small-zh-v1.5", device="cuda")
    text_list = ['你好', '天气不错']
    embedding = encoder.encode_text('你好')
    assert embedding.shape == (512,)
    embedding = encoder.encode_batch(text_list)
    assert embedding.shape == (2, 512)
    assert encoder.get_dimension() == 512
    norm = np.linalg.norm(embedding, axis=1)
    assert all(np.isclose(n, 1.0) for n in norm)
