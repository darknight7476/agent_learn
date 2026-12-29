import numpy as np
from sentence_transformers import SentenceTransformer


class EmbeddingEncoder:
    """统一封装：归一化策略、device、维度都收口在这一个类里。"""
    QUERY_INSTRUCTION = "为这个句子生成表示以用于检索相关文章："
    def __init__(self, model_name: str, device: str = "cuda", normalize_embeddings: bool = True):
        self.normalize_embeddings = normalize_embeddings
        # 加载模型；维度不要硬编码 512，想办法从加载后的模型拿到
        try:
            # 优先尝试仅从本地加载
            self.model = SentenceTransformer(
                model_name,
                device=device,
                local_files_only=True,
            )
            print("已从本地缓存加载模型。")
        except Exception:
            # 缓存不存在时，回退到联网下载
            self.model = SentenceTransformer(
                model_name,
                device=device,
                local_files_only=False,
            )
            print("已从网络下载并缓存模型。")

    def encode_query(self, query: str) -> np.ndarray:
        query = self.QUERY_INSTRUCTION + query
        return self.encode_text(query)

    def encode_text(self, text: str) -> np.ndarray:
        # 单条编码。返回前想清楚 shape 是 (512,) 还是 (1, 512)？
        return self.model.encode(text, normalize_embeddings=self.normalize_embeddings)

    def encode_batch(self, texts: list[str], batch_size: int = 16) -> np.ndarray:
        # 批量编码，返回二维数组；batch_size 参数交给调用方调
        return self.model.encode(texts, batch_size=batch_size, normalize_embeddings=self.normalize_embeddings)

    def get_dimension(self) -> int:
        # 返回维度
        return self.model.get_embedding_dimension()
