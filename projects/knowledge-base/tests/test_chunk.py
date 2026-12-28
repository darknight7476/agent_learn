import pytest

from app.ingestion.chunker import TextChunker


def test_chunk():
    chunker = TextChunker()
    text = '假' * 1200
    res = chunker.split_text(text, '1', 1)
    assert len(res) == 3
    assert len(res[-1].get('text')) == 400
    assert res[0]['text'][-100:] == res[1]['text'][:100]
    assert isinstance(res[0]['chunk_index'], int)


def test_short_chunk():
    chunker = TextChunker()
    text = '假' * 20
    res = chunker.split_text(text, '1', 1)
    assert len(res) == 1
    assert len(res[-1].get('text')) == 20


def test_null_chunk():
    chunker = TextChunker()
    text = ''
    res = chunker.split_text(text, '1', 1)
    assert res == []


def test_last_chunk():
    chunker = TextChunker()
    text = '假' * 400 + '真' * 20
    res = chunker.split_text(text, '1', 1)
    assert res[-1].get('text')[-20:] == text[-20:]
    assert sum(len(r.get('text')) for r in res) == len(text)
