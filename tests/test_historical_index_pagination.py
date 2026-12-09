"""Bounded official-index discovery; these tests never make network requests."""
import importlib.util
from pathlib import Path


def collector():
    path=Path(__file__).parents[1]/'scripts/collect_historical_documents.py'
    spec=importlib.util.spec_from_file_location('historical_pagination_test',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_actual_same_year_forward_link_selected_before_later_page():
    module=collector()
    current='https://www.finra.org/rules-guidance/notices?combine_1=32&items_per_page=100'
    raw=b'''<a href="?combine_1=32&amp;items_per_page=100&amp;page=2">last</a>
            <a href="?combine_1=32&amp;items_per_page=100&amp;page=1">next</a>'''
    assert module.next_index_page(raw,index_url=current,year_value='32',seen={current})==current+'&page=1'


def test_pagination_rejects_other_hosts_years_paths_unexpected_queries_and_backwards():
    module=collector()
    current='https://www.finra.org/rules-guidance/notices?combine_1=32&items_per_page=100&page=1'
    raw=b'''<a href="https://example.com/rules-guidance/notices?combine_1=32&amp;items_per_page=100&amp;page=2">foreign</a>
            <a href="?combine_1=31&amp;items_per_page=100&amp;page=2">other year</a>
            <a href="?combine_1=32&amp;items_per_page=100&amp;page=0">back</a>
            <a href="?combine_1=32&amp;items_per_page=100&amp;page=2&amp;extra=1">extra</a>
            <a href="/elsewhere?combine_1=32&amp;items_per_page=100&amp;page=2">path</a>'''
    assert module.next_index_page(raw,index_url=current,year_value='32',seen={current}) is None


def test_last_page_without_link_is_not_synthesized_and_seen_links_are_not_reused():
    module=collector()
    current='https://www.finra.org/rules-guidance/notices?combine_1=32&items_per_page=100&page=1'
    following=current[:-1]+'2'
    assert module.next_index_page(b'<p>no next link</p>',index_url=current,year_value='32',seen={current}) is None
    assert module.next_index_page(f'<a href="{following}">next</a>'.encode(),index_url=current,year_value='32',seen={current,following}) is None
