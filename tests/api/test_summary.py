import pytest
from httpx import AsyncClient
from app.main import app
from app.services.summary_client import get_summary_client, SummaryUnavailable


@pytest.mark.asyncio
async def test_assigned_caregiver_gets_summary(client: AsyncClient, caregiver_with_patient: dict):
    auth_headers = caregiver_with_patient["auth_headers"]
    patient_id = caregiver_with_patient["patient_id"]
    read_response = await client.get(f"/api/v1/patients/{patient_id}/summary", headers=auth_headers)
    assert read_response.status_code == 200, read_response.json()

@pytest.mark.asyncio
async def test_unassigned_caregiver_is_refused(client: AsyncClient, caregiver_with_patient: dict):
    auth_headers = caregiver_with_patient["auth_headers"]

    # A second patient who is NOT assigned to this caregiver
    other = {
        "first_name": "Other", "last_name": "Patient", "role": "patient",
        "email": "unassigned_summary_patient@example.com", "password": "securepassword123",
    }
    other_response = await client.post("/api/v1/users/create", json=other)
    assert other_response.status_code == 201
    other_patient_id = other_response.json()["id"]

    read_response = await client.get(f"/api/v1/patients/{other_patient_id}/summary", headers=auth_headers)
    assert read_response.status_code == 403
    assert read_response.json()["detail"] == "You are not assigned to this patient"

@pytest.mark.asyncio
async def test_summary_counts_the_patients_habits(
    client: AsyncClient, caregiver_with_patient: dict, habit_mock_data: dict
):
    auth_headers = caregiver_with_patient["auth_headers"]
    patient_id = caregiver_with_patient["patient_id"]

    habit_data = {**habit_mock_data, "user_id": patient_id}
    response_habit = await client.post(
            "/api/v1/habit",
            json=habit_data,
            headers=auth_headers
        )
    assert response_habit.status_code == 201
    
    read_response = await client.get(f"/api/v1/patients/{patient_id}/summary", headers=auth_headers)
    assert read_response.status_code == 200, read_response.json()
    assert "1 habits" in read_response.json()["summary"]

@pytest.mark.asyncio
async def test_summary_counts_the_patients_medications(
    client: AsyncClient, caregiver_with_patient: dict, medication_mock_data: dict
):
    auth_headers = caregiver_with_patient["auth_headers"]
    patient_id = caregiver_with_patient["patient_id"]

    medication_data = {**medication_mock_data, "user_id": patient_id}
    response_medication = await client.post(
            "/api/v1/medication",
            json=medication_data,
            headers=auth_headers
        )
    assert response_medication.status_code == 201
    
    read_response = await client.get(f"/api/v1/patients/{patient_id}/summary", headers=auth_headers)
    assert read_response.status_code == 200, read_response.json()
    assert "1 medications" in read_response.json()["summary"]

@pytest.mark.asyncio
async def test_summary_counts_the_patients_notes(
    client: AsyncClient, caregiver_with_patient: dict, note_mock_data: dict
):
    auth_headers = caregiver_with_patient["auth_headers"]
    patient_id = caregiver_with_patient["patient_id"]

    note_data = {**note_mock_data, "user_id": patient_id}
    response_note = await client.post(
            "/api/v1/note",
            json=note_data,
            headers=auth_headers
        )
    assert response_note.status_code == 201
    
    read_response = await client.get(f"/api/v1/patients/{patient_id}/summary", headers=auth_headers)
    assert read_response.status_code == 200, read_response.json()
    assert "1 notes" in read_response.json()["summary"]

@pytest.mark.asyncio
async def test_summary_counts_the_patients_journals(
    client: AsyncClient, caregiver_with_patient: dict, journal_mock_data: dict
):
    auth_headers = caregiver_with_patient["auth_headers"]
    patient_id = caregiver_with_patient["patient_id"]

    journal_data = {**journal_mock_data, "user_id": patient_id}
    response_journal = await client.post(
            "/api/v1/journal",
            json=journal_data,
            headers=auth_headers
        )
    assert response_journal.status_code == 201
    
    read_response = await client.get(f"/api/v1/patients/{patient_id}/summary", headers=auth_headers)
    assert read_response.status_code == 200, read_response.json()
    assert "1 journals" in read_response.json()["summary"]

@pytest.mark.asyncio
async def test_summary_month_filter_excludes_notes_from_other_months(
    client: AsyncClient, caregiver_with_patient: dict, note_mock_data: dict
):
    auth_headers = caregiver_with_patient["auth_headers"]
    patient_id = caregiver_with_patient["patient_id"]

    note_data = {**note_mock_data, "user_id": patient_id}
    response_note = await client.post(
                "/api/v1/note",
                json=note_data,
                headers=auth_headers
            )
    assert response_note.status_code == 201

    read_response = await client.get(f"/api/v1/patients/{patient_id}/summary?month=2000-01", headers=auth_headers)
    assert read_response.status_code == 200, read_response.json()
    assert "0 notes" in read_response.json()["summary"]

@pytest.mark.asyncio
async def test_summary_response_includes_patient_and_source_data(
    client: AsyncClient, caregiver_with_patient: dict
):
    auth_headers = caregiver_with_patient["auth_headers"]
    patient_id = caregiver_with_patient["patient_id"]

    response = await client.get(f"/api/v1/patients/{patient_id}/summary?month=2026-12", headers=auth_headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["patient"]["first_name"] == "Simple"
    assert body["patient"]["last_name"] == "User"
    assert "emergency_contacts" in body
    assert body["month"] == "2026-12"
    assert "habits" in body["data"]


class SpySummaryClient:
    """A fake LLM client that remembers what it was given."""
    def __init__(self):
        self.received: dict | None = None

    async def summarize(self, data: dict) -> str:
        self.received = data          # remember exactly what "the LLM" saw
        return "spy summary"

    
class FailingSummaryClient:
    """A fake LLM client that always fails, like Claude being down."""

    async def summarize(self, data: dict) -> str:
        raise SummaryUnavailable("Claude is down")

@pytest.mark.asyncio
async def test_llm_never_receives_patient_names(
    client: AsyncClient, caregiver_with_patient: dict, habit_mock_data: dict
):
    auth_headers = caregiver_with_patient["auth_headers"]
    patient_id = caregiver_with_patient["patient_id"]

    # Give the patient some data, so the LLM receives something real
    habit_data = {**habit_mock_data, "user_id": patient_id}
    habit_response = await client.post("/api/v1/habit", json=habit_data, headers=auth_headers)
    assert habit_response.status_code == 201

    spy = SpySummaryClient()
    app.dependency_overrides[get_summary_client] = lambda:spy

    try:
        response = await client.get(f"/api/v1/patients/{patient_id}/summary", headers=auth_headers)
        assert response.status_code == 200, response.text
        assert spy.received is not None
        assert "Simple" not in str(spy.received)
        assert patient_id not in str(spy.received)
        body = response.json()
        assert body["patient"]["first_name"] == "Simple"
    finally:
        app.dependency_overrides.pop(get_summary_client, None)


@pytest.mark.asyncio
async def test_llm_receives_the_month(
    client: AsyncClient, caregiver_with_patient: dict, habit_mock_data: dict
):
    auth_headers = caregiver_with_patient["auth_headers"]
    patient_id = caregiver_with_patient["patient_id"]

    # Give the patient some data, so the LLM receives something real
    habit_data = {**habit_mock_data, "user_id": patient_id}
    habit_response = await client.post("/api/v1/habit", json=habit_data, headers=auth_headers)
    assert habit_response.status_code == 201

    spy = SpySummaryClient()
    app.dependency_overrides[get_summary_client] = lambda:spy

    try:
        response = await client.get(f"/api/v1/patients/{patient_id}/summary?month=2026-12", headers=auth_headers)
        assert response.status_code == 200, response.text
        assert spy.received is not None
        assert spy.received["month"] == "2026-12"
        assert "Simple" not in str(spy.received)
        assert patient_id not in str(spy.received)
        body = response.json()
        assert body["patient"]["first_name"] == "Simple"
    finally:
        app.dependency_overrides.pop(get_summary_client, None)


@pytest.mark.asyncio
async def test_summary_failure_still_returns_data(
    client: AsyncClient, caregiver_with_patient: dict, habit_mock_data: dict
):
    auth_headers = caregiver_with_patient["auth_headers"]
    patient_id = caregiver_with_patient["patient_id"]
    habit_data = {**habit_mock_data, "user_id": patient_id}
    habit_response = await client.post("/api/v1/habit", json=habit_data, headers=auth_headers)
    assert habit_response.status_code == 201

    failing = FailingSummaryClient()
    app.dependency_overrides[get_summary_client] = lambda: failing

    try:
        response = await client.get(f"/api/v1/patients/{patient_id}/summary", headers=auth_headers)
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["summary"] is None
        assert len(body["data"]["habits"]) == 1
        assert body["summary_error"] == "Summary could not be generated."
    finally:
        app.dependency_overrides.pop(get_summary_client, None)