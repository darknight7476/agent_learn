import pytest
from app.tools.registry import ToolRegistry
from app.tools.calculator import add, div
from app.tools.executor import ToolExecutor


def test_executor():
    registry = ToolRegistry()
    executor = ToolExecutor(registry)
    registry.register('add', add, '加法计算器',
                      {
                          "type": "object",
                          "properties":
                              {
                                  "a": {"type": "number"},
                                  "b": {"type": "number"}
                              },
                          "required": ["a", "b"]
                      })
    result = executor.execute('add', {'a': 100, 'b': 200})
    assert result['result'] == 300


def test_exception():
    registry = ToolRegistry()
    executor = ToolExecutor(registry)
    registry.register('sub', add, '减法计算器',
                      {
                          "type": "object",
                          "properties":
                              {
                                  "a": {"type": "number"},
                                  "b": {"type": "number"}
                              },
                          "required": ["a", "b"]
                      })
    result = executor.execute('add', {'a': 100, 'b': 200})
    assert result['error'] == '未找到add对应工具'


def test_exception_func():
    registry = ToolRegistry()
    executor = ToolExecutor(registry)
    registry.register('div', div, '除法法计算器',
                      {
                          "type": "object",
                          "properties":
                              {
                                  "a": {"type": "number"},
                                  "b": {"type": "number"}
                              },
                          "required": ["a", "b"]
                      })
    result = executor.execute('div', {'a': 10, 'b': 0})
    assert result['error'] == 'ValueError: 除数不能为0'
