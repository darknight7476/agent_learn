import argparse
import json
from pathlib import Path

from app.config import setting
from app.embedding.encoder import EmbeddingEncoder
from app.retrieval.reranker import CrossEncoderReranker
from app.retrieval.retriever import Retriever
from app.vectorstore.qdrant_store import QdrantStore

parser = argparse.ArgumentParser()
parser.add_argument('--model', default=setting.CROSS_MODEL_NAME)
args = parser.parse_args()
reranker = CrossEncoderReranker(model_name=args.model)
store = QdrantStore(
    collection_name=setting.COLLECTION_NAME,
    dimension=setting.VECTOR_SIZE,
    path=setting.QDRANT_PATH,
)
encoder = EmbeddingEncoder(
    model_name=setting.MODEL_NAME
)
dense = Retriever(encoder, store)
questions = json.loads(Path('data/eval_questions.json').read_text(encoding='utf-8'))
questions_num = len(questions)
dense_hits = 0
rerank_hits = 0
for question in questions:
    query = question['query']
    dense_top_20 = dense.retrieve(query, top_k=20)
    rerank_top_5 = reranker.rerank(query=query, documents=dense_top_20)
    dense_hit = any(res.metadata['source'] == question['expected_source'] for res in dense_top_20[:5])
    rerank_hit = any(res.metadata['source'] == question['expected_source'] for res in rerank_top_5)
    print(f"题目：{question['query']}")
    print(f"rerank前的{dense_top_20[:5]}")
    print(f"rerank后的{rerank_top_5}")
    print(f"rerank是否命中{rerank_hit}")
    print(f"dense是否命中{dense_hit}")
    dense_hits += dense_hit
    rerank_hits += rerank_hit
print(f"rerank命中率{rerank_hits / questions_num}")
print(f"dense命中率{dense_hits / questions_num}")
store.close()

