import jieba
from app.retrieval.bm25 import BM25Retriever,collect_identifiers,register_identifiers

def test_bm25():
    ids = collect_identifiers(["用 response_model 声明，配合 path_params 使用 BackgroundTasks"])
    assert ids == {"response_model", "path_params"}
    res = jieba.lcut("response_model 是什么")  # 注册前：['response', '_', 'model', ' ', '是', '什么']
    assert res == ['response', '_', 'model', ' ', '是', '什么']
    register_identifiers(ids)
    res = jieba.lcut("response_model 是什么")
    assert res == ['response_model', ' ', '是', '什么']