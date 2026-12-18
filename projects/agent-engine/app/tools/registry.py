class ToolRegistry:
    # name -> {"function":..., "description":..., "parameters":...}
    def __init__(self):
        self._tools = {}

    def register(self, name, func, description, parameters):
        # 同名检查——存在则 raise ValueError
        if name in self._tools:
            raise ValueError(f"{name}工具已存在")
        # 存入字典
        else:
            self._tools[name] = {
                "function": func,
                "description": description,
                "parameters": parameters,
            }

    def get_tool(self, name):
        return self._tools.get(name, None)

    def get_tool_schemas(self):
        # 把内部存储转换成 API 的 tools 格式
        # 输出形状: [{
        #           "type": "function",
        #           "function": {"name":...,
        #                       "description":...,
        #                       "parameters":...
        #                       }
        #          }]
        tools = []
        for name, function in self._tools.items():
            tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": name,
                        "description": function["description"],
                        "parameters": function["parameters"],
                    },
                }
            )
        return tools
