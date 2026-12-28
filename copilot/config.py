"""Application settings and the configured Gemini model factory."""

from __future__ import annotations

import os
import sys
from langchain_core.embeddings import Embeddings as BaseEmbeddings
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from qdrant_client import QdrantClient

from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.rate_limiters import InMemoryRateLimiter

DEFAULT_STORE_TODAY = "2026-12-21"
DEFAULT_REQUESTS_PER_MINUTE = 6
DEFAULT_MODEL_TIMEOUT_SECONDS = 60


def store_today() -> str:
    """Return the store's configured date as text."""
    load_dotenv()
    return os.getenv("STORE_TODAY", DEFAULT_STORE_TODAY).strip()


def get_model() -> BaseChatModel:
    """Build the configured Gemini model with bounded requests, retries, and rate limiting."""
    load_dotenv()
    model_name = os.getenv("MODEL", "").strip()
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not model_name:
        raise RuntimeError("MODEL is missing. Set it in the local .env file.")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is missing. Set it in the local .env file.")

    requests_per_minute_text = os.getenv(
        "REQUESTS_PER_MINUTE", str(DEFAULT_REQUESTS_PER_MINUTE)
    ).strip()
    try:
        requests_per_minute = int(requests_per_minute_text)
    except ValueError as error:
        raise ValueError("REQUESTS_PER_MINUTE must be a positive integer.") from error
    if requests_per_minute <= 0:
        raise ValueError("REQUESTS_PER_MINUTE must be a positive integer.")

    rate_limiter = InMemoryRateLimiter(
        requests_per_second=requests_per_minute / 60,
        check_every_n_seconds=0.1,
        max_bucket_size=1,
    )
    return init_chat_model(
        model_name,
        api_key=api_key,
        retries=2,
        rate_limiter=rate_limiter,
        timeout=DEFAULT_MODEL_TIMEOUT_SECONDS,
    )


def get_embeddings() -> BaseEmbeddings:
    load_dotenv()
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    return GoogleGenerativeAIEmbeddings(
        model=os.getenv("EMBEDDING_MODEL", "gemini-embedding-001"),
        output_dimensionality=int(os.getenv("EMBEDDING_DIM", "768")),
        google_api_key=os.getenv("GOOGLE_API_KEY"),
    )


def get_vector_client() -> QdrantClient:
    load_dotenv()
    from qdrant_client import QdrantClient

    url = os.getenv("QDRANT_URL", "").strip()
    if url:
        return QdrantClient(url=url, api_key=os.getenv("QDRANT_API_KEY"))
    return QdrantClient(path=os.getenv("QDRANT_PATH", "qdrant_data"))


def main() -> int:
    """Make one real model call for the documented manual configuration check."""
    try:
        if sys.argv[1:] == ["rag"]:
            print(len(get_embeddings().embed_query("delivery")))
            client = get_vector_client()
            client.get_collections()
            client.close()
            print("Qdrant OK")
            return 0
        model = get_model()
    except (RuntimeError, ValueError) as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1

    response = model.invoke("Reply with a brief greeting.")
    print(response.text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
