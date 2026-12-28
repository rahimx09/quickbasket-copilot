"""Heading-aware QuickBasket help retrieval."""

import os
import re
from pathlib import Path
from typing import Any

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from qdrant_client import QdrantClient, models


def load_help_pages(folder: str = "data/help") -> list[Document]:
    pages = []
    for path in sorted(Path(folder).glob("*.md")):
        text = path.read_text(encoding="utf-8-sig")
        title = re.search(r"^# (.+)$", text, re.M)
        pages.append(
            Document(
                page_content=text,
                metadata={
                    "file": path.name,
                    "title": title[1].strip() if title else path.stem,
                },
            )
        )
    return pages


def split_pages(pages: list[Document], max_chars: int = 800) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=max_chars, chunk_overlap=min(80, max_chars // 5)
    )
    chunks = []
    for page in pages:
        title = page.metadata["title"]
        body = re.sub(r"^# .+?$", "", page.page_content, count=1, flags=re.M)
        for section in re.split(r"(?=^## )", body, flags=re.M):
            if not section.strip():
                continue
            heading = (
                section.splitlines()[0][3:].strip()
                if section.startswith("## ")
                else title
            )
            meta = dict(page.metadata, heading=heading, source=f"{title} › {heading}")
            for text in splitter.split_text(section.strip()):
                chunks.append(Document(page_content=text, metadata=meta))
    return chunks


def build_index(
    client: QdrantClient,
    embeddings: Embeddings,
    collection: str = "quickbasket_help",
    folder: str = "data/help",
) -> dict[str, int]:
    pages = load_help_pages(folder)
    chunks = split_pages(pages)
    if not chunks:
        raise ValueError("No help sections to index.")
    vectors = embeddings.embed_documents([c.page_content for c in chunks])
    points = [
        models.PointStruct(
            id=i, vector=v, payload=dict(c.metadata, text=c.page_content)
        )
        for i, (c, v) in enumerate(zip(chunks, vectors, strict=True))
    ]
    if client.collection_exists(collection):
        client.delete_collection(collection)
    client.create_collection(
        collection,
        vectors_config=models.VectorParams(
            size=len(vectors[0]), distance=models.Distance.COSINE
        ),
    )
    client.upsert(collection, points, wait=True)
    return {"pages": len(pages), "chunks": len(chunks)}


class HelpSearch:
    def __init__(
        self,
        client: QdrantClient,
        embeddings: Embeddings,
        collection: str = "quickbasket_help",
        min_score: float = 0.6,
    ) -> None:
        self.client, self.embeddings = client, embeddings
        self.collection, self.min_score = collection, min_score

    def search(self, query: str) -> dict[str, Any]:
        try:
            vector = self.embeddings.embed_query(query)
            hits = self.client.query_points(
                self.collection, query=vector, limit=3
            ).points
            results = []
            if hits and hits[0].score >= self.min_score:
                results = [
                    dict(
                        text=h.payload["text"],
                        source=h.payload["source"],
                        file=h.payload["file"],
                        score=h.score,
                    )
                    for h in hits
                ]
            return dict(found=bool(results), results=results, error=None)
        except Exception:
            return dict(found=False, results=[], error="Help center unavailable.")


def configured_search() -> HelpSearch:
    from copilot.config import get_embeddings, get_vector_client

    return HelpSearch(
        get_vector_client(),
        get_embeddings(),
        os.getenv("QDRANT_COLLECTION", "quickbasket_help"),
        float(os.getenv("MIN_SCORE", "0.6")),
    )
