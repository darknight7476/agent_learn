from sentence_transformers import SentenceTransformer
import numpy as np

class EmbeddingEncoder:
    """统一封装：归一化策略、device、维度都收口在这一个类里。"""

    def __init__(self, model_name: str, device: str = "cuda"):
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

    def encode_text(self, text: str) -> np.ndarray:
        # 单条编码。返回前想清楚 shape 是 (512,) 还是 (1, 512)？
        return self.model.encode(text, normalize_embeddings=True)

    def encode_batch(self, texts: list[str], batch_size: int = 16) -> np.ndarray:
        # 批量编码，返回二维数组；batch_size 参数交给调用方调
        return self.model.encode(texts, batch_size=batch_size, normalize_embeddings=True)

    def get_dimension(self) -> int:
        # 返回维度
        return self.model.get_embedding_dimension()


if __name__ == '__main__':
    encoder = EmbeddingEncoder("BAAI/bge-small-zh-v1.5", device="cuda")
    text_list = ['你好','天气不错']
    embedding = encoder.encode_text('你好')
    print(f'单条编码向量shape:{embedding.shape}')
    embedding = encoder.encode_batch(text_list)
    print(f'批量编码向量shape:{embedding.shape}')
    print(f"模型编码维度：{encoder.get_dimension()}")
    norm = np.linalg.norm(embedding, axis=1)
    print(norm)