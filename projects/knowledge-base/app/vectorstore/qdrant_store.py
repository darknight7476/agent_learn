from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams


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
            return None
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
        return None

    def get_collection_info(self):
        # 返回 self.client.get_collection(self.collection_name)
        return self.client.get_collection(self.collection_name)
