import numpy as np


def cosine_similarity(a, b) -> float:
    """手写余弦相似度：只准用 np.dot 和 np.linalg.norm，不准用现成相似度库。"""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    # 计算点积和两个向量的模长
    dot_res = np.dot(a, b)
    norm_res = np.linalg.norm(a) * np.linalg.norm(b)
    if norm_res == 0:
        return 0.0
    return float(dot_res/ norm_res)


if __name__ == "__main__":
    # 三组测试向量：
    # 1) 方向完全相同的缩放向量（如 [1,2,3] 和 [2,4,6]）——验证第 4 题“模长不影响余弦”
    # 2) 方向接近但不共线的向量（如 [1,2,3] 和 [1,2,2.5]）——模拟语义相近文本
    # 3) 方向正交或相差很大的向量（如 [1,0,0] 和 [0,1,0]）——模拟无关文本
    res = [
        ([1, 2, 3], [2, 4, 6]),
        ([1, 2, 3], [1, 2, 2.5]),
        ([1, 0, 0], [0, 1, 0]),
    ]
    # 对每一组打印：余弦相似度、点积、欧氏距离 np.linalg.norm(a - b)
    for a, b in res:
        print(f"余弦相似度：{cosine_similarity(a, b)}")
        print(f"点积：{np.dot(a, b)}")
        print(f"欧式距离：{np.linalg.norm(np.asarray(a) - np.asarray(b))}")
