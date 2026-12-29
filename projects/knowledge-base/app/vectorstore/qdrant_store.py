from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    PointStruct,
    VectorParams,
)


class QdrantStore:
    def __init__(
            self,
            collection_name: str = "knowledge_base",
            dimension: int = 512,
            path: str = "./qdrant_data",
    ):
        # 保存 collection_name、dimension；创建 self.client = QdrantClient(path=path)
        # 注意：测试时实例化传 path=":memory:"，不要污染本地 ./qdrant_data
        self.collection_name = collection_name
        self.dimension = dimension
        self.client = QdrantClient(path=path)

    def create_collection(self) -> None:
        # 幂等创建——先 self.client.collection_exists(self.collection_name) 判断
        # 已存在直接 return；不存在才 create_collection(..., vectors_config=VectorParams(...))
        # distance 用 Distance.COSINE
        if self.client.collection_exists(self.collection_name):
            return
        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=VectorParams(
                size=self.dimension,
                distance=Distance.COSINE,
            )
        )

    def add_points(self, points: list[PointStruct]) -> None:
        # 调 self.client.upsert(collection_name=..., points=...)
        self.client.upsert(
            collection_name=self.collection_name,
            points=points
        )

    def delete_collection(self) -> None:
        # 调 self.client.delete_collection(...)；思考：删掉一个不存在的 collection 会怎样？
        # 加不存在保护更稳
        if self.client.collection_exists(self.collection_name):
            self.client.delete_collection(
                collection_name=self.collection_name,
            )

    def get_collection_info(self):
        # 返回 self.client.get_collection(self.collection_name)
        return self.client.get_collection(self.collection_name)

    def search(self, query_vector: list[float], top_k: int = 5):
        # 调 self.client.query_points(...) 返回 .points
        return self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            limit=top_k,
            with_payload=True,
        ).points

    def delete_by_doc_path(self, doc_path: str) -> None:
        # 构造 FilterSelector(filter=Filter(must=[FieldCondition(key="doc_path", match=MatchValue(value=doc_path))]))
        # 调 self.client.delete(collection_name=..., points_selector=...)
        condition = FilterSelector(
            filter=Filter(
                must=[
                    FieldCondition(key='doc_path',
                                   match=MatchValue(value=doc_path))
                ]
            )
        )
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=condition,
        )

    def close(self):
        self.client.close()