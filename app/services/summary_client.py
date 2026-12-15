# Protocol: any class with an async summarize() counts as a SummaryClient.
import json
from typing import Protocol
from anthropic import AsyncAnthropic
from app.core.settings import settings
from anthropic.types import TextBlock
from anthropic import AsyncAnthropic, APIError


class SummaryUnavailable(Exception):
    """Raised when the summary could not be generated, for any reason."""

SYSTEM_PROMPT = (
    "You summarise one month of dementia-care records for the patient's doctor. "
    "Use only the provided data. Do not suggest reasons, explanations, or diagnoses that are not present in the data! Never include fabricated information regarding facts, diagnoses, or dosages. "
    "If any information is missing or unclear, please note it. "
    "If a situation requires further explanation, recommend obtaining more information 'from the caregiver'. "
    "Write short sections: Habits, Medications, Notes, Journals, then 'Points for the doctor'. "
)


class SummaryClient(Protocol):
    """Anything with an async summarize() counts as a SummaryClient."""
    async def summarize(self, data: dict) -> str: ...


class FakeSummaryClient:
    """Used in tests and without an API key: no network, no cost, same answer every time."""
    async def summarize(self, data: dict) -> str:
        habits = len(data.get("habits", []))
        medications = len(data.get("medications", []))
        notes = len(data.get("notes", []))
        journals = len(data.get("journals", []))
        return f"Fake summary: {habits} habits, {medications} medications, {notes} notes, {journals} journals"


class RealSummaryClient:
    """Calls the Claude API. Used only when ANTHROPIC_API_KEY is set."""

    def __init__(self, api_key: str, model: str):
        self.client = AsyncAnthropic(api_key=api_key)
        self.model = model

    async def summarize(self, data: dict) -> str:
        try:
            message = await self.client.messages.create(
                model=self.model,
                max_tokens=1024,  # caps the answer's length, and so the cost per call
                system=SYSTEM_PROMPT,
                # ensure_ascii=False keeps Turkish letters (ç, ş, ğ) readable
                messages=[{"role": "user", "content": json.dumps(data, ensure_ascii=False)}],
            )
        except APIError as e:
            raise SummaryUnavailable("Claude API call failed") from e
        texts = [block.text for block in message.content if isinstance(block, TextBlock)]
        return "".join(texts)


def get_summary_client() -> SummaryClient:
    """FastAPI dependency: the real client when a key is configured, otherwise the fake one."""
    if settings.ANTHROPIC_API_KEY:
        return RealSummaryClient(api_key=settings.ANTHROPIC_API_KEY, model=settings.ANTHROPIC_MODEL)
    return FakeSummaryClient()

