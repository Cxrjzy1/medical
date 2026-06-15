import pytest

from app.agents.tools import place_search
from app.agents.tools.place_search import infer_place_intent, search_nearby_medical_places
from app.core.config import settings


@pytest.mark.asyncio
async def test_place_search_skips_when_api_key_is_missing(monkeypatch) -> None:
    monkeypatch.setattr(settings, "amap_api_key", "")

    result = await search_nearby_medical_places(
        location={"longitude": 118.78, "latitude": 32.04},
        intent="pharmacy",
    )

    assert result["enabled"] is False
    assert result["places"] == []
    assert result["map_image_url"] is None
    assert "AMAP_API_KEY" in result["reason"]


def test_place_intent_prefers_pharmacy_for_low_risk_otc_advice() -> None:
    intent = infer_place_intent(
        "low",
        {"type": "otc_reference"},
        {"primary": "全科医学科"},
    )

    assert intent == "pharmacy"


def test_place_intent_prefers_hospital_for_emergency() -> None:
    intent = infer_place_intent(
        "emergency",
        {"type": "avoid_self_medication"},
        {"primary": "急诊科"},
    )

    assert intent == "hospital"


@pytest.mark.asyncio
async def test_place_search_handles_amap_error_response(monkeypatch) -> None:
    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"status": "0", "info": "INVALID_USER_KEY"}

    class FakeClient:
        async def __aenter__(self) -> "FakeClient":
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def get(self, *args, **kwargs) -> FakeResponse:
            return FakeResponse()

    monkeypatch.setattr(settings, "amap_api_key", "fake-key")
    monkeypatch.setattr(place_search.httpx, "AsyncClient", lambda timeout: FakeClient())

    result = await search_nearby_medical_places(
        location={"longitude": 118.78, "latitude": 32.04},
        intent="hospital",
    )

    assert result["enabled"] is False
    assert result["places"] == []
    assert "INVALID_USER_KEY" in result["reason"]
