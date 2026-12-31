import re

import jieba
from rank_bm25 import BM25Okapi

from app.retrieval.base import BaseRetriever
from app.schemas.retrieval import RetrievalResult

# 空白过滤后，剩余标点（。，、？这类）在几乎所有文档都出现 → IDF 趋零 → 对排序影响很小，过滤收益不值得多一层规则
_IDENTIFIER_RE = re.compile(r'\b[A-Za-z][A-Za-z0-9_]*_[A-Za-z0-9_]*\b')


def collect_identifiers(texts: list[str]) -> set[str]:
    # 对每个 text 用 _IDENTIFIER_RE.findall，结果累加进 set 返回
    res: set[str] = set()
    for text in texts:
        res.update(_IDENTIFIER_RE.findall(text))
    return res


def register_identifiers(identifiers: set[str]) -> None:
    # 逐个 jieba.add_word(word)
    # 细节：add_word 可以传 freq——给一个足够大的值（比如 2**24），
    # 确保整词永远赢过"切碎"方案；不传的话默认词频可能压不过词典里的组合
    for identifier in identifiers:
        jieba.add_word(word=identifier, freq=2 ** 24)


def default_tokenize(text: str) -> list[str]:
    # 用 jieba 把文本切成 token 列表
    tokens = jieba.lcut(text)
    # 过滤纯空白 token
    return [x for x in tokens if x and x.strip()]


class BM25Retriever(BaseRetriever):
    def __init__(self, documents: list[dict], tokenizer=None):
        # documents: [{"id": ..., "content": ..., "metadata": {...}}]
        # documents 为空 → 明确报错（别让 BM25Okapi 拿空语料除零）
        if not documents:
            raise ValueError("不允许传入空文档")
        process_documents = [document for document in documents if document.get('content', '').strip()]
        self.skipped_empty = len(documents) - len(process_documents)
        contents = [document.get('content') for document in process_documents]
        # tokenizer 为 None 时默认 default_tokenize
        if not tokenizer:
            # jieba.add_word() 注册 API 标识符（response_model、BackgroundTasks……）
            ids = collect_identifiers(contents)
            register_identifiers(ids)
        self.tokenizer = tokenizer or default_tokenize
        # 对每篇文档 tokenize，得到 tokenized_docs（list[list[str]]）
        # 用 tokenize 后的 content 建 BM25Okapi；id/metadata 与索引下标对齐保存
        tokenized_docs = [self.tokenizer(content) for content in contents]
        # 用 tokenized_docs 构建 BM25Okapi 实例
        self.bm25 = BM25Okapi(tokenized_docs)
        # 保存原始 documents（返回时要用原文）
        self.documents = process_documents

    def retrieve(self, query: str, top_k: int = 5) -> list[RetrievalResult]:
        # 空/纯空白 query → ValueError
        if not query or not query.strip():
            raise ValueError("查询为空")

        # 对 query 用同一个 tokenize（两边分词方式必须一致！）
        tokenized_query = self.tokenizer(query)
        # tokenize → get_scores → 降序 → [:top_k] → 构造 RetrievalResult
        # scores = self.bm25.get_scores(tokenized_query)
        scores = self.bm25.get_scores(tokenized_query)
        # 按分数降序取前 top_k 个下标
        scores_subscript = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]
        return [
            RetrievalResult(
                id=self.documents[i]['id'],
                content=self.documents[i]['content'],
                metadata=self.documents[i]['metadata'],
                score=score)
            for i, score in scores_subscript
        ]
