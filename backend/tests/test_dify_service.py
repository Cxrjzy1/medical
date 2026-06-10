import httpx
import pytest
from fastapi import HTTPException

from app.core.config import settings
from app.services.dify_service import DifyService


@pytest.mark.asyncio
async def test_dify_service_requires_api_key(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dify_api_key", "")

    with pytest.raises(HTTPException) as exc_info:
        await DifyService().chat_message(query="question", user="test-user")

    assert exc_info.value.status_code == 503
    assert exc_info.value.detail == "dify_api_key_not_configured"


@pytest.mark.asyncio
async def test_dify_service_maps_timeout(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dify_api_key", "test-key")

    async def fake_post(*args, **kwargs):
        raise httpx.TimeoutException("timeout")

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)

    with pytest.raises(HTTPException) as exc_info:
        await DifyService().chat_message(query="question", user="test-user")

    assert exc_info.value.status_code == 504
    assert exc_info.value.detail == "dify_request_timeout"


@pytest.mark.asyncio
async def test_dify_service_maps_http_status_error(monkeypatch) -> None:
    monkeypatch.setattr(settings, "dify_api_key", "test-key")

    async def fake_post(*args, **kwargs):
        request = httpx.Request("POST", "http://testserver/v1/chat-messages")
        return httpx.Response(500, request=request)

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)

    with pytest.raises(HTTPException) as exc_info:
        await DifyService().chat_message(query="question", user="test-user")

    assert exc_info.value.status_code == 502
    assert exc_info.value.detail["code"] == "dify_bad_response"
    assert exc_info.value.detail["status_code"] == 500

