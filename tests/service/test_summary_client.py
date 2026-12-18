import pytest
from types import SimpleNamespace
from app.services.summary_client import RealSummaryClient, SummaryUnavailable


@pytest.mark.asyncio
async def test_empty_claude_response_raises_summary_unavailable(monkeypatch):
    client = RealSummaryClient(api_key="test-key", model="test-model")

    async def fake_create(**kwargs):
        return SimpleNamespace(content=[])  # Claude answered, but with no text blocks

    monkeypatch.setattr(client.client.messages, "create", fake_create)   # no network: the real call is replaced

    with pytest.raises(SummaryUnavailable):
        await client.summarize({"habits": []})