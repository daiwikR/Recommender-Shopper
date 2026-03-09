# AI Ecommerce Recommendation System

FastAPI + Streamlit application for product discovery, price tracking, and personalized recommendations.

It combines:
- NLP query understanding
- vector search (LangChain + Chroma)
- preference-aware ranking
- historical price comparison
- watchlist alerts with optional Telegram notifications

## Core Features
- Chat-style recommendations from natural language queries
- Product catalog with multi-platform pricing (`amazon`, `blinkit`, `zepto`, `instamart`)
- Price history storage and charting
- Watchlist with target price alerts
- Scheduled background tracking using APScheduler
- Optional URL scraping from Amazon / BigBasket

## Tech Stack
- FastAPI
- Streamlit
- PostgreSQL
- SQLAlchemy
- LangChain + Chroma
- APScheduler
- BeautifulSoup + requests
- Matplotlib + pandas

## Project Structure
```text
backend/
  main.py               # FastAPI app + endpoints
  models.py             # SQLAlchemy models
  database.py           # DB engine/session + startup schema patching
  recommendation.py     # Recommendation ranking engine
  price_tracker.py      # Scraping + price persistence
  scheduler.py          # Background jobs + alerts
  notifications.py      # Telegram notification helper
  seed.py               # Seed script with sample products/prices
  product_embeddings.py # CSV embedding utility

frontend/
  app.py                # Streamlit UI

requirements.txt
README.md
```

## Quick Start

## 1) Create environment and install
```bash
python3.13 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Python `3.12/3.13` is recommended.

## 2) Start PostgreSQL

Option A: local PostgreSQL service.

Option B: Docker:
```bash
docker run --name recshopper-pg \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=recommendations \
  -p 5432:5432 -d postgres:16
```

## 3) Set environment variables
```bash
export DATABASE_URL='postgresql+psycopg2://postgres:postgres@localhost:5432/recommendations'
# Optional: for Telegram alerts
export TELEGRAM_BOT_TOKEN='your_bot_token_here'
```

## 4) Run backend
```bash
uvicorn backend.main:app --reload --app-dir <DIRECTORY_NAME>
```

## 5) Run frontend
In another terminal:
```bash
source venv/bin/activate
streamlit run frontend/app.py
```

Open:
- API docs: http://127.0.0.1:8000/docs
- Frontend: http://localhost:8501

## Seed the Database (Your Own Data)
You can seed with whatever products/prices you want.

Option A: Use included sample seed dataset:
```bash
python -m backend.seed
```

Option B: Seed custom data via API.

Step 1: Ensure a user exists (direct SQL, one-time):
```sql
INSERT INTO users (id, email)
VALUES (1, 'you@example.com')
ON CONFLICT (id) DO NOTHING;
```

Step 2: Add your own product with any platform prices:
```bash
curl -X POST http://127.0.0.1:8000/products \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Custom Protein Drink 500ml",
    "brand": "MyBrand",
    "category": "Protein Drinks",
    "description": "Low sugar high protein beverage",
    "platform_prices": {
      "amazon": 119,
      "blinkit": 105,
      "zepto": 99,
      "instamart": 110
    }
  }'
```

Step 3: Add user preferences:
```bash
curl -X POST http://127.0.0.1:8000/user/preferences \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "category": "Protein Drinks",
    "brand": "MyBrand",
    "max_budget": 120,
    "tags": ["protein", "low sugar"]
  }'
```

Step 4: Add watchlist target:
```bash
curl -X POST http://127.0.0.1:8000/watchlist/add \
  -H "Content-Type: application/json" \
  -d '{"user_id": 1, "product_id": 1, "target_price": 100}'
```

Step 5: Test recommendations:
```bash
curl "http://127.0.0.1:8000/recommend?q=Find+cheap+protein+drinks+under+100+rupees&user_id=1"
```

Option C: Track by URL (auto scrape if supported):
```bash
curl -X POST http://127.0.0.1:8000/track-product \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "url": "https://www.amazon.in/dp/XXXXXXXXXX",
    "target_price": 950,
    "telegram_chat_id": "123456789"
  }'
```

## Main API Endpoints
- `GET /health`
- `GET /products`
- `POST /products`
- `POST /track-product`
- `GET /watchlist/{user_id}`
- `POST /user/preferences`
- `POST /watchlist/add`
- `GET /recommend?q=...&user_id=...`
- `GET /price-history/{product_id}`
- `GET /compare/{product_name}`

## Recommendation Engine Logic
High-level ranking flow:
1. vector retrieval (LangChain + Chroma)
2. filter by user preferences
3. use latest prices from `price_history`
4. score candidates with query relevance, preference match, discount, normalized price, and delivery penalty

Top 5 results include:
- product name
- platform
- price
- discount
- reason for recommendation


