from app.retrieval.bm25 import BM25Retriever

docs = [
    "LangGraph is a framework for building agents",
    "LangChain provides tools for LLM applications",
    "LangGraph supports state management",
]
retriever = BM25Retriever(docs)
for hit in retriever.retrieve("LangGraph state", top_k=5):
    print(hit)