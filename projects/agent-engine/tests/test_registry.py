from app.tools.registry import ToolRegistry
from app.tools.calculator import add
import pytest


def test_registry():
    registry = ToolRegistry()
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


def test_find():
    registry = ToolRegistry()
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

    assert registry.get_tool('add') == {'function': add,
                                        'description': '加法计算器',
                                        'parameters': {
                                            "type": "object",
                                            "properties": {
                                                "a": {
                                                    "type": "number"
                                                },
                                                "b": {
                                                    "type": "number"
                                                },
                                            },
                                            "required": ["a", "b"]}}


def test_find_no():
    registry = ToolRegistry()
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

    assert registry.get_tool('sub') is None


def test_registry_second():
    registry = ToolRegistry()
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

    with pytest.raises(ValueError, match='已存在'):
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


def test_api():
    registry = ToolRegistry()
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

    assert registry.get_tool_schemas() == [
        {
            "type": 'function',
            'function': {
                'name': 'add',
                'description': '加法计算器',
                'parameters': {"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
                               "required": ["a", "b"]},
            }
        }
    ]
