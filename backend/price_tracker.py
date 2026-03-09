import logging
import re
from decimal import Decimal
from typing import Any
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import PlatformEnum, PriceHistory, Product

logger = logging.getLogger(__name__)

REQUEST_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

PRICE_RE = re.compile(r"([0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?)")
DISCOUNT_RE = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*%")
RATING_RE = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*(?:out of|/)\s*5", re.IGNORECASE)


def _fetch_soup(url: str, timeout: int = 15) -> BeautifulSoup:
    response = requests.get(url, headers=REQUEST_HEADERS, timeout=timeout)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def _extract_text(soup: BeautifulSoup, selectors: list[str]) -> str | None:
    for selector in selectors:
        node = soup.select_one(selector)
        if not node:
            continue
        if node.name == "meta":
            value = node.get("content", "").strip()
        else:
            value = node.get_text(" ", strip=True)
        if value:
            return value
    return None


def _to_float(value: str | None) -> float | None:
    if not value:
        return None
    match = PRICE_RE.search(value)
    if not match:
        return None
    try:
        return float(match.group(1).replace(",", ""))
    except ValueError:
        return None


def _to_discount(value: str | None) -> float | None:
    if not value:
        return None
    match = DISCOUNT_RE.search(value)
    if not match:
        return None
    try:
        return float(match.group(1))
    except ValueError:
        return None


def _to_rating(value: str | None) -> float | None:
    if not value:
        return None

    match = RATING_RE.search(value)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            return None

    # Fallback for pages that only render "4.3" without "out of 5"
    number = _to_float(value)
    if number is not None and 0 <= number <= 5:
        return number
    return None


def scrape_amazon(url: str) -> dict[str, Any]:
    soup = _fetch_soup(url)

    product_name = _extract_text(
        soup,
        ["#productTitle", "span#title", 'meta[property="og:title"]'],
    )
    brand = _extract_text(
        soup,
        ["#bylineInfo", "a#bylineInfo", '[id*="byline"]'],
    )
    price_text = _extract_text(
        soup,
        [
            "span.a-price span.a-offscreen",
            "#priceblock_dealprice",
            "#priceblock_ourprice",
            "#price_inside_buybox",
        ],
    )
    discount_text = _extract_text(
        soup,
        [
            "span.savingsPercentage",
            "span.reinventPriceSavingsPercentageMargin",
            "td.a-span12.a-color-price.a-size-base",
        ],
    )
    rating_text = _extract_text(
        soup,
        [
            "span[data-hook='rating-out-of-text']",
            "i.a-icon-star span.a-icon-alt",
            "#acrPopover",
        ],
    )

    return {
        "product_name": product_name,
        "brand": brand,
        "price": _to_float(price_text),
        "discount": _to_discount(discount_text),
        "rating": _to_rating(rating_text),
        "platform": "amazon",
        "url": url,
    }


def scrape_bigbasket(url: str) -> dict[str, Any]:
    soup = _fetch_soup(url)

    product_name = _extract_text(
        soup,
        [
            "h1",
            'meta[property="og:title"]',
            '[class*="Description"] h1',
        ],
    )
    brand = _extract_text(
        soup,
        [
            '[class*="Brand"]',
            '[data-testid*="brand"]',
            "h1 + div span",
        ],
    )
    price_text = _extract_text(
        soup,
        [
            '[class*="Price"]',
            '[data-testid*="price"]',
            "span",
        ],
    )
    discount_text = _extract_text(
        soup,
        [
            '[class*="Offer"]',
            '[class*="Discount"]',
        ],
    )
    rating_text = _extract_text(
        soup,
        [
            '[class*="Rating"]',
            '[data-testid*="rating"]',
        ],
    )

    return {
        "product_name": product_name,
        "brand": brand,
        "price": _to_float(price_text),
        "discount": _to_discount(discount_text),
        "rating": _to_rating(rating_text),
        "platform": "bigbasket",
        "url": url,
    }


def _detect_platform(url: str) -> str:
    domain = urlparse(url).netloc.lower()
    if "amazon." in domain:
        return "amazon"
    if "bigbasket." in domain:
        return "bigbasket"
    raise ValueError(f"Unsupported platform for url: {url}")


def _map_platform_for_db(platform_name: str) -> PlatformEnum:
    """
    Maps scraper platform names to DB enum values.
    `bigbasket` is stored under `instamart` if bigbasket enum is unavailable.
    """
    try:
        return PlatformEnum(platform_name)
    except ValueError:
        if platform_name == "bigbasket":
            return PlatformEnum.instamart
        raise


def _save_price_history(
    db: Session,
    product_id: int,
    platform: str,
    price: float,
    discount: float | None,
) -> PriceHistory:
    history = PriceHistory(
        product_id=product_id,
        platform=_map_platform_for_db(platform),
        price=Decimal(str(price)),
        discount=Decimal(str(discount)) if discount is not None else None,
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    return history


def track_price(product_id: int, url: str) -> dict[str, Any]:
    platform = _detect_platform(url)

    if platform == "amazon":
        scraped = scrape_amazon(url)
    elif platform == "bigbasket":
        scraped = scrape_bigbasket(url)
    else:
        raise ValueError(f"Unsupported platform: {platform}")

    if scraped.get("price") is None:
        raise ValueError("Could not extract price from product page.")

    db = SessionLocal()
    try:
        product = db.query(Product).filter(Product.id == product_id).first()
        if not product:
            raise ValueError(f"Product id={product_id} not found.")

        if scraped.get("product_name"):
            product.name = scraped["product_name"]
        if scraped.get("brand"):
            product.brand = scraped["brand"]

        snapshot = _save_price_history(
            db=db,
            product_id=product_id,
            platform=scraped["platform"],
            price=scraped["price"],
            discount=scraped.get("discount"),
        )
        db.commit()

        return {
            **scraped,
            "product_id": product_id,
            "price_history_id": snapshot.id,
            "timestamp": snapshot.timestamp.isoformat() if snapshot.timestamp else None,
        }
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def record_price(db: Session, product: Product, price: float, source: str = "scraper") -> PriceHistory:
    """
    Backward-compatible helper for existing imports.
    Uses amazon as a default platform when called directly.
    """
    _ = source
    return _save_price_history(
        db=db,
        product_id=product.id,
        platform="amazon",
        price=price,
        discount=None,
    )


def track_product_price(db: Session, product_id: int) -> PriceHistory | None:
    """
    Backward-compatible helper for existing scheduler usage.
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        return None

    product_url = getattr(product, "product_url", None)
    if not product_url:
        return None

    try:
        tracked = track_price(product_id=product.id, url=product_url)
    except Exception:
        logger.exception("Failed to track price for product_id=%s", product_id)
        return None

    history_id = tracked.get("price_history_id")
    if not history_id:
        return None
    return db.query(PriceHistory).filter(PriceHistory.id == history_id).first()
