class TextChunker:
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 100, min_chunk: int = 50):
        # 校验 0 < overlap < size（为什么 overlap >= size 在数学上就是死循环？）
        assert 0 <= chunk_overlap < chunk_size
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk = min_chunk

    def split_text(self, text: str, source: str, page: int) -> list[dict]:
        # 先写死步长公式 step = chunk_size - chunk_overlap
        res = []
        step = self.chunk_size - self.chunk_overlap
        # 滑窗切片 text[start : start + chunk_size]，start += step
        for start in range(0, len(text), step):
            # 尾部块 < min_chunk 时：并回上一块还是丢弃？选一个，写注释说明理由
            chunk = text[start: start + self.chunk_size]
            if len(chunk) < self.min_chunk and res:
                if len(chunk) > self.chunk_overlap:
                    res[-1]['text'] += chunk
                break
            res.append({
                'text': chunk,
                'source': source,
                'page': page,
                'chunk_id': f"{source}--{page}--{len(res)}",
                'chunk_index': len(res)
            })
        return res
