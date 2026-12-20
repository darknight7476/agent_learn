from collections import defaultdict


class SimpleMemory:
    def __init__(self):
        self.histories = defaultdict(list)

    def add_message(self, thread_id: str, role: str, content: str):
        # 追加 {"role": role, "content": content} 到对应 thread
        self.histories[thread_id].append({
            'role': role,
            'content': content,
        })

    def get_recent(self, thread_id: str, n: int):
        # 返回最近 n 条消息
        # 思考：n=0？n 比历史长度大？n 为负数？各自返回什么才合理
        if n == 0:
            return list()
        elif n < 0:
            raise ValueError(f"信息数不能取负数")
        result = self.histories.get(thread_id, list())
        return result[-n:]

    def clear(self, thread_id: str):
        # 清空指定 thread
        # 注意：clear 后再 get_history，defaultdict 会发生什么？
        self.histories[thread_id].clear()

def main():
    memory = SimpleMemory()
    memory.add_message('thread_a','user','你好')
    memory.add_message('thread_a','assistant','hi')
    memory.add_message('thread_b','assistant','明天见')
    memory.add_message('thread_b','assistant','bye')
    print(memory.histories['thread_a'])
    print(memory.histories['thread_b'])
    print(memory.get_recent('thread_a',0))
    print(memory.get_recent('thread_a',1))
    print(memory.get_recent('thread_a',4))
    memory.clear('thread_a')
    print(memory.histories['thread_a'])
    memory.add_message('thread_a', 'assistant', 'hi')
    print(memory.histories['thread_a'])

if __name__ == '__main__':
    main()