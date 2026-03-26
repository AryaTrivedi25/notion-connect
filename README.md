# Notion OAuth Integration via Nango

A production-ready OAuth integration layer connecting **Django** (user/session management) and **FastAPI** (API layer) with **Nango** as the OAuth proxy for **Notion**.

---

## Architecture

```
Notion_integration/
├── django_app/              # User management + connection_id storage
│   ├── core/                # Settings, root URLs, WSGI
│   └── notion_auth/         # Model, views, serializers, admin, migrations
├── fastapi_app/             # OAuth callback + token services
│   ├── main.py              # App entrypoint
│   ├── routes/oauth.py      # GET /oauth/callback
│   ├── services/
│   │   ├── nango_service.py # Token retrieval from Nango
│   │   └── notion_service.py# Token validation via Notion API
│   ├── utils/nango_client.py# Reusable Nango HTTP client (with retry)
│   └── models/schemas.py    # Pydantic v2 schemas
├── shared/
│   ├── config.py            # Centralised env var loader (pydantic-settings)
│   └── logging_config.py    # Structured JSON logging
├── tests/                   # Unit tests (no real HTTP calls)
├── .env.example
├── requirements_django.txt
├── requirements_fastapi.txt
└── pytest.ini
```

---

## Setup

### 1. Clone / navigate to the project

```powershell
cd d:\Internship_Work\Notion_integration
```

### 2. Create and activate a virtual environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
# Django
pip install -r requirements_django.txt

# FastAPI (in same or separate env)
pip install -r requirements_fastapi.txt
```

### 4. Configure environment variables

```powershell
Copy-Item .env.example .env
# Edit .env and set at minimum:
#   NANGO_SECRET_KEY=<your Nango secret>
#   DJANGO_SECRET_KEY=<a strong random key>
#   DJANGO_INTERNAL_SECRET=<same secret in both apps>
```

### 5. Apply Django migrations

```powershell
python django_app/manage.py migrate
```

### 6. Create a Django superuser (for testing)

```powershell
python django_app/manage.py createsuperuser
```

---

## Running the Services

### Django (port 8000)

```powershell
$env:DJANGO_SETTINGS_MODULE = "django_app.core.settings"
python django_app/manage.py runserver 8000
```

### FastAPI (port 8001)

```powershell
uvicorn fastapi_app.main:app --reload --port 8001
```

Interactive docs: http://localhost:8001/docs

---

## OAuth Flow

```
User → Django GET /auth/notion/connect
                    │
                    ▼ Returns connect URL
User →  https://api.nango.dev/connect/notion?connection_id=<uuid>
                    │
                    ▼ Nango handles OAuth with Notion
                    ▼ Nango stores token
FastAPI ← GET /oauth/callback?connection_id=<uuid>
    │
    ├── Validates connection_id with Django (internal, secret-gated)
    ├── Fetches token from Nango API (server-side only)
    ├── Validates token with Notion POST /v1/search
    └── Returns { valid, has_data, message } — token NEVER in response
```

---

## API Reference

### Django

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/auth/notion/connect` | Token/Session | Returns Nango OAuth URL |
| POST | `/auth/notion/validate-connection` | X-Internal-Secret header | Internal: validates connection_id |
| POST | `/api-token-auth/` | — | Obtain DRF auth token |

### FastAPI

| Method | Path | Description |
|--------|------|-------------|
| GET | `/oauth/callback?connection_id=<uuid>` | OAuth callback handler |
| GET | `/health` | Health check |

---

## Running Tests

```powershell
pytest tests/ -v
```

All tests are fully mocked — no real API credentials needed.

Expected output:
```
tests/test_nango_client.py::test_get_connection_success           PASSED
tests/test_nango_client.py::test_get_connection_auth_error_...    PASSED
tests/test_nango_client.py::test_get_connection_not_found_...     PASSED
tests/test_nango_client.py::test_get_connection_server_error_...  PASSED
tests/test_nango_service.py::test_get_connection_parses_...       PASSED
tests/test_nango_service.py::test_get_connection_missing_token_.. PASSED
tests/test_nango_service.py::test_get_connection_propagates_...   PASSED
tests/test_nango_service.py::test_access_token_excluded_...       PASSED
tests/test_notion_service.py::test_validate_token_valid_with_data PASSED
tests/test_notion_service.py::test_validate_token_valid_no_data   PASSED
tests/test_notion_service.py::test_validate_token_invalid_...     PASSED
tests/test_notion_service.py::test_validate_token_missing_...     PASSED
tests/test_notion_service.py::test_validate_token_network_error   PASSED
```

---

## Security Notes

- Access tokens are **never** logged or returned in API responses
- The `NangoConnectionData.access_token` field has `exclude=True` (Pydantic)
- Inter-service Django ↔ FastAPI calls use a shared secret (`X-Internal-Secret` header)
- Set `DJANGO_DEBUG=False` in production (disables Swagger UI and relaxes CORS)

---

## Extension Points for Next Steps

| Feature | Where to extend |
|---------|----------------|
| Fetch Notion pages | `NotionService` — add `search_pages()`, `list_databases()` |
| Store tokens in Supabase | `NangoService.get_connection()` — add persistence call |
| Background sync | Create `fastapi_app/tasks/` with APScheduler or Celery |
| Next.js frontend | Hit `GET /auth/notion/connect` to get the Nango URL, redirect user |
| AI processing | Add `fastapi_app/services/ai_service.py` post-parse step |
