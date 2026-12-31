from FlagEmbedding import FlagReranker

from app.logging import get_logger
from app.schemas.retrieval import RetrievalResult

logger = get_logger(__name__)


class CrossEncoderReranker:
    """
    后端是 FlagEmbedding 的 FlagReranker；
    注入的 model 对象需实现 compute_score(pairs, batch_size, normalize)。
    """
    def __init__(self, model_name: str, device: str = "cuda", batch_size: int = 1, model=None):
        # model 参数可选注入——测试时传假模型
        # device 只在此处定死，rerank() 不接受 device
        try:
            # 优先尝试仅从本地加载
            self.model = model or FlagReranker(model_name, device=device, local_files_only=True, use_fp16=True)
            logger.debug("已从本地缓存加载模型。")
        except Exception:
            # 缓存不存在时，回退到联网下载
            self.model = model or FlagReranker(model_name, device=device, local_files_only=False, use_fp16=True)
            logger.debug("已从网络下载并缓存模型。")
        self.batch_size = batch_size

    def rerank(self, query: str, documents: list[RetrievalResult], top_k: int = 5) -> list[RetrievalResult]:

        # 空 query → ValueError（全管线同口径）
        if not query or not query.strip():
            raise ValueError("查询不能为空")
        if not documents:
            return []
        pairs = [(query, doc.content) for doc in documents]
        scores = self.model.compute_score(pairs, batch_size=self.batch_size,normalize=True)
        if isinstance(scores, float):
            scores = [scores]
        for doc, score in zip(documents, scores):
            # score 字段 = rerank 分；原检索分存 metadata['retrieval_score']
            doc.metadata['retrieval_score'] = doc.score
            doc.score = score
        # 降序取 top_k 返回；documents 数量 < top_k 时返回全部
        return sorted(documents, key=lambda x: x.score, reverse=True)[:top_k]
