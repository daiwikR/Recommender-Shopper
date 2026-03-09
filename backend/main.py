import logging
import re
from decimal import Decimal

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.database import Base, engine, get_db, run_schema_migrations
from backend.models import Preference, PriceHistory, PlatformEnum, Product, User, Watchlist
from backend.price_tracker import _detect_platform, _map_platform_for_db, _save_price_history, scrape_amazon, scrape_bigbasket
from backend.recommendation import generate_recommendations
from backend.scheduler import start_scheduler, stop_scheduler

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Ecommerce Recommendation API", version="0.2.0")


class UserPreferencePayload(BaseModel):
    user_id: int = Field(..., ge=1)
    category: str | None = None
    brand: str | None = None
    max_budget: float | None = Field(default=None, ge=0)
    tags: list[str] = Field(default_factory=list)


class WatchlistAddPayload(BaseModel):
    user_id: int = Field(..., ge=1)
    product_id: int = Field(..., ge=1)
    target_price: float = Field(..., ge=0)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    run_schema_migrations()
    start_scheduler()
    logger.info("FastAPI startup complete")


@app.on_event("shutdown")
def on_shutdown() -> None:
    stop_scheduler()


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/user/preferences")
def create_or_update_user_preference(
    payload: UserPreferencePayload,
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    preference = (
        db.query(Preference)
        .filter(
            Preference.user_id == payload.user_id,
            Preference.category == payload.category,
            Preference.brand == payload.brand,
        )
        .first()
    )

    if not preference:
        preference = Preference(user_id=payload.user_id)
        db.add(preference)

    preference.category = payload.category
    preference.brand = payload.brand
    preference.max_budget = (
        Decimal(str(payload.max_budget)) if payload.max_budget is not None else None
    )
    preference.tags = payload.tags or None

    db.commit()
    db.refresh(preference)

    return {
        "id": preference.id,
        "user_id": preference.user_id,
        "category": preference.category,
        "brand": preference.brand,
        "max_budget": (
            float(preference.max_budget) if preference.max_budget is not None else None
        ),
        "tags": preference.tags or [],
    }


@app.post("/watchlist/add")
def add_to_watchlist(payload: WatchlistAddPayload, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    item = (
        db.query(Watchlist)
        .filter(
            Watchlist.user_id == payload.user_id,
            Watchlist.product_id == payload.product_id,
        )
        .first()
    )

    if not item:
        item = Watchlist(user_id=payload.user_id, product_id=payload.product_id)
        db.add(item)

    item.target_price = Decimal(str(payload.target_price))
    db.commit()
    db.refresh(item)

    return {
        "id": item.id,
        "user_id": item.user_id,
        "product_id": item.product_id,
        "target_price": float(item.target_price),
    }


@app.get("/recommend")
def recommend(
    q: str = Query(..., min_length=1, description="Natural language query"),
    user_id: int = Query(..., ge=1),
    db: Session = Depends(get_db),
):
    result = generate_recommendations(db=db, user_id=user_id, query=q, top_k=5)
    return {
        "user_id": user_id,
        "query": q,
        "message": result["answer"],
        "results": result["items"],
    }


@app.get("/price-history/{product_id}")
def get_price_history(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    history = (
        db.query(PriceHistory)
        .filter(PriceHistory.product_id == product_id)
        .order_by(PriceHistory.timestamp.desc())
        .all()
    )

    return {
        "product_id": product.id,
        "product_name": product.name,
        "history": [
            {
                "platform": row.platform.value,
                "price": float(row.price),
                "discount": float(row.discount) if row.discount is not None else None,
                "timestamp": row.timestamp.isoformat() if row.timestamp else None,
            }
            for row in history
        ],
    }


@app.get("/compare/{product_name}")
def compare_product_prices(product_name: str, db: Session = Depends(get_db)):
    query_text = product_name.strip()
    products = db.query(Product).filter(Product.name.ilike(f"%{query_text}%")).all()

    if not products:
        tokens = [token for token in re.split(r"[^a-zA-Z0-9]+", query_text) if len(token) >= 3]
        if tokens:
            products = db.query(Product).filter(or_(*[Product.name.ilike(f"%{token}%") for token in tokens])).all()

    if not products:
        return {"query": product_name, "count": 0, "comparisons": []}

    product_ids = [product.id for product in products]
    rows = (
        db.query(PriceHistory)
        .filter(PriceHistory.product_id.in_(product_ids))
        .order_by(PriceHistory.product_id.asc(), PriceHistory.platform.asc(), PriceHistory.timestamp.desc())
        .all()
    )

    latest_by_product_platform: dict[tuple[int, str], PriceHistory] = {}
    for row in rows:
        key = (row.product_id, row.platform.value)
        if key not in latest_by_product_platform:
            latest_by_product_platform[key] = row

    products_by_id = {product.id: product for product in products}
    comparison = []
    for (pid, platform), row in latest_by_product_platform.items():
        product = products_by_id.get(pid)
        if not product:
            continue
        comparison.append(
            {
                "product_id": pid,
                "product_name": product.name,
                "platform": platform,
                "price": float(row.price),
                "discount": float(row.discount) if row.discount is not None else None,
                "timestamp": row.timestamp.isoformat() if row.timestamp else None,
            }
        )

    comparison.sort(key=lambda item: item["price"])
    return {"query": product_name, "count": len(comparison), "comparisons": comparison}


class CreateProductPayload(BaseModel):
    name: str = Field(..., min_length=1)
    brand: str | None = None
    category: str | None = None
    description: str | None = None
    product_url: str | None = None
    # Single-platform shorthand
    price: float | None = Field(default=None, ge=0)
    platform: str = "amazon"
    # Multi-platform prices: {"amazon": 299.0, "blinkit": 289.0, ...}
    platform_prices: dict[str, float] = Field(default_factory=dict)


class TrackProductPayload(BaseModel):
    user_id: int = Field(..., ge=1)
    url: str | None = None
    name: str | None = None
    current_price: float | None = Field(default=None, ge=0)
    platform: str = "amazon"
    target_price: float | None = Field(default=None, ge=0)
    telegram_chat_id: str | None = None


@app.get("/products")
def list_products(db: Session = Depends(get_db)):
    products = db.query(Product).order_by(Product.id).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "brand": p.brand,
            "category": p.category,
            "description": p.description,
            "product_url": p.product_url,
        }
        for p in products
    ]


@app.post("/products")
def create_product(payload: CreateProductPayload, db: Session = Depends(get_db)):
    # Upsert: find existing product by exact name or create new
    product = db.query(Product).filter(Product.name == payload.name).first()
    if not product:
        product = Product(
            name=payload.name,
            brand=payload.brand,
            category=payload.category,
            description=payload.description,
            product_url=payload.product_url,
        )
        db.add(product)
        db.commit()
        db.refresh(product)
    else:
        # Update optional fields if provided
        if payload.brand:
            product.brand = payload.brand
        if payload.category:
            product.category = payload.category
        if payload.product_url:
            product.product_url = payload.product_url
        db.commit()

    # Build combined price map: platform_prices overrides single price/platform
    prices_to_save: dict[str, float] = {}
    if payload.price is not None and payload.price > 0:
        prices_to_save[payload.platform] = payload.price
    for plat, price in payload.platform_prices.items():
        if price > 0:
            prices_to_save[plat] = price

    for plat, price in prices_to_save.items():
        try:
            plat_enum = _map_platform_for_db(plat)
        except ValueError:
            plat_enum = PlatformEnum.amazon
        _save_price_history(db, product.id, plat_enum.value, price, None)

    return {"id": product.id, "name": product.name, "created": True}


@app.post("/track-product")
def track_and_watch(payload: TrackProductPayload, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    scraped: dict = {}
    platform = payload.platform
    price: float | None = payload.current_price

    if payload.url:
        try:
            detected = _detect_platform(payload.url)
            platform = detected
            if detected == "amazon":
                scraped = scrape_amazon(payload.url)
            elif detected == "bigbasket":
                scraped = scrape_bigbasket(payload.url)
            if scraped.get("price") is not None:
                price = scraped["price"]
        except Exception as exc:
            logger.warning("Scraping failed for %s: %s", payload.url, exc)

    product_name = payload.name or scraped.get("product_name") or "Unknown Product"
    if price is None:
        raise HTTPException(status_code=422, detail="Could not determine price. Provide current_price manually.")

    # Find or create product
    product = db.query(Product).filter(Product.name == product_name).first()
    if not product:
        product = Product(
            name=product_name,
            brand=scraped.get("brand"),
            product_url=payload.url,
        )
        db.add(product)
        db.commit()
        db.refresh(product)
    elif payload.url and not product.product_url:
        product.product_url = payload.url
        db.commit()

    try:
        platform_enum = _map_platform_for_db(platform)
    except ValueError:
        platform_enum = PlatformEnum.amazon

    _save_price_history(db, product.id, platform_enum.value, price, scraped.get("discount"))

    # Add/update watchlist
    added_to_watchlist = False
    if payload.target_price is not None:
        item = (
            db.query(Watchlist)
            .filter(Watchlist.user_id == payload.user_id, Watchlist.product_id == product.id)
            .first()
        )
        if not item:
            item = Watchlist(user_id=payload.user_id, product_id=product.id)
            db.add(item)
        item.target_price = Decimal(str(payload.target_price))
        if payload.telegram_chat_id:
            item.telegram_chat_id = payload.telegram_chat_id
            item.notified = False  # reset so a new alert can fire
        db.commit()
        added_to_watchlist = True

    return {
        "product_id": product.id,
        "product_name": product.name,
        "platform": platform,
        "price": price,
        "discount": scraped.get("discount"),
        "added_to_watchlist": added_to_watchlist,
        "target_price": payload.target_price,
    }


@app.get("/watchlist/{user_id}")
def get_watchlist(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    items = db.query(Watchlist).filter(Watchlist.user_id == user_id).all()
    result = []
    for item in items:
        product = item.product
        latest_price_row = (
            db.query(PriceHistory)
            .filter(PriceHistory.product_id == item.product_id)
            .order_by(PriceHistory.timestamp.desc())
            .first()
        )
        current_price = float(latest_price_row.price) if latest_price_row else None
        platform = latest_price_row.platform.value if latest_price_row else None
        result.append(
            {
                "watchlist_id": item.id,
                "product_id": item.product_id,
                "product_name": product.name if product else "Unknown",
                "product_url": product.product_url if product else None,
                "current_price": current_price,
                "platform": platform,
                "target_price": float(item.target_price),
                "alert": current_price is not None and current_price <= float(item.target_price),
            }
        )
    return {"user_id": user_id, "watchlist": result}
