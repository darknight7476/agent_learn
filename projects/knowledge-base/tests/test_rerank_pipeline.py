"""RerankRetriever + CrossEncoderReranker 集成单测——注入假模型，不加载真权重"""
import uuid

import pytest

from app.retrieval.rerank_pipeline import RerankRetriever
from app.retrieval.reranker import CrossEncoderReranker
from app.schemas.retrieval import RetrievalResult


class FakeRerankModel:
    """替身模型：模拟 FlagReranker.compute_score 接口（保序、支持归一化语义）。

    打分规则可注入；scalar_for_single=True 时模拟 FlagEmbedding
    对单条输入返回 float 而非 list 的行为。
    """

    def __init__(self, rule=None, scalar_for_single=False):
        # 默认规则：content 含 "target" → 1.0，否则 0.1
        self.rule = rule or (lambda q, c: 1.0 if "target" in c else 0.1)
        self.scalar_for_single = scalar_for_single
        self.calls = []  # 记录每次收到的 pairs，供断言

    def compute_score(self, pairs, batch_size=1, normalize=True):
        self.calls.append(list(pairs))
        scores = [self.rule(q, c) for q, c in pairs]
        # scalar_for_single 且 len(pairs)==1 时返回 scores[0]（float）
        if self.scalar_for_single and len(pairs) == 1:
            return scores[0]
        return scores


class RecordingBase:
    """替身 base：记录被请求的 top_k，按序返回预置文档"""

    def __init__(self, docs):
        self.docs = docs
        self.requested_top_k = None

    def retrieve(self, query, top_k=10):
        self.requested_top_k = top_k
        # 返回 self.docs 的前 top_k 条（不足则全部）
        return self.docs[:top_k]


def make_doc(content, score, source="a.md", chunk_index=0):
    # 构造 RetrievalResult，metadata 含 source/chunk_index
    return RetrievalResult(
        id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{content}::{source}::{chunk_index}")),
        content=content,
        score=score,
        metadata={
            'source': source,
            'chunk_index': chunk_index,
        }
    )


@pytest.fixture
def fake_model():
    return FakeRerankModel()


@pytest.fixture
def reranker(fake_model):
    # 注入假模型——不碰真权重
    return CrossEncoderReranker(model_name="fake", model=fake_model)


def test_reranked_order_and_score(reranker):
    """含 target 的文档 rerank 分更高，应排到前面；doc.score 是 rerank 分"""
    base = RecordingBase([make_doc("noise A", 0.9), make_doc("has target here", 0.1)])
    results = RerankRetriever(base=base, reranker=reranker, top_n=2, top_k=2).retrieve("q")
    # 断言 results[0].content 含 target，且 results[0].score == 1.0
    assert 'target' in results[0].content
    assert results[0].score == 1.0


def test_original_score_saved(reranker):
    """原检索分存 metadata['retrieval_score']，不被 rerank 分覆盖——变量名不撒谎"""
    base = RecordingBase([make_doc("noise A", 0.9)])
    results = RerankRetriever(base=base, reranker=reranker, top_n=1, top_k=1).retrieve("q")
    # 断言 results[0].metadata['retrieval_score'] == 0.9
    assert results[0].metadata['retrieval_score'] == 0.9


def test_top_n_passed_to_base(reranker):
    """RerankRetriever 把 top_n 传给 base.retrieve"""
    base = RecordingBase([make_doc("x", 0.5) for _ in range(30)])
    RerankRetriever(base=base, reranker=reranker, top_n=20, top_k=5).retrieve("q")
    # 断言 base.requested_top_k == 20
    assert base.requested_top_k == 20


def test_top_k_truncation(reranker):
    """rerank 后只返回 top_k 条"""
    base = RecordingBase([make_doc(f"doc {i}", 0.5) for i in range(5)])
    results = RerankRetriever(base=base, reranker=reranker, top_n=5, top_k=2).retrieve("q")
    # 断言 len(results) == 2
    assert len(results) == 2


def test_empty_query_raises(reranker):
    """空 query 在两层都拒绝（契约同口径）"""
    base = RecordingBase([])
    rr = RerankRetriever(base=base, reranker=reranker)
    # 断言 "" 和 "   " 都抛 ValueError（rr.retrieve 与 reranker.rerank 各测一层）
    with pytest.raises(ValueError):
        rr.retrieve(query="")
    with pytest.raises(ValueError):
        reranker.rerank(query='', documents=[])
    assert reranker.rerank(query='132', documents=[]) == []


def test_single_document_scalar(fake_model):
    """FlagEmbedding 单条输入返回 float 的行为——当前实现会 zip 崩，先看红再修 reranker.py"""
    model = FakeRerankModel(scalar_for_single=True)
    rk = CrossEncoderReranker(model_name="fake", model=model)
    base = RecordingBase([make_doc("has target", 0.7)])
    results = RerankRetriever(base=base, reranker=rk, top_n=1, top_k=1).retrieve("q")
    # 断言 results[0].score == 1.0 且 metadata['retrieval_score'] == 0.7
    assert results[0].score == 1.0
    assert results[0].metadata['retrieval_score'] == 0.7


def test_retrieve_top_k_2(reranker):
    base = RecordingBase([make_doc(f"doc {i}", 0.5) for i in range(5)])
    results = RerankRetriever(base=base, reranker=reranker, top_n=5, top_k=2).retrieve("q", top_k=1)
    # 断言 len(results) == 2
    assert len(results) == 1
