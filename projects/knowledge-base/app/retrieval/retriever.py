from app.schemas.retrieval import RetrievalResult
from app.retrieval.base import BaseRetriever


class Retriever(BaseRetriever):
    def __init__(self, encoder, store):
        # 外部把已构造好的 encoder 和 store 传进来（不在内部自己 new，方便测试替换！）
        self.encoder = encoder
        self.store = store

    def retrieve(self, query: str, top_k: int = 5) -> list[RetrievalResult]:
        # 空/纯空白 query 直接抛 ValueError
        # vector = self.encoder.encode_query(query)（返回的是 numpy (512,)，记得 .tolist()）
        # hits = self.store.search(vector.tolist(), top_k=top_k)
        # 整理成 [{"text":..., "source":..., "page":..., "score":...}] 列表返回
        if not query.strip():
            raise ValueError("查询为空")
        vector = self.encoder.encode_query(query).tolist()
        hits = self.store.search(vector, top_k=top_k)
        return [
            RetrievalResult(
                id=hit.id,
                content=hit.payload['text'],
                metadata={key: hit.payload[key] for key in hit.payload.keys() if key != 'text'},
                score=hit.score,
            )
            for hit in hits]
