"""
Contract-level tests for API request/response shapes.

These run against a live app instance with a real test database
(set TEST_DATABASE_URL, run `python scripts/init_db.py` against it first).
Marked so they can be skipped in environments without a DB available.
"""
import os

import pytest
from httpx import ASGITransport, AsyncClient

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"), reason="TEST_DATABASE_URL not set; skipping DB-backed API tests"
)


@pytest.fixture
async def client():
    from app.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.asyncio
async def test_create_session_returns_expected_shape(client):
    resp = await client.post("/sessions", json={"user_id": "tester"})
    assert resp.status_code == 201
    body = resp.json()
    assert "id" in body
    assert body["user_id"] == "tester"


@pytest.mark.asyncio
async def test_get_nonexistent_session_returns_structured_404(client):
    resp = await client.get("/sessions/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404
    body = resp.json()
    assert "error" in body
    assert body["error"]["code"] == "session_not_found"


@pytest.mark.asyncio
async def test_chat_on_missing_session_returns_404(client):
    resp = await client.post(
        "/chat",
        json={"session_id": "00000000-0000-0000-0000-000000000000", "message": "hi"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_health_endpoint_reports_expected_fields(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert set(["status", "database", "llm_provider", "llm_model", "llm_reachable"]).issubset(body)
