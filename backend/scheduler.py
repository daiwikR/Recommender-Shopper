import logging
from decimal import Decimal
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler

from backend.database import SessionLocal
from backend.models import PriceHistory, Watchlist
from backend.notifications import send_price_alert
from backend.price_tracker import track_price

logger = logging.getLogger(__name__)
_scheduler: Optional[BackgroundScheduler] = None


def _send_telegram_alert_if_needed(db, item: Watchlist, current_price: float) -> None:
    """Send a Telegram alert when price drops to or below target, reset when it rises."""
    target = float(item.target_price)
    if current_price <= target:
        if item.telegram_chat_id and not item.notified:
            latest = (
                db.query(PriceHistory)
                .filter(PriceHistory.product_id == item.product_id)
                .order_by(PriceHistory.timestamp.desc())
                .first()
            )
            platform = latest.platform.value if latest else "unknown"
            name = item.product.name if item.product else f"product #{item.product_id}"
            sent = send_price_alert(item.telegram_chat_id, name, platform, current_price, target)
            if sent:
                item.notified = True
                db.commit()
                logger.info("Telegram alert sent for watchlist id=%s", item.id)
    else:
        if item.notified:
            item.notified = False
            db.commit()


def _resolve_product_url(watchlist_item: Watchlist) -> str | None:
    product = watchlist_item.product
    return getattr(product, "product_url", None) or getattr(product, "url", None)


def refresh_watchlist_prices() -> None:
    """
    Job task:
    1) Fetch all watchlist items
    2) Scrape latest product price via track_price(product_id, url)
    3) Persist new price (track_price handles DB insert in PriceHistory)
    4) Trigger notification when current price <= target_price
    """
    db = SessionLocal()
    try:
        watchlist_items = db.query(Watchlist).all()
        if not watchlist_items:
            logger.debug("No watchlist items available for tracking")
            return

        for item in watchlist_items:
            product_url = _resolve_product_url(item)
            if not product_url:
                logger.warning(
                    "Skipping watchlist id=%s product_id=%s: missing product URL",
                    item.id,
                    item.product_id,
                )
                continue

            try:
                tracked = track_price(item.product_id, product_url)
            except Exception as exc:
                logger.exception(
                    "Tracking failed for watchlist id=%s product_id=%s: %s",
                    item.id,
                    item.product_id,
                    exc,
                )
                continue

            price = tracked.get("price")
            if price is None:
                continue

            current_price = Decimal(str(price))
            target_price = item.target_price

            if current_price <= target_price:
                logger.info(
                    "Triggered alert for user_id=%s product_id=%s price=%s target=%s",
                    item.user_id,
                    item.product_id,
                    current_price,
                    target_price,
                )
                _send_telegram_alert_if_needed(db, item, float(current_price))
    except Exception as exc:
        logger.exception("Watchlist refresh job failed: %s", exc)
    finally:
        db.close()


def check_watchlist_alerts() -> None:
    """
    Check all watchlist items with a telegram_chat_id against the latest DB price
    and send Telegram notifications when price <= target (without re-scraping).
    """
    db = SessionLocal()
    try:
        items = db.query(Watchlist).filter(Watchlist.telegram_chat_id.isnot(None)).all()
        for item in items:
            latest = (
                db.query(PriceHistory)
                .filter(PriceHistory.product_id == item.product_id)
                .order_by(PriceHistory.timestamp.desc())
                .first()
            )
            if latest is None:
                continue
            _send_telegram_alert_if_needed(db, item, float(latest.price))
    except Exception as exc:
        logger.exception("Watchlist alert check failed: %s", exc)
    finally:
        db.close()


def start_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        return _scheduler

    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        refresh_watchlist_prices,
        trigger="interval",
        minutes=30,
        id="refresh_watchlist_prices",
        replace_existing=True,
    )
    _scheduler.add_job(
        check_watchlist_alerts,
        trigger="interval",
        minutes=15,
        id="check_watchlist_alerts",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Scheduler started with 30 minute interval")
    return _scheduler


def stop_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")


# Backward-compatible alias if existing code imports this name.
def refresh_all_prices() -> None:
    refresh_watchlist_prices()
