from unittest.mock import patch

import pytest
from tavily import BadRequestError

from app.config.settings import setting
from app.tools.search import search_web


def test_search_result():
    with patch("app.tools.search.TavilyClient") as MockTavily:
        MockTavily.return_value.search.return_value = {'results': [
            {
                'title': '1',
                'url': '123',
                'content': 'hi',
            }
        ]}
        result = search_web('hello', max_results=1)
        assert list(result[0].keys()) == ['title', 'url', 'content']
        assert len(result) == 1
        assert result[0]['content'] == 'hi'
        MockTavily.return_value.search.assert_called_once_with(
            query="hello",
            max_results=1,
            search_depth="basic",
        )


def test_empty_query ():
    with patch("app.tools.search.TavilyClient"):
        with pytest.raises(ValueError):
            search_web(' ', max_results=1)


def test_more_result():
    with patch("app.tools.search.TavilyClient"):
        with pytest.raises(ValueError):
            search_web('hello', max_results=6)
        with pytest.raises(ValueError):
            search_web('hello', max_results=0)


def test_missing_field():
    with patch("app.tools.search.TavilyClient") as MockTavily:
        MockTavily.return_value.search.return_value = {'results': [
            {
                'url': '123',
                'content': 'hi',
            }
        ]}
        result = search_web('hello', max_results=1)
        assert result[0]['title'] is ''


def test_missing_key(monkeypatch):
    monkeypatch.setattr(setting, "TAVILY_API_KEY", None)
    with pytest.raises(ValueError):
        search_web("hello", max_results=1)


def test_search_error():
    with patch("app.tools.search.TavilyClient") as MockTavily:
        MockTavily.return_value.search.side_effect = BadRequestError('no')
        result = search_web('hello', max_results=1)
        assert result == []
