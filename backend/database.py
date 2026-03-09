import os

from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@localhost:5432/recommendations",
)

engine = create_engine(
    DATABASE_URL,
    echo=os.getenv("SQL_ECHO", "true").lower() == "true",
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_schema_migrations() -> None:
    """
    Lightweight startup migrations to keep local/dev schemas aligned
    with the current ORM models when tables already exist.
    """
    with engine.begin() as conn:
        # Product table additions for recommendation fields.
        conn.execute(text("ALTER TABLE products ADD COLUMN IF NOT EXISTS brand VARCHAR(120)"))
        conn.execute(text("ALTER TABLE products ADD COLUMN IF NOT EXISTS category VARCHAR(120)"))
        conn.execute(text("ALTER TABLE products ADD COLUMN IF NOT EXISTS description TEXT"))
        conn.execute(text("ALTER TABLE products ADD COLUMN IF NOT EXISTS product_url VARCHAR(2048)"))
        conn.execute(
            text("ALTER TABLE products ADD COLUMN IF NOT EXISTS embedding_vector DOUBLE PRECISION[]")
        )
        # Ensure created_at/updated_at have server defaults so ORM inserts work without explicit values
        conn.execute(text("ALTER TABLE products ALTER COLUMN created_at SET DEFAULT now()"))
        conn.execute(text("ALTER TABLE products ALTER COLUMN updated_at SET DEFAULT now()"))
        conn.execute(text("UPDATE products SET created_at = now() WHERE created_at IS NULL"))
        conn.execute(text("UPDATE products SET updated_at = now() WHERE updated_at IS NULL"))

        # Legacy price_history columns: set defaults so ORM inserts don't fail
        conn.execute(
            text(
                """
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'price_history' AND column_name = 'source'
                    ) THEN
                        ALTER TABLE price_history ALTER COLUMN source SET DEFAULT 'manual';
                        UPDATE price_history SET source = 'manual' WHERE source IS NULL;
                    END IF;
                END
                $$;
                """
            )
        )
        conn.execute(
            text(
                """
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_name = 'price_history' AND column_name = 'scraped_at'
                    ) THEN
                        ALTER TABLE price_history ALTER COLUMN scraped_at SET DEFAULT now();
                        UPDATE price_history SET scraped_at = now() WHERE scraped_at IS NULL;
                    END IF;
                END
                $$;
                """
            )
        )

        # Ensure enum type exists for price_history.platform.
        conn.execute(
            text(
                """
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_type WHERE typname = 'platform_enum'
                    ) THEN
                        CREATE TYPE platform_enum AS ENUM ('amazon', 'blinkit', 'zepto', 'instamart');
                    END IF;
                END
                $$;
                """
            )
        )

        # Price history table additions for current model.
        conn.execute(
            text("ALTER TABLE price_history ADD COLUMN IF NOT EXISTS platform platform_enum")
        )
        conn.execute(
            text("ALTER TABLE price_history ADD COLUMN IF NOT EXISTS discount NUMERIC(5,2)")
        )
        conn.execute(
            text(
                'ALTER TABLE price_history ADD COLUMN IF NOT EXISTS "timestamp" TIMESTAMPTZ DEFAULT now()'
            )
        )

        # Backfill platform from old `source` column if present, else default amazon.
        conn.execute(
            text(
                """
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1
                        FROM information_schema.columns
                        WHERE table_name = 'price_history'
                          AND column_name = 'source'
                    ) THEN
                        UPDATE price_history
                        SET platform = CASE
                            WHEN source IN ('amazon', 'blinkit', 'zepto', 'instamart') THEN source::platform_enum
                            ELSE 'amazon'::platform_enum
                        END
                        WHERE platform IS NULL;
                    ELSE
                        UPDATE price_history
                        SET platform = 'amazon'::platform_enum
                        WHERE platform IS NULL;
                    END IF;
                END
                $$;
                """
            )
        )

        # Backfill timestamp from old `scraped_at` when available.
        conn.execute(
            text(
                """
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1
                        FROM information_schema.columns
                        WHERE table_name = 'price_history'
                          AND column_name = 'scraped_at'
                    ) THEN
                        UPDATE price_history
                        SET "timestamp" = COALESCE("timestamp", scraped_at, now())
                        WHERE "timestamp" IS NULL;
                    ELSE
                        UPDATE price_history
                        SET "timestamp" = now()
                        WHERE "timestamp" IS NULL;
                    END IF;
                END
                $$;
                """
            )
        )

        conn.execute(
            text(
                "ALTER TABLE price_history ALTER COLUMN platform SET DEFAULT 'amazon'::platform_enum"
            )
        )
        conn.execute(text("ALTER TABLE price_history ALTER COLUMN platform SET NOT NULL"))

        # Watchlist: Telegram notification support
        conn.execute(text("ALTER TABLE watchlist ADD COLUMN IF NOT EXISTS telegram_chat_id VARCHAR(64)"))
        conn.execute(text("ALTER TABLE watchlist ADD COLUMN IF NOT EXISTS notified BOOLEAN NOT NULL DEFAULT FALSE"))
