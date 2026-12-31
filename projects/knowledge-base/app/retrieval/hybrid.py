from collections import defaultdict

from app.retrieval.base import BaseRetriever
from app.schemas.retrieval import RetrievalResult


def reciprocal_rank_fusion(
    result_lists: list[list[RetrievalResult]],
    k: int = 60,
) -> list[RetrievalResult]:
    # 遍历每一路列表，enumerate(result_list, start=1) 拿排名
    #         按 doc id 累加 1/(k+rank)——用 defaultdict(float)
    # 记录 id → 文档对象（假设：同 id 在两路对应同一文档，Day 3 计划原文）
    # 按 RRF 分降序排序；同分时保持稳定顺序（想想 Python sorted 的稳定性够不够用）
    # 分数放哪是个决策：RetrievalResult.score 填 RRF 分，
    #         原两路分数塞进 metadata（如 metadata['dense_score']）——
    #         或者给 schema 加字段？权衡：改 schema 动了所有策略的契约，
    #         Day 6 CSV 列也会变。自己定，一句话理由
    res = []
    rrf_score = defaultdict(float)
    rrf_result = {}
    retrieval_way = {0: 'dense_score', 1: 'sparse_score'}
    for i,result_list in enumerate(result_lists):
        for j, result in enumerate(result_list, start=1):
            result.metadata[retrieval_way[i]] = result.score
            rrf_score[result.id] += 1 / (k + j)
            rrf_result[result.id] = result
    ids = sorted(rrf_score,key=rrf_score.get,reverse=True)
    for res_id in ids:
        rrf_result[res_id].score = rrf_score[res_id]
        res.append(rrf_result[res_id])
    return res



class HybridRetriever(BaseRetriever):

    def __init__(
        self,
        dense: BaseRetriever,
        sparse: BaseRetriever,
        k: int = 60,
        top_k_per_route: int = 20,
    ):
        # 组合注入两个 retriever
        self.dense = dense
        self.sparse = sparse
        self.k = k
        self.top_k_per_route = top_k_per_route

    def retrieve(self, query: str, top_k: int = 10) -> list[RetrievalResult]:
        if not query or not query.strip():
            raise ValueError("查询不能为空")
        #  两路各自 retrieve(top_k_per_route) → RRF → [:top_k]
        #         注意 top_k_per_route(20) > top_k(10)，这是给融合留深度的机制
        dense_res = self.dense.retrieve(query=query, top_k=self.top_k_per_route)
        sparse_res = self.sparse.retrieve(query=query, top_k=self.top_k_per_route)
        return reciprocal_rank_fusion([dense_res, sparse_res], self.k)[:top_k]