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

## For Developers

**GitHub:** https://github.com/abdul-codes/healthyfood-recommendation
