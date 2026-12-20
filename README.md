# Healthy Food Recommender

Get AI-powered food recommendations based on health conditions, fitness goals, or country-specific diets.

## Live App

Frontend: https://healthyfood-recommendation.vercel.app/

Get personalized food recommendations in seconds.

## What You Can Do

### Search by Health Condition
Find foods that work for specific health issues like diabetes, hypertension, or allergies.

### Search by Health Goal
Get recommendations for fitness objectives like weight loss, muscle building, or improved energy.

### Search by Country
Discover traditional foods and cuisines from different regions and cultures.

## Key Features

- AI-Powered: Uses Google Gemini 2.5 Flash for intelligent, personalized food suggestions
- Country-Aware: Considers locally available foods when you specify your country
- Smart Caching: Faster responses and reduced API costs with 30-day cache
- Clear Guidance: Helpful descriptions and examples guide your search
- Three Search Modes: Choose what fits your needs

## How It Works

1. Select a search type (condition, goal, or country)
2. Enter your query with helpful examples shown
3. Get instant recommendations for foods to eat and avoid
4. See dietary principles for your specific situation

## Quick Start

### Try It Now

Visit https://healthyfood-recommendation.vercel.app/ to get started immediately.

### Run Locally

**Backend** (Terminal 1) — from the repo root:

```bash
pip install -r requirements.txt
export GEMINI_API_KEY=your_api_key
uvicorn app.main:app --reload
```

**Frontend** (Terminal 2):

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 to use the app locally.

### Configuration

| Variable | Purpose |
| --- | --- |
| `GEMINI_API_KEY` | Required — Google Gemini API key |
| `VITE_API_URL` | Frontend API base URL (defaults to `http://localhost:8000`) |
| `DATABASE_URL` | Optional SQLAlchemy async URL (defaults to a local SQLite cache file) |

Interactive API docs (Swagger UI) are served by FastAPI at `/docs` when the backend is running.

## Tech Stack

**Backend:** FastAPI + SQLAlchemy (async) + SQLite cache + Google Gemini (google-genai)

**Frontend:** React 19 + TypeScript + Vite + Tailwind CSS + Radix UI

### Caching

Responses are cached in the `nutrition_cache` table keyed by a SHA-256 hash of the request (`search_type`, `value`, `country`) for **30 days**. Cache freshness comparisons normalise SQLite's naive timestamps to UTC so cached entries are actually reused; expired or missing entries call Gemini again and overwrite the cached row. If Gemini fails or returns unusable JSON, the endpoint falls back to an empty recommendation set instead of erroring.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

16 pytest tests run against an isolated temporary SQLite database with the Gemini client mocked — no API key or network calls needed:

- **Services** — request hash stability/uniqueness, JSON-fence cleaning, naive/aware cache freshness, cache miss → Gemini call + persisted row, identical second request served from cache (Gemini called once), fresh naive-timestamp cache hit, expired entry refresh, malformed Gemini output and API failure fallbacks.
- **API** — root endpoint, empty `value` → 400, missing `value` / invalid `search_type` → 422, successful response shape and request forwarding, service error → 500.

## For Developers

**GitHub:** https://github.com/abdul-codes/healthyfood-recommendation
