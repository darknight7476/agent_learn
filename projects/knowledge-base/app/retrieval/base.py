from abc import ABC, abstractmethod

from app.schemas.retrieval import RetrievalResult


class BaseRetriever(ABC):

    @abstractmethod
    def retrieve(self, query: str, top_k: int = 5) -> list[RetrievalResult]:
        """四种策略统一返回 list[RetrievalResult]"""