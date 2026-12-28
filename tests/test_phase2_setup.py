from copilot import config
from tests import fakes


def test_P4_vectors() -> None:
    assert len(fakes.fake_embeddings().embed_query("help")) == 64


def test_P4_memory() -> None:
    assert not fakes.memory_qdrant().get_collections().collections


def test_P3_local(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("QDRANT_URL", "")
    monkeypatch.setenv("QDRANT_PATH", str(tmp_path))
    config.get_vector_client().close()
    assert list(tmp_path.iterdir())
