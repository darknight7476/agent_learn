import json
import time
from pathlib import Path

from app.config import setting
from app.embedding.encoder import EmbeddingEncoder
from app.retrieval.retriever import Retriever
from app.retrieval.bm25 import BM25Retriever
from app.retrieval.hybrid import HybridRetriever
from app.retrieval.rerank_pipeline import RerankRetriever
from app.retrieval.reranker import CrossEncoderReranker
from app.vectorstore.qdrant_store import QdrantStore

TOP_K = 5
DEEP_K = 20


class TimingReranker:
    """计时代理：只转发 rerank() 并累计耗时，生产类零改动。
    注入进 RerankRetriever 后：整段耗时(外层测) - rerank 段(代理测) = 召回段。
    """

    def __init__(self, inner):
        self.inner = inner
        self.ms = 0.0
        self.add_ms = 0.0

    def rerank(self, query, documents, top_k=5):
        # perf_counter 包住 inner.rerank，累加进 self.ms
        start_time = time.perf_counter()
        out = self.inner.rerank(query=query, documents=documents, top_k=top_k)
        self.add_ms = (time.perf_counter() - start_time) * 1000
        self.ms += self.add_ms
        return out


def is_correct(top5, expected_source):
    """判定函数——变量名不得撒谎：负样本的"对"是没捞到东西"""
    if expected_source is None:
        return not top5
    return any(r.metadata['source'] == expected_source for r in top5)


def first_hit_rank(results, expected_source):
    """正样本 MRR 用：首次命中的排名(1 起)，未命中返回 None"""
    for rank, r in enumerate(results, start=1):
        if r.metadata['source'] == expected_source:
            return rank
    return None


def build_strategies():
    """初始化一次，四个策略共享 encoder/store；BM25 语料建索引一次"""
    encoder = EmbeddingEncoder(setting.MODEL_NAME)
    store = QdrantStore(
        collection_name=setting.COLLECTION_NAME,
        dimension=setting.VECTOR_SIZE,
        path=setting.QDRANT_PATH,
    )
    dense = Retriever(encoder, store)
    points = store.scroll_all()
    documents =[
        {
            'id': p.id,
            'content': p.payload['text'],
            'metadata': {key: p.payload[key] for key in p.payload.keys() if key != 'text'}
        }
        for p in points
    ]
    bm25 = BM25Retriever(documents=documents)
    hybrid = HybridRetriever(dense=dense, sparse=bm25)
    reranker = CrossEncoderReranker(model_name=setting.CROSS_MODEL_NAME)
    return {
        'dense': dense,
        'bm25': bm25,
        'dense+bge': RerankRetriever(base=dense, reranker=TimingReranker(reranker), top_n=DEEP_K, top_k=TOP_K),
        'hybrid+bge': RerankRetriever(base=hybrid, reranker=TimingReranker(reranker), top_n=DEEP_K, top_k=TOP_K)
    }, store



def run_strategy(name, retriever, questions, rerank_proxy=None):
    """跑一个策略 × 全部 30 题，返回该策略的指标 dict"""
    hits = 0
    positives = 0
    mrr_sum = 0.0
    fp_ids = []                      # 误报的负样本 id——报条数用
    total_ms = retrieve_ms = rerank_ms = 0.0
    res = []
    rank = 0
    for q in questions:
        t0 = time.perf_counter()
        results = retriever.retrieve(q['query'], top_k=TOP_K)
        t1 = time.perf_counter()
        total_ms += (t1 - t0) * 1000
        # rerank_ms += rerank_proxy.ms 的本轮增量
        if rerank_proxy:
            rerank_ms += rerank_proxy.add_ms
            # retrieve_ms = total - rerank
            retrieve_ms = total_ms - rerank_ms
        else:
            # 裸策略 retrieve_ms = total_ms（没有重排段）
            retrieve_ms = total_ms
        correct = is_correct(results, q['expected_source'])
        if q['expected_source'] is None:
            # 负样本：correct 为 False 时把 q['id'] 记进 fp_ids
            if not correct:
                fp_ids.append(q['id'])
        else:
            # 正样本：hits 累加；first_hit_rank 非 None 时 mrr_sum += 1/rank
            hits += correct
            rank = first_hit_rank(results, q['expected_source'])
            if rank is not None:
                mrr_sum += 1/rank
        positives += q['expected_source'] is not None
        res.append({
            'q_id': q['id'],
            'group': q['group'],
            'correct': correct,
            'first_rank': rank,
            'top5_sources': [r.metadata['source'] for r in results]
        }
        )
    return {
        'strategy': name,
        'results': res,
        'hit_rate@5': hits / positives,
        'mrr': mrr_sum / positives,          # 未命中同样得计入因为mrr记录的是排名的信息，未命中同样也是排名信息
        'fp@5': f"{len(fp_ids)}/5",
        'fp_ids': fp_ids,
        'latency_ms_mean': total_ms / len(questions),
        'retrieve_ms_mean': retrieve_ms / len(questions),
        'rerank_ms_mean': rerank_ms / len(questions),
    }


def main():
    questions = json.loads(Path('data/eval_questions.json').read_text(encoding='utf-8'))
    assert len(questions) == 30, f"题目数 {len(questions)} ≠ 30，题集被改过？"
    strategies, store = build_strategies()
    rows = []
    for name, retriever in strategies.items():
        proxy = retriever.reranker if isinstance(retriever, RerankRetriever) else None
        rows.append(run_strategy(name, retriever, questions, proxy))
    for row in rows:
        print(f"strategy:{row['strategy']}")
        print(f"hit:{row['hit_rate@5']}")
        print(f"mrr:{row['mrr']}")
        print(f"fp:{row['fp@5']}")
        print(f"retrieve_ms:{row['retrieve_ms_mean']}")
        print(f"rerank_ms:{row['rerank_ms_mean']}")
        print(f"results:{row['results']}")
    path = Path('outputs/experiment_results.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    # 打印对齐的指标表（strategy | hit | mrr | fp | retrieve_ms | rerank_ms），
    # 并 json.dump 到 outputs/experiment_results.json（ensure_ascii=False）
    # store.close()——四个策略共享一个 store，关一次
    store.close()


if __name__ == '__main__':
    main()