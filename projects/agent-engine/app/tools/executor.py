class ToolExecutor:
    def __init__(self, registry):
        self.registry = registry

    def execute(self, tool_name, arguments):
        # 1. 查工具;查不到 → 返回错误结构(不抛)
        tool = self.registry.get_tool(tool_name)
        if tool is None:
            return {"success": False, "error": f"未找到{tool_name}对应工具"}
        # 2. 调 func(**arguments),整体包 try
        # 3. 成功: {"success": True, "result": <返回值>}
        # 4. 失败: {"success": False, "error": <异常信息>}
        try:
            result = tool["function"](**arguments)
            return {"success": True, "result": result}
        except Exception as e:
            return {"success": False, "error": f"{type(e).__name__}: {e}"}
