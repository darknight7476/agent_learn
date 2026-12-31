import json
from pathlib import Path

from app.config import setting
from app.embedding.encoder import EmbeddingEncoder
from app.retrieval.bm25 import BM25Retriever
from app.retrieval.hybrid import HybridRetriever
from app.retrieval.retriever import Retriever
from app.vectorstore.qdrant_store import QdrantStore

store = QdrantStore(
    collection_name=setting.COLLECTION_NAME,
    dimension=setting.VECTOR_SIZE,
    path=setting.QDRANT_PATH,
)
points = store.scroll_all()
documents = [
    {
        'id': p.id,
        'content': p.payload['text'],
        'metadata': {key: p.payload[key] for key in p.payload.keys() if key != 'text'}
    }
    for p in points
]
bm25 = BM25Retriever(documents)
encoder = EmbeddingEncoder(
    model_name=setting.MODEL_NAME
)
dense = Retriever(encoder, store)
retriever = HybridRetriever(dense, bm25)

questions = json.loads(Path('data/eval_questions.json').read_text(encoding='utf-8'))
questions_num = len(questions)
hits = 0
dense_hits = 0
bm25_hits = 0
for question in questions:
    query = question['query']
    result = retriever.retrieve(query)
    dense_top_10 = dense.retrieve(query, top_k=10)
    bm25_top_10 = bm25.retrieve(query, top_k=10)
    dense_hit = any(res.metadata['source'] == question['expected_source'] for res in dense_top_10)
    bm25_hit = any(res.metadata['source'] == question['expected_source'] for res in bm25_top_10)
    hit = any(res.metadata['source'] == question['expected_source'] for res in result)
    print(f"题目：{question['query']}")
    print(f"dense是否命中{dense_hit}")
    print(f"bm25是否命中{bm25_hit}")
    print(f"是否命中{hit}")
    hits += hit
    dense_hits += dense_hit
    bm25_hits += bm25_hit

print(f"hybrid命中率{hits / questions_num}")
print(f"dense命中率{dense_hits / questions_num}")
print(f'bm25命中率{bm25_hits / questions_num}')
store.close()

