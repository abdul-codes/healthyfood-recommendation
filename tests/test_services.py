import asyncio
import json
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy import delete, select

from app import services
from app.db import AsyncSessionLocal, NutritionCache, init_db
from app.models import RecommendationRequest, SearchType

SAMPLE_RESPONSE = {
    "recommended_foods": [
        {"name": "Moringa", "reason": "Supports blood sugar control"},
        {"name": "Beans", "reason": "High fibre and slow-release carbs"},
    ],
    "foods_to_avoid": [
        {"name": "Sugary drinks", "reason": "Spikes blood glucose"},
    ],
    "dietary_principles": [
        {"principle": "Low glycaemic index", "explanation": "Choose foods that digest slowly"},
    ],
}


def _make_fake_gemini(payload=SAMPLE_RESPONSE, error=None):
    """Build a fake google-genai client factory with an async generate_content."""
    text = json.dumps(payload) if payload is not None else None
    response = MagicMock()
    response.text = text
    generate = (
        AsyncMock(side_effect=error)
        if error is not None
        else AsyncMock(return_value=response)
    )
    client = MagicMock()
    client.aio.models.generate_content = generate
    return MagicMock(return_value=client), generate


def _run(coro):
    return asyncio.run(coro)


async def _reset_db():
    await init_db()
    async with AsyncSessionLocal() as db:
        await db.execute(delete(NutritionCache))
        await db.commit()


async def _count_cache_rows():
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(NutritionCache))
        return len(result.scalars().all())


@pytest.fixture(autouse=True)
def clean_database():
    _run(_reset_db())
    yield


def test_request_hash_is_deterministic_and_differs_by_field():
    base = RecommendationRequest(search_type=SearchType.CONDITION, value="diabetes")
    same = RecommendationRequest(search_type=SearchType.CONDITION, value="diabetes")
    other_value = RecommendationRequest(search_type=SearchType.CONDITION, value="hypertension")
    other_type = RecommendationRequest(search_type=SearchType.GOAL, value="diabetes")
    with_country = RecommendationRequest(
        search_type=SearchType.CONDITION, value="diabetes", country="Nigeria"
    )

    hashes = {
        services._get_request_hash(base),
        services._get_request_hash(same),
        services._get_request_hash(other_value),
        services._get_request_hash(other_type),
        services._get_request_hash(with_country),
    }
    assert services._get_request_hash(base) == services._get_request_hash(same)
    assert len(hashes) == 4
    assert len(services._get_request_hash(base)) == 64


def test_clean_json_response_extracts_fenced_json():
    raw = 'Here you go:\n```json\n{"recommended_foods": []}\n```\n'
    assert services._clean_json_response(raw) == '{"recommended_foods": []}'


def test_clean_json_response_passes_through_plain_json():
    raw = '  {"recommended_foods": []}  '
    assert services._clean_json_response(raw) == '{"recommended_foods": []}'


def test_cache_freshness_handles_naive_and_aware_timestamps():
    now = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)

    assert services._is_cache_fresh(now - timedelta(days=29), now) is True
    assert services._is_cache_fresh(
        (now - timedelta(days=29)).replace(tzinfo=None), now
    ) is True
    assert services._is_cache_fresh(now - timedelta(days=31), now) is False
    assert services._is_cache_fresh(
        (now - timedelta(days=31)).replace(tzinfo=None), now
    ) is False
    assert services._is_cache_fresh(None, now) is False
    assert services._is_cache_fresh(now - timedelta(days=1), now.replace(tzinfo=None)) is True


def test_cache_miss_calls_gemini_and_persists_result(monkeypatch):
    factory, generate = _make_fake_gemini()
    monkeypatch.setattr(services, "genai", factory)

    request = RecommendationRequest(
        search_type=SearchType.CONDITION, value="diabetes", country="Nigeria"
    )
    result = _run(services.get_recommendations(request))

    assert [f.name for f in result.recommended_foods] == ["Moringa", "Beans"]
    assert result.recommended_foods[0].reason == "Supports blood sugar control"
    assert [f.name for f in result.foods_to_avoid] == ["Sugary drinks"]
    assert result.dietary_principles[0].principle == "Low glycaemic index"

    assert generate.await_count == 1
    kwargs = generate.await_args.kwargs
    assert kwargs["model"] == "gemini-2.5-flash"
    assert kwargs["config"].response_mime_type == "application/json"
    prompt = kwargs["contents"].parts[0].text
    assert "diabetes" in prompt
    assert "Nigeria" in prompt
    assert "4 recommended foods" in prompt

    assert _run(_count_cache_rows()) == 1


def test_second_identical_request_serves_cache_without_gemini(monkeypatch):
    factory, generate = _make_fake_gemini()
    monkeypatch.setattr(services, "genai", factory)

    request = RecommendationRequest(search_type=SearchType.GOAL, value="weight loss")
    first = _run(services.get_recommendations(request))
    second = _run(services.get_recommendations(request))

    assert generate.await_count == 1
    assert second == first


def test_fresh_cache_row_with_naive_timestamp_is_a_hit(monkeypatch):
    request = RecommendationRequest(search_type=SearchType.COUNTRY, value="Nigeria")
    request_hash = services._get_request_hash(request)

    factory, generate = _make_fake_gemini(error=AssertionError("Gemini must not be called"))
    monkeypatch.setattr(services, "genai", factory)

    async def seed():
        async with AsyncSessionLocal() as db:
            db.add(
                NutritionCache(
                    request_hash=request_hash,
                    response=SAMPLE_RESPONSE,
                    last_updated=datetime.now(timezone.utc).replace(tzinfo=None)
                    - timedelta(days=5),
                )
            )
            await db.commit()

    _run(seed())

    result = _run(services.get_recommendations(request))
    assert generate.await_count == 0
    assert result.recommended_foods[0].name == "Moringa"


def test_expired_cache_entry_triggers_refresh(monkeypatch):
    request = RecommendationRequest(search_type=SearchType.CONDITION, value="anaemia")
    request_hash = services._get_request_hash(request)
    stale_response = {
        "recommended_foods": [{"name": "Old food", "reason": "stale"}],
        "foods_to_avoid": [],
        "dietary_principles": [],
    }
    fresh_response = {
        "recommended_foods": [{"name": "Spinach", "reason": "Rich in iron"}],
        "foods_to_avoid": [{"name": "Tea with meals", "reason": "Blocks iron absorption"}],
        "dietary_principles": [],
    }

    async def seed():
        async with AsyncSessionLocal() as db:
            db.add(
                NutritionCache(
                    request_hash=request_hash,
                    response=stale_response,
                    last_updated=datetime.now(timezone.utc) - timedelta(days=31),
                )
            )
            await db.commit()

    _run(seed())

    factory, generate = _make_fake_gemini(payload=fresh_response)
    monkeypatch.setattr(services, "genai", factory)

    result = _run(services.get_recommendations(request))

    assert generate.await_count == 1
    assert [f.name for f in result.recommended_foods] == ["Spinach"]
    assert [f.name for f in result.foods_to_avoid] == ["Tea with meals"]

    async def load_row():
        async with AsyncSessionLocal() as db:
            row = await db.get(NutritionCache, request_hash)
            return row.response, row.last_updated

    cached, last_updated = _run(load_row())
    assert cached["recommended_foods"][0]["name"] == "Spinach"
    assert services._is_cache_fresh(last_updated)


def test_gemini_failure_returns_empty_fallback_without_caching(monkeypatch):
    factory, _ = _make_fake_gemini(error=RuntimeError("Gemini is down"))
    monkeypatch.setattr(services, "genai", factory)

    request = RecommendationRequest(search_type=SearchType.GOAL, value="muscle gain")
    result = _run(services.get_recommendations(request))

    assert result.recommended_foods == []
    assert result.foods_to_avoid == []
    assert result.dietary_principles == []
    assert _run(_count_cache_rows()) == 0


def test_malformed_gemini_text_falls_back_to_empty_response(monkeypatch):
    factory, generate = _make_fake_gemini(payload=None)
    monkeypatch.setattr(services, "genai", factory)

    request = RecommendationRequest(search_type=SearchType.GOAL, value="energy")
    result = _run(services.get_recommendations(request))

    assert generate.await_count == 1
    assert result.recommended_foods == []
    assert _run(_count_cache_rows()) == 0


def test_fenced_gemini_response_is_parsed(monkeypatch):
    factory, generate = _make_fake_gemini(payload=SAMPLE_RESPONSE)
    fenced = f"```json\n{json.dumps(SAMPLE_RESPONSE)}\n```"
    generate.return_value.text = fenced
    monkeypatch.setattr(services, "genai", factory)

    request = RecommendationRequest(search_type=SearchType.CONDITION, value="diabetes")
    result = _run(services.get_recommendations(request))

    assert result.recommended_foods[0].name == "Moringa"
