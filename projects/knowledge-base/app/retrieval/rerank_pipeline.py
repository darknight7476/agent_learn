from app.retrieval.base import BaseRetriever
from app.retrieval.reranker import CrossEncoderReranker
from app.schemas.retrieval import RetrievalResult


class RerankRetriever(BaseRetriever):
    """包装任意 BaseRetriever：深召回 Top-N → CrossEncoder 精排 → Top-K"""

    def __init__(self, base: BaseRetriever, reranker: CrossEncoderReranker,
                 top_n: int = 20, top_k: int = 5):
        # 注入 base 与 reranker，不继承不修改它们的任何代码
        self.base = base
        self.reranker = reranker
        self.top_n = top_n
        self.top_k = top_k

    def retrieve(self, query: str, top_k: int | None = None) -> list[RetrievalResult]:
        k = top_k if top_k is not None else self.top_k
        if not query or not query.strip():
            raise ValueError("查询不能为空")
        # base.retrieve(query, top_k=top_n) 深召回
        base_result = self.base.retrieve(query=query, top_k=self.top_n)
        # reranker 对 (query, content) 打分
        rerank_result = self.reranker.rerank(query=query, documents=base_result, top_k=k)
        return rerank_result
