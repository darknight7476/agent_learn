from collections import defaultdict


class TopKFilterRetriever:
    def __init__(self, encoder, store, min_score=0.55, max_per_source=2):
        self.encoder = encoder
        self.store = store
        self.min_score = min_score
        self.max_per_source = max_per_source

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        if not query or not query.strip():
            raise ValueError("查询不能为空")
        vector = self.encoder.encode_query(query)
        recall_res = self.store.search(query_vector=vector.tolist(), top_k=top_k * 3)
        result = []
        count = defaultdict(int)
        for res in recall_res:
            if res.score < self.min_score:
                continue
            if count[res.payload['source']] >= self.max_per_source:
                continue
            result.append(
                {
                    'text': res.payload['text'],
                    'source': res.payload['source'],
                    'score': res.score
                }
            )
            count[res.payload['source']] += 1
            if len(result) == top_k:
                break
        return sorted(result, key=lambda x: x['score'], reverse=True)
