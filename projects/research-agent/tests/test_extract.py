from unittest.mock import patch
from app.tools.extract import extract_webpage


def test_normal():
    with patch('app.tools.extract.trafilatura') as Mocktrafilatura:
        Mocktrafilatura.fetch_url.return_value = '1223'
        Mocktrafilatura.extract.return_value = '<html><body><article></article><nav>菜单</nav></body></html>'
        result = extract_webpage('1234')
        assert result == '<html><body><article></article><nav>菜单</nav></body></html>'
        assert len(result) <= 5000


def test_again_url():
    with patch('app.tools.extract.trafilatura') as Mocktrafilatura:
        Mocktrafilatura.fetch_url.return_value = '1223'
        Mocktrafilatura.extract.return_value = '<html><body><article></article><nav>菜单</nav></body></html>'
        extract_webpage('9999')
        extract_webpage('9999')
        Mocktrafilatura.fetch_url.assert_called_once_with('9999')


def test_again_none_url():
    with patch('app.tools.extract.trafilatura') as Mocktrafilatura:
        Mocktrafilatura.fetch_url.return_value = '231244'
        Mocktrafilatura.extract.return_value = None
        extract_webpage('91231999')
        result = extract_webpage('91231999')
        Mocktrafilatura.fetch_url.assert_called_once_with('91231999')
        assert result is None

def test_error_handle():
    with patch('app.tools.extract.trafilatura') as Mocktrafilatura:
        Mocktrafilatura.fetch_url.return_value = '1223'
        Mocktrafilatura.fetch_url.side_effect = ValueError('1')
        Mocktrafilatura.extract.return_value = '<html><body><article></article><nav>菜单</nav></body></html>'
        assert extract_webpage('23124') is None

def test_longer():
    with patch('app.tools.extract.trafilatura') as Mocktrafilatura:
        Mocktrafilatura.fetch_url.return_value = '1223'
        Mocktrafilatura.extract.return_value = '<html><body><article></article><nav>菜单</nav></body></html>' * 1000
        assert len(extract_webpage('232141251244')) == 5000
