import csv
import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding, Embeddings

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CSV_PATH = BASE_DIR / "product_catalog.csv"
DEFAULT_CHROMA_DIR = BASE_DIR / "chroma_store"
DEFAULT_COLLECTION = "product_catalog"


@lru_cache(maxsize=1)
def _get_embedding_model() -> Embeddings:
    """
    Use HuggingFace embeddings when available; fallback to deterministic fake
    embeddings so local development still works without extra setup.
    """
    model_name = os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")

    try:
        from langchain_community.embeddings import HuggingFaceEmbeddings

        return HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={"device": "cpu"},
        )
    except Exception as exc:
        logger.warning(
            "Falling back to DeterministicFakeEmbedding (reason: %s)",
            exc,
        )
        return DeterministicFakeEmbedding(size=384)


def _resolve_paths(
    csv_path: str | os.PathLike[str] | None = None,
    persist_directory: str | os.PathLike[str] | None = None,
) -> tuple[Path, Path]:
    catalog_path = Path(csv_path) if csv_path else DEFAULT_CSV_PATH
    chroma_dir = Path(persist_directory) if persist_directory else Path(
        os.getenv("CHROMA_PERSIST_DIR", str(DEFAULT_CHROMA_DIR))
    )
    return catalog_path, chroma_dir


def _open_vector_store(persist_directory: Path) -> Chroma:
    persist_directory.mkdir(parents=True, exist_ok=True)
    return Chroma(
        collection_name=os.getenv("PRODUCT_COLLECTION_NAME", DEFAULT_COLLECTION),
        embedding_function=_get_embedding_model(),
        persist_directory=str(persist_directory),
    )


def _get_field(row: dict[str, str], *aliases: str) -> str:
    for key in aliases:
        value = row.get(key)
        if value and value.strip():
            return value.strip()
    return ""


def _load_catalog_rows(catalog_path: Path) -> list[dict[str, str]]:
    if not catalog_path.exists():
        raise FileNotFoundError(
            f"Catalog file not found at {catalog_path}. "
            "Create product_catalog.csv with name/description/category columns."
        )

    with catalog_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return [dict(row) for row in reader]


def build_vector_index(
    csv_path: str | os.PathLike[str] | None = None,
    persist_directory: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """
    Load product_catalog.csv, embed product name/description/category, and store in Chroma.
    """
    catalog_path, chroma_dir = _resolve_paths(csv_path=csv_path, persist_directory=persist_directory)
    rows = _load_catalog_rows(catalog_path)

    documents: list[Document] = []
    ids: list[str] = []

    for idx, row in enumerate(rows, start=1):
        name = _get_field(row, "name", "product_name", "title")
        category = _get_field(row, "category")
        description = _get_field(row, "description", "details")
        brand = _get_field(row, "brand")

        if not name:
            continue

        doc_id = _get_field(row, "id", "product_id") or str(idx)
        page_content = (
            f"Product Name: {name}\n"
            f"Category: {category or 'unknown'}\n"
            f"Description: {description or 'No description provided'}"
        )

        metadata = {
            "product_id": doc_id,
            "name": name,
            "category": category,
            "brand": brand,
            "source": str(catalog_path),
        }

        documents.append(Document(page_content=page_content, metadata=metadata))
        ids.append(doc_id)

    vector_store = _open_vector_store(chroma_dir)
    existing_ids = vector_store.get(include=[]).get("ids", [])
    if existing_ids:
        vector_store.delete(ids=existing_ids)

    if documents:
        vector_store.add_documents(documents=documents, ids=ids)
        vector_store.persist()

    return {
        "indexed_products": len(documents),
        "collection": os.getenv("PRODUCT_COLLECTION_NAME", DEFAULT_COLLECTION),
        "persist_directory": str(chroma_dir),
        "catalog_path": str(catalog_path),
    }


def search_products(
    query: str,
    csv_path: str | os.PathLike[str] | None = None,
    persist_directory: str | os.PathLike[str] | None = None,
) -> list[dict[str, Any]]:
    """
    Search top 5 relevant products from the Chroma vector index.
    Builds the index first if it is empty.
    """
    if not query or not query.strip():
        raise ValueError("query must be a non-empty string")

    catalog_path, chroma_dir = _resolve_paths(csv_path=csv_path, persist_directory=persist_directory)
    vector_store = _open_vector_store(chroma_dir)

    existing_ids = vector_store.get(include=[]).get("ids", [])
    if not existing_ids:
        build_vector_index(csv_path=str(catalog_path), persist_directory=str(chroma_dir))
        vector_store = _open_vector_store(chroma_dir)

    hits = vector_store.similarity_search_with_score(query.strip(), k=5)

    return [
        {
            "product_id": doc.metadata.get("product_id"),
            "name": doc.metadata.get("name"),
            "category": doc.metadata.get("category"),
            "brand": doc.metadata.get("brand"),
            "description": doc.page_content,
            "score": float(score),
        }
        for doc, score in hits
    ]
