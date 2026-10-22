import pytest
from qq_hermes_bridge.memory_tools import matches


@pytest.mark.parametrize('query', ['OR', 'foo OR', 'foo OR ', ' OR foo', 'foo OR OR bar', '-', 'AND', 'and', ' - AND '])
def test_malformed_image_query_cannot_match_everything(query):
    assert not matches('unrelated', query)
    assert not matches('foo bar', query)


@pytest.mark.parametrize('query,expected', [('', True), (' ', True), ('foo', True),
    ('foo AND bar', True), ('foo and bar', True), ('foo baz', False),
    ('baz OR foo', True), ('foo -baz', True), ('foo -bar', False), ('-baz', True)])
def test_legal_browse_and_boolean_queries(query, expected):
    assert matches('foo bar', query) is expected
