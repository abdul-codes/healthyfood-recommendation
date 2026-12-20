from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.models import (
    DietaryPrinciple,
    FoodItem,
    FoodRecommendationResponse,
    RecommendationRequest,
    SearchType,
)


@pytest.fixture
def client(monkeypatch):
    async def noop_init_db():
        return None

    monkeypatch.setattr(main_module, "init_db", noop_init_db)
    with TestClient(main_module.app) as test_client:
        yield test_client


def test_root_returns_welcome_message(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the Healthy Food Recommender API"}


def test_recommendations_rejects_empty_value(client, monkeypatch):
    mocked = AsyncMock()
    monkeypatch.setattr(main_module, "get_recommendations", mocked)

    response = client.post(
        "/recommendations",
        json={"search_type": "condition", "value": ""},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "The 'value' field cannot be empty."
    mocked.assert_not_awaited()


def test_recommendations_requires_value_and_valid_search_type(client):
    missing_value = client.post("/recommendations", json={"search_type": "condition"})
    bad_type = client.post(
        "/recommendations", json={"search_type": "astrology", "value": "diabetes"}
    )

    assert missing_value.status_code == 422
    assert bad_type.status_code == 422


def test_recommendations_returns_service_result(client, monkeypatch):
    expected = FoodRecommendationResponse(
        recommended_foods=[FoodItem(name="Moringa", reason="Blood sugar support")],
        foods_to_avoid=[FoodItem(name="Soda", reason="High sugar")],
        dietary_principles=[
            DietaryPrinciple(principle="Low GI", explanation="Slow-release energy")
        ],
    )
    mocked = AsyncMock(return_value=expected)
    monkeypatch.setattr(main_module, "get_recommendations", mocked)

    response = client.post(
        "/recommendations",
        json={
            "search_type": "goal",
            "value": "weight loss",
            "country": "Nigeria",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "recommended_foods": [{"name": "Moringa", "reason": "Blood sugar support"}],
        "foods_to_avoid": [{"name": "Soda", "reason": "High sugar"}],
        "dietary_principles": [
            {"principle": "Low GI", "explanation": "Slow-release energy"}
        ],
    }

    mocked.assert_awaited_once()
    request = mocked.await_args.args[0]
    assert isinstance(request, RecommendationRequest)
    assert request.search_type == SearchType.GOAL
    assert request.value == "weight loss"
    assert request.country == "Nigeria"


def test_recommendations_maps_unexpected_errors_to_500(client, monkeypatch):
    mocked = AsyncMock(side_effect=RuntimeError("Gemini is down"))
    monkeypatch.setattr(main_module, "get_recommendations", mocked)

    response = client.post(
        "/recommendations",
        json={"search_type": "condition", "value": "diabetes"},
    )

    assert response.status_code == 500
    assert response.json()["detail"] == "Gemini is down"
