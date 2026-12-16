# 自己实现的功能和代码

## Day 3：Tool Registry 与 Tool Executor

### app/tools/registry.py — ToolRegistry

- 存储：`_tools` 字典（name -> {"function", "description", "parameters"}），按名字 O(1) 查询。
- register()：同名检查 → raise ValueError；注册契约：重复注册 = 程序员 bug，快速失败。
- get_tool()：`.get(name, None)`；查询契约：未命中 = 运行时常态，返回 None 由调用方判断。
- get_tool_schemas()：单一事实源派生 API 菜单：`[{"type": "function", "function": {"name", "description", "parameters"}}]`。

### app/tools/executor.py — ToolExecutor

- 查不到工具 → 返回 `{"success": False, "error": "未找到xxx对应工具"}`，不抛。
- 执行包 try：成功 `{"success": True, "result": ...}`；异常 `{"success": False, "error": str(e)}`。
- 设计核心：错误也是 Observation，Agent Loop 不因工具失败而死，模型拿错误当反馈改写回答。
- 待改进（Day 4）：str(e) 改 f"{type(e).__name__}: {e}"，让 Observation 保留异常类型。

### app/tools/calculator.py — 四则运算

- add/sub/mul/div 四函数，每个带 docstring（将来 description 的素材）。
- div 除零主动 raise ValueError("除数不能为0")——由 Executor 捕获转成错误 Observation。
- 已知取舍：浮点精度未处理，现阶段可接受。

### tests/test_registry.py — 5 用例

1. 注册不抛（补 assert）；
2. 查询存在 → 结构全等断言；
3. 查询不存在 → is None；
4. 重复注册 → `pytest.raises(ValueError, match="已存在")`；
5. get_tool_schemas() 输出与 API 菜单形状全等（parameters 用完整 JSON Schema 字典）。

### 跑法与环境

```cmd
uv run python -m pytest -v     :: 统一命令（为什么是 -m 见 problems.md Day 3）
uv run pytest -v               :: 不可用：入口脚本下 pythonpath 失效
```

- pyproject.toml：`[tool.uv] package = false`（应用型项目不装包）+ `[tool.pytest.ini_options] pythonpath = ["."]`（把项目根放进 sys.path）。
- uv 命令本身装在 conda agent 环境里（只当外壳）；解释器和依赖永远来自 uv run 切入的项目 .venv。

### Day 3 验证结果

`uv run python -m pytest -v` → **5 passed in 0.04s**（test_executor.py 补齐后更新）。