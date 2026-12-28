"""Rehydrate the public help index without copying local support records."""

import json
import os
from pathlib import Path
from tempfile import gettempdir
from typing import Any
from fastapi import FastAPI
from qdrant_client import QdrantClient, models

from copilot.api import create_app
from copilot.config import get_embeddings
from copilot.knowledge import HelpSearch
from copilot.store import Store
from copilot.tickets import TicketDesk


def export_help(client: QdrantClient, collection: str, path: Path) -> None:
    rows = []
    offset = None
    while True:
        points, offset = client.scroll(
            collection, offset=offset, with_payload=True, with_vectors=True, limit=100
        )
        rows.extend(dict(id=p.id, vector=p.vector, payload=p.payload) for p in points)
        if offset is None:
            break
    if not rows:
        raise ValueError("Rebuild the help index before staging.")
    path.write_text(json.dumps(rows), encoding="utf8")


def demo_app(
    index: Path = Path("data/help-index.json"),
    temp: Path | None = None,
    model: Any = None,
    embeddings: Any = None,
) -> FastAPI:
    points = [
        models.PointStruct(**p) for p in json.loads(index.read_text(encoding="utf8"))
    ]
    client = QdrantClient(":memory:")
    collection = os.getenv("QDRANT_COLLECTION", "quickbasket_help")
    client.create_collection(
        collection,
        vectors_config=models.VectorParams(
            size=len(points[0].vector), distance=models.Distance.COSINE
        ),
    )
    client.upsert(collection, points)
    search = HelpSearch(
        client,
        embeddings or get_embeddings(),
        collection,
        float(os.getenv("MIN_SCORE", "0.68")),
    )
    folder = (temp or Path(gettempdir())) / "quickbasket-demo"
    db = folder / "demo.db"
    return create_app(
        model=model,
        store=Store(db_path=db),
        desk=TicketDesk(db),
        search=search,
        log_path=folder / "events.jsonl",
    )
