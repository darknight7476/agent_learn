import jieba
from rank_bm25 import BM25Okapi


def default_tokenize(text: str) -> list[str]:
    # 用 jieba 把文本切成 token 列表
    tokens = jieba.lcut(text)
    return tokens


class BM25Retriever:
    def __init__(self, documents: list[str]):
        # 对每篇文档 tokenize，得到 tokenized_docs（list[list[str]]）
        tokenized_docs = [default_tokenize(document) for document in documents]
        # 用 tokenized_docs 构建 BM25Okapi 实例
        self.bm25 = BM25Okapi(tokenized_docs)
        # 保存原始 documents（返回时要用原文）
        self.documents = documents

    def retrieve(self, query: str, top_k: int = 5) -> list[dict]:
        # 对 query 用同一个 tokenize（两边分词方式必须一致！）
        tokenized_query = default_tokenize(query)
        # scores = self.bm25.get_scores(tokenized_query)
        scores = self.bm25.get_scores(tokenized_query)
        # 按分数降序取前 top_k 个下标
        scores_subscript = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        # 返回 [{"document": 原文, "score": float(分数)}, ...]
        return [
            {
                "document": self.documents[i],
                'score': float(score),
            }
            for i, score in scores_subscript
        ]
