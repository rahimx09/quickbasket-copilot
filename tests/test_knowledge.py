import pytest
from copilot.knowledge import load_help_pages, split_pages, build_index, HelpSearch
from tests.fakes import fake_embeddings, memory_qdrant


def test_K1_pages() -> None:
    pages = load_help_pages()
    assert len(pages) == 20 and all(p.metadata["title"] for p in pages)


def test_K2_length() -> None:
    assert max(len(c.page_content) for c in split_pages(load_help_pages(), 60)) <= 60


def test_K2_source() -> None:
    assert all("›" in c.metadata["source"] for c in split_pages(load_help_pages()))


@pytest.fixture
def index():
    pair = memory_qdrant(), fake_embeddings()
    build_index(*pair)
    return pair


def test_K3_match(index) -> None:
    text = split_pages(load_help_pages())[0].page_content
    assert HelpSearch(*index).search(text)["results"][0]["score"] > 0.99


def test_K5_replace(index) -> None:
    assert build_index(*index)["chunks"] == index[0].count("quickbasket_help").count


def test_K6_rank(index) -> None:
    scores = [
        r["score"] for r in HelpSearch(*index, min_score=-1).search("help")["results"]
    ]
    assert len(scores) == 3 and scores == sorted(scores, reverse=True)


def test_K7_cutoff(index) -> None:
    assert HelpSearch(*index).search("unrelated") == dict(
        found=False, results=[], error=None
    )


def test_K8_missing() -> None:
    assert HelpSearch(memory_qdrant(), fake_embeddings()).search("help")["error"]
