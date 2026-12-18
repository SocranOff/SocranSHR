import re

import pytest

from server.schemas import valid_url
from server.utils import generate_code


def test_code():
    for _ in range(100):
        assert re.fullmatch("[A-Za-z0-9]{6}", generate_code())


@pytest.mark.parametrize("url", [
    "https://example.com", "http://localhost:8000/a", "https://пример.рф/я",
])
def test_valid_url(url):
    assert valid_url(url)


@pytest.mark.parametrize("url", [
    "", "text", "ftp://example.com", "https://", "https:///x",
    "http://a b.com", "http://[", "http://x:99999", "http://a..com",
])
def test_invalid_url(url):
    assert not valid_url(url)
