import sys

from app.config import setting
from app.embedding.encoder import EmbeddingEncoder
from app.retrieval.retriever import Retriever
from app.vectorstore.qdrant_store import QdrantStore

encoder = EmbeddingEncoder(setting.MODEL_NAME)
store = QdrantStore(
    collection_name=setting.COLLECTION_NAME,
    path=setting.QDRANT_PATH
)
retriever = Retriever(encoder, store)


def run():
    args = sys.argv[1:]
    if args:
        query = " ".join(args)  # 防用户没带引号：python -m scripts.search Python 有什么用途
        result = retriever.retrieve(query)
        for res in result:
            print(f"Source: {res.metadata.get('source')}")
            print(f"Page : {res.metadata.get('page')}")
            print(f"Score: {res.score:.4f}")
            print(f"Text: {res.content[:200]}")
    else:
        while True:
            query = input("输入问题 (q 退出): ").strip()
            if query.lower() in ("q", "quit", ""):
                break
            result = retriever.retrieve(query)
            for res in result:
                print(f"Source: {res.metadata.get('source')}")
                print(f"Page : {res.metadata.get('page')}")
                print(f"Score: {res.score:.4f}")
                print(f"Text: {res.content[:200]}")
    store.close()


if __name__ == '__main__':
    run()
