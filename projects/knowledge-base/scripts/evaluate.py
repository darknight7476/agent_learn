import json
from pathlib import Path

from app.config import setting
from app.embedding.encoder import EmbeddingEncoder
from app.retrieval.retriever import Retriever
from app.vectorstore.qdrant_store import QdrantStore



def evaluate():
    # 读取 data/eval_questions.json（encoding='utf-8'）得到题目列表
    with open('data/eval_questions.json', encoding='utf-8') as f:
        data = json.load(f)
    encoder = EmbeddingEncoder(setting.MODEL_NAME)
    store = QdrantStore(
        collection_name=setting.COLLECTION_NAME,
        dimension=setting.VECTOR_SIZE,
        path=setting.QDRANT_PATH,
    )
    # 初始化一次 encoder / store / retriever（在循环外面！只加载一次模型）
    retriever = Retriever(encoder, store)
    res = []
    # 遍历每道题，调 retriever.retrieve(item["query"], top_k=5)
    # 收集每条结果的 rank(1..5) / score / source / page / text[:200] 预览
    for question in data:
        res.append([{
            'rank': rank,
            'score':result['score'],
            'page': result['page'],
            'text': result['text'].replace('\n','')[:160],
            'source': result['source'],
        }for rank, result in enumerate(retriever.retrieve(query=question['query'], top_k=5), start=1)])
    # 导出两份文件到 outputs/（先 mkdir(parents=True, exist_ok=True)）：
    #   (a) outputs/eval_raw.json：完整结果（json.dump(..., ensure_ascii=False, indent=2)，方便以后写代码自动统计）
    #   (b) outputs/eval_review.md：给人看的批卷纸——每道题一个标题 "## Q01 <问题>"
    #       下面依次列 Top-5 的 markdown 行（带序号、score、source、page、text 预览），
    #       末尾留三行勾选框模板：
    #         - Top-1 相关：[ ]   （只看第1条）
    #         - Top-3 相关：[ ]   （看前3条里是否有至少1条答对）
    #         - Top-5 相关：[ ]   （看前5条里是否有至少1条答对）
    #         - 观察备注：无关结果数 / 是否有重复chunk / 分数差距（手写）
    output_path = Path('outputs/eval_raw.json')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    lines = []
    for i, question in enumerate(data, start=1):
        lines.append(f"## Q{i:02d} {question['query']}")
        lines.append(f"目标来源:{question['expected_source']}")
        for item in res[i-1]:
            rank = item.get('rank', None)
            score = item.get('score', None)
            source = item.get('source', None)
            page = item.get('page', None)
            text = item.get('text', None)
            score_s = f"{score:.3f}" if isinstance(score, (int, float)) else str(score)
            lines.append(
                f"{rank}. **score**={score_s} | **source**={source} | "
                f"**page**={page} | {text}"
            )
        lines.append("")
        lines.append("- Top-1 相关：[ ]   （只看第1条）")
        lines.append("- Top-3 相关：[ ]   （看前3条里是否有至少1条答对）")
        lines.append("- Top-5 相关：[ ]   （看前5条里是否有至少1条答对）")
        lines.append("- 观察备注：无关结果数 / 是否有重复chunk / 分数差距（手写）")
        lines.append("")
    md_path = Path("outputs/eval_review.md")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    store.close()
    # 结束前 store.close()



if __name__ == "__main__":
    evaluate()