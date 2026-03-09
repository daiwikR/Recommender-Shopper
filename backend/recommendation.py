import os
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import DeterministicFakeEmbedding, Embeddings
from sqlalchemy.orm import Session

from backend.models import Preference, PriceHistory, Product

CHROMA_DIR = os.getenv(
    "CHROMA_PERSIST_DIR",
    os.path.join(os.path.dirname(__file__), "..", "chroma_store"),
)
COLLECTION_NAME = "products_recommendation_engine"

DELIVERY_TIME_PENALTY = {
    "blinkit": 0.10,
    "zepto": 0.10,
    "instamart": 0.15,
    "amazon": 0.35,
}

# Words to ignore when extracting query keywords
_STOPWORDS = {
    "find", "get", "show", "give", "tell", "recommend", "suggest", "search",
    "me", "a", "an", "the", "some", "any", "all", "few", "more",
    "cheap", "cheapest", "best", "good", "great", "top", "popular",
    "under", "below", "above", "over", "less", "more", "than",
    "rupees", "rupee", "rs", "inr", "₹",
    "for", "in", "on", "at", "to", "from", "and", "or", "with",
    "buy", "want", "need", "looking",
    "please", "can", "you", "i", "my", "is", "are", "was",
    "budget", "price", "cost", "worth",
}

_PRICE_RE = re.compile(
    r"(?:under|below|less\s+than|max|maximum|upto|up\s+to|within)\s*[₹rRsS\.]*\s*([0-9]+(?:\.[0-9]+)?)",
    re.IGNORECASE,
)


def _extract_keywords(query: str) -> list[str]:
    words = re.findall(r"[a-zA-Z]+", query.lower())
    return [w for w in words if len(w) >= 3 and w not in _STOPWORDS]


def _extract_max_price(query: str) -> float | None:
    match = _PRICE_RE.search(query)
    if match:
        return float(match.group(1))
    return None


def _keyword_relevant(product: Product, keywords: list[str]) -> bool:
    """Return True if any keyword appears in the product's text fields."""
    if not keywords:
        return True
    haystack = " ".join(filter(None, [
        product.name, product.brand, product.category, product.description
    ])).lower()
    return any(kw in haystack for kw in keywords)


@dataclass
class Candidate:
    product: Product
    platform: str
    price: float
    discount: float
    preference_match: float
    normalized_price: float
    delivery_time_penalty: float
    keyword_score: float
    score: float


@lru_cache(maxsize=1)
def _embedding_model() -> Embeddings:
    model_name = os.getenv("EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")
    try:
        from langchain_community.embeddings import HuggingFaceEmbeddings
        return HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={"device": "cpu"},
        )
    except Exception:
        return DeterministicFakeEmbedding(size=384)


def _product_to_document(product: Product) -> Document:
    content = (
        f"Product: {product.name}\n"
        f"Brand: {product.brand or 'unknown'}\n"
        f"Category: {product.category or 'unknown'}\n"
        f"Description: {product.description or 'No description'}"
    )
    return Document(
        page_content=content,
        metadata={
            "product_id": product.id,
            "name": product.name,
            "brand": product.brand or "",
            "category": product.category or "",
        },
    )


def _build_vector_store(products: list[Product]) -> Chroma:
    os.makedirs(CHROMA_DIR, exist_ok=True)
    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=_embedding_model(),
        persist_directory=CHROMA_DIR,
    )

    ids = [str(product.id) for product in products]
    existing_ids = vector_store.get(include=[]).get("ids", [])
    if existing_ids:
        vector_store.delete(ids=existing_ids)

    vector_store.add_documents(
        documents=[_product_to_document(product) for product in products],
        ids=ids,
    )
    return vector_store


def _load_user_preferences(db: Session, user_id: int) -> list[Preference]:
    return db.query(Preference).filter(Preference.user_id == user_id).all()


def _match_tag(pref_tags: list[str] | None, query: str, product: Product) -> float:
    if not pref_tags:
        return 0.0
    haystack = f"{query} {product.name} {product.description or ''}".lower()
    matched = [tag for tag in pref_tags if tag and tag.lower() in haystack]
    return min(1.0, 0.3 * len(matched))


def _preference_match_score(preferences: list[Preference], product: Product, price: float, query: str) -> float:
    if not preferences:
        return 0.5

    best = 0.0
    for pref in preferences:
        score = 0.0
        if pref.category and product.category and pref.category.lower() == product.category.lower():
            score += 1.0
        if pref.brand and product.brand and pref.brand.lower() == product.brand.lower():
            score += 1.0
        if pref.max_budget is not None and price <= float(pref.max_budget):
            score += 1.0
        score += _match_tag(pref.tags, query, product)
        best = max(best, score)
    return best


def _passes_preference_filter(preferences: list[Preference], product: Product, price: float, query: str) -> bool:
    if not preferences:
        return True
    return _preference_match_score(preferences, product, price, query) > 0.0


def _keyword_score(product: Product, keywords: list[str]) -> float:
    """Score keyword matches with tiered weights: name/brand=1.0, category=0.5, description=0.1."""
    if not keywords:
        return 0.5
    name_brand = " ".join(filter(None, [product.name, product.brand])).lower()
    category = (product.category or "").lower()
    description = (product.description or "").lower()

    hits = 0.0
    for kw in keywords:
        if kw in name_brand:
            hits += 1.0   # strong: keyword in product name or brand
        elif kw in category:
            hits += 0.5   # medium: keyword in category only
        elif kw in description:
            hits += 0.1   # weak: keyword only in description
    return hits / len(keywords)


def _latest_price_by_platform(db: Session, product_ids: list[int]) -> dict[tuple[int, str], PriceHistory]:
    if not product_ids:
        return {}

    rows = (
        db.query(PriceHistory)
        .filter(PriceHistory.product_id.in_(product_ids))
        .order_by(PriceHistory.product_id.asc(), PriceHistory.platform.asc(), PriceHistory.timestamp.desc())
        .all()
    )

    latest: dict[tuple[int, str], PriceHistory] = {}
    for row in rows:
        key = (row.product_id, row.platform.value)
        if key not in latest:
            latest[key] = row
    return latest


def _normalize_price(price: float, min_price: float, max_price: float) -> float:
    if max_price <= min_price:
        return 0.0
    return (price - min_price) / (max_price - min_price)


def _discount_bonus(discount: float) -> float:
    return max(0.0, discount / 100.0)


def recommend_products(
    db: Session,
    user_id: int,
    query: str,
    top_k: int = 5,
) -> list[dict[str, Any]]:
    query = query.strip()
    if not query:
        return []

    keywords = _extract_keywords(query)
    max_price = _extract_max_price(query)

    products = db.query(Product).all()
    if not products:
        return []

    # ── Step 1: keyword pre-filter (fast, no embeddings needed) ─────────────
    # Keep products that have at least one query keyword in their text.
    if keywords:
        keyword_filtered = [p for p in products if _keyword_relevant(p, keywords)]
        # Only use keyword filter if it doesn't eliminate everything
        candidate_pool = keyword_filtered if keyword_filtered else products
    else:
        candidate_pool = products

    # ── Step 2: vector similarity search over the keyword-filtered pool ──────
    vector_store = _build_vector_store(candidate_pool)
    retrieve_k = min(max(top_k * 6, 20), len(candidate_pool))
    vector_hits = vector_store.similarity_search_with_score(query, k=retrieve_k)

    product_ids: list[int] = []
    for doc, _distance in vector_hits:
        product_id = doc.metadata.get("product_id")
        try:
            product_ids.append(int(product_id))
        except (TypeError, ValueError):
            continue

    # If vector search returned nothing, fall back to all keyword-filtered IDs
    if not product_ids:
        product_ids = [p.id for p in candidate_pool]

    products_by_id = {product.id: product for product in products}
    preferences = _load_user_preferences(db, user_id)
    latest_price_points = _latest_price_by_platform(db, product_ids)

    # ── Step 3: build raw candidates, applying hard price cap if given ───────
    raw_candidates: list[tuple[Product, str, float, float, float, float]] = []
    for (pid, platform), price_row in latest_price_points.items():
        product = products_by_id.get(pid)
        if not product:
            continue

        price = float(price_row.price)

        # Hard price cap: skip products over the stated budget
        if max_price is not None and price > max_price:
            continue

        discount = float(price_row.discount) if price_row.discount is not None else 0.0
        pref_match = _preference_match_score(preferences, product, price, query)
        kw_score = _keyword_score(product, keywords)

        if not _passes_preference_filter(preferences, product, price, query):
            continue

        raw_candidates.append((product, platform, price, discount, pref_match, kw_score))

    if not raw_candidates:
        return []

    prices = [item[2] for item in raw_candidates]
    min_price_val = min(prices)
    max_price_val = max(prices)

    # ── Step 4: score and rank ────────────────────────────────────────────────
    scored: list[Candidate] = []
    for product, platform, price, discount, pref_match, kw_score in raw_candidates:
        normalized_price = _normalize_price(price, min_price_val, max_price_val)
        delivery_penalty = DELIVERY_TIME_PENALTY.get(platform, 0.25)
        # keyword_score is the dominant term — ensures relevance before price sorting
        score = (kw_score * 2.0) + pref_match + _discount_bonus(discount) - normalized_price - delivery_penalty

        scored.append(
            Candidate(
                product=product,
                platform=platform,
                price=price,
                discount=discount,
                preference_match=pref_match,
                normalized_price=normalized_price,
                delivery_time_penalty=delivery_penalty,
                keyword_score=kw_score,
                score=score,
            )
        )

    scored.sort(key=lambda item: item.score, reverse=True)
    top = scored[:top_k]

    results: list[dict[str, Any]] = []
    for candidate in top:
        reason = (
            f"Matches query keywords (score={candidate.keyword_score:.2f}), "
            f"discount={_discount_bonus(candidate.discount):.0%}, "
            f"platform={candidate.platform}"
            + (f", within ₹{max_price:.0f} budget" if max_price else "")
            + "."
        )
        results.append(
            {
                "product_id": candidate.product.id,
                "product_name": candidate.product.name,
                "platform": candidate.platform,
                "price": candidate.price,
                "discount": candidate.discount,
                "reason_for_recommendation": reason,
                "score": round(candidate.score, 4),
            }
        )
    return results


def generate_recommendations(
    db: Session,
    user_id: int,
    query: str,
    top_k: int = 5,
) -> dict[str, Any]:
    items = recommend_products(db=db, user_id=user_id, query=query, top_k=top_k)
    answer = (
        "Top recommendations based on your query, keyword relevance, and pricing."
        if items
        else "No matching products found. Try a broader query or add the product via Price Watch."
    )
    preferences = _load_user_preferences(db, user_id)
    context = [
        {
            "category": pref.category,
            "brand": pref.brand,
            "max_budget": float(pref.max_budget) if pref.max_budget is not None else None,
            "tags": pref.tags or [],
        }
        for pref in preferences
    ]
    return {"answer": answer, "items": items, "context": context}
