# Dementia Tracker v1

Dementia Tracker v1 is a dedicated support application designed for caregivers providing home care for dementia patients. This project leverages FastAPI to provide a modern, high-performance backend infrastructure for tracking, management, and daily journaling. It also generates a monthly AI summary of a patient's records for their doctor, using Anthropic's Claude API with privacy-first data handling.

## Live Demo

You can try out the fully functional, cloud-deployed version of the application here:
**[https://dementia-tracker.fastapicloud.dev/](https://dementia-tracker.fastapicloud.dev/)**

*Explore the API interactively at [/docs](https://dementia-tracker.fastapicloud.dev/docs).*

## Monthly AI Summary (LLM)

The API includes a caregiver-facing endpoint that uses Anthropic's Claude API to summarise one month of a patient's dementia-care records for the patient's doctor.

### Endpoint

```http
GET /api/v1/patients/{patient_id}/summary?month=YYYY-MM
```

- **Authentication & authorization:** Requires an authenticated user assigned to the patient as a caregiver. Unassigned caregivers receive HTTP `403` (`"You are not assigned to this patient"`).
- **`month` query parameter (optional):** Calendar month in `YYYY-MM` format, evaluated in the `Europe/Istanbul` timezone (`start <= created_at < end`). Defaults to the current month in `Europe/Istanbul` when omitted.
- **Data scope:** `notes` and `journals` are filtered to the requested month. `habits` and `medications` are not date-filtered and are included in full.

#### Response Shape

```json
{
  "patient": { "first_name": "...", "last_name": "..." },
  "emergency_contacts": [],
  "month": "YYYY-MM",
  "data": {
    "habits": [],
    "medications": [],
    "notes": [],
    "journals": []
  },
  "summary": "Generated summary text (or null on failure)",
  "summary_error": null
}
```

### Configuration

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `ANTHROPIC_API_KEY` | No | `None` | Anthropic API key. When unset or empty, the app uses `FakeSummaryClient` (no network calls, no API cost). |
| `ANTHROPIC_MODEL` | No | `claude-haiku-5-5` | Claude model passed to `RealSummaryClient`. |

When `ANTHROPIC_API_KEY` is not configured, the endpoint returns a deterministic placeholder string:

```text
Fake summary: {habits} habits, {medications} medications, {notes} notes, {journals} journals
```

### Privacy & Data Handling

Before sending data to Claude, `SummaryService` strips internal identifiers and omits direct identity fields:

- **Sent to the LLM:** the month (e.g. `2026-12`) and the four record lists (habits, medications, notes, journals). Nothing else.
- **Stripped from LLM payload & `data`:** `id`, `user_id`, and `author_id` are removed from every habit, medication, note, and journal entry.
- **Excluded from LLM payload:** `patient` (`first_name`, `last_name`) and `emergency_contacts` are never sent to the LLM; they are fetched separately and attached only to the API response.
- **Unicode preservation:** Payloads are serialized with `ensure_ascii=False` so non-ASCII characters (such as Turkish `ç`, `ş`, `ğ`) remain intact.

### Prompting & Grounding

The system prompt instructs Claude to write short sections covering **Habits**, **Medications**, **Notes**, **Journals**, and **Points for the doctor**, using only the provided data. It explicitly prohibits inventing diagnoses, dosages, or unstated causes, asks the model to flag missing or unclear details, and directs it to recommend obtaining more information from the caregiver when further explanation is needed.

### Reliability & Error Handling

- **Client reuse & limits:** The real client (and the `AsyncAnthropic` connection pool inside it) is built once per `(api_key, model)` pair via `@lru_cache`, so HTTP connections are reused, and a new key or model builds a fresh client. Requests use `max_tokens=1024`, `timeout=6`, and `max_retries=1` (12 s worst-case wait).
- **Graceful degradation:** If the Claude API fails or returns no text blocks, the error is logged and the endpoint still returns HTTP `200` with `patient`, `emergency_contacts`, `month`, and `data`, setting `"summary": null` and `"summary_error": "Summary could not be generated."`.

### Testing

An autouse fixture (`no_real_llm` in `tests/conftest.py`) sets `settings.ANTHROPIC_API_KEY = None`, so the test suite never calls the live Anthropic API. LLM-specific coverage lives in:

- `tests/api/test_summary.py` — authorization, month filtering, privacy checks (ensuring patient names and IDs are not sent to the LLM), month forwarding, and graceful failure handling.
- `tests/service/test_summary_client.py` — handling of empty Claude responses.

### Known Limitations

- Free-text notes may contain names a caregiver typed, which would reach the LLM.
- An invalid `month` (like `2026-13`) currently returns a 500, not a 422.
- The summary is generated inside the request, so it can take up to 12 s in the worst case.
- Doctors and family members can't access summaries directly yet.

## Quick Start

### Prerequisites

- Python 3.14+
- FastAPI
- Docker (optional)
- Make (optional)

### Local Installation

1. **Setup Environment**:

   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install Dependencies**:

   The project utilizes pip-tools for dependency management. Install dependencies via the lockfile:

   ```bash
   pip install -r requirements.txt
   ```

3. **Database Setup**:

   Before running the application, configure your local database:
   - Create a copy of the `.env.example` file and rename it to `.env`.
   - Ensure you have a running PostgreSQL instance matching the `DATABASE_URL` credentials defined in your `.env` file.
   - Run the initial migrations to construct the database schema using Alembic:

     ```bash
     alembic upgrade head
     ```

4. **Run Application**:

   ```bash
   python -m uvicorn app.main:app --reload
   ```

   Access the server at `http://localhost:8000`.

## Docker Usage

This project is fully containerized for consistent development and deployment environments.

### Build and Run

```bash
# Build the image
docker build -t dementia-tracker-v1 .

# Run the container
docker run -p 8000:8000 dementia-tracker-v1
```

### Health Check

Once running, you can verify the system status at:
`http://localhost:8000/api/v1/status/health`

## Project Structure

- `app/main.py`: Main FastAPI application entry point.
- `app/api/routers/`: Modular route handlers (e.g., users, journals, reminders).
- `app/services/`: Core business logic layer.
- `app/db/crud/`: Data access layer for database operations.
- `app/db/models/`: SQLAlchemy database models.
- `app/schemas/`: Pydantic data models for validation and serialization.
- `app/core/`: Application settings and configuration.
- `docs/`: Sphinx documentation source files.
- `tests/`: Automated integration and unit test suite.

## Documentation

The project uses Sphinx to generate HTML documentation from Python docstrings. To build the documentation locally:

```bash
cd docs
.\make.bat html  # On Windows
make html        # On Linux/macOS
```

The generated documentation can be viewed by opening `docs/build/html/index.html` in a web browser.

## Testing

The project includes an automated integration test suite utilizing `pytest` and `pytest-asyncio`. Tests execute against a dynamically generated test database to ensure complete isolation.

### Run Tests

Execute the full test suite from the root directory:

```bash
pytest
```

## Demo Data

Start the app locally, then on an empty local database run:

    python scripts/seed_demo_data.py

It creates demo users, care assignments, habits and medications through the API,
so every record passes the same validation and access rules as real data.

## Available Commands (Makefile)

If you have `make` installed, you can use the following shortcuts:

- `make install`: Install dependencies from requirements.txt.
- `make run`: Launch the FastAPI server with hot-reload.
- `make build`: Build the Docker image.
- `make docker-run`: Run the application within a Docker container.
- `make test`: Execute the full integration and unit test suite.
- `make clean`: Remove build artifacts (`build`, `dist`, `.egg-info`).

---
*Developed with a focus on supporting home care for dementia patients.*
