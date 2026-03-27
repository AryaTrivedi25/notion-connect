# Notion OAuth Integration via Nango

A production-ready OAuth integration layer connecting **Django** (user/session management, API endpoints) with **Nango** as the OAuth proxy for **Notion**.

---

## Architecture

```
Notion_integration/
├── django_app/              # Core backend application
│   ├── core/                # Settings, root URLs, WSGI
│   └── notion_auth/         # Complete Notion OAuth implementation
│       ├── models.py        # NotionConnection (Nango connection mapping)
│       ├── views.py         # OAuth callback, connect URLs, API endpoints
│       ├── urls.py          # /auth/notion/, /oauth/, /notion/ paths
│       ├── services/        # Logic: NotionService, SupabaseService
│       └── utils/           # Sync NangoClient (requests-based)
├── frontend/                # Next.js React frontend
│   └── lib/api.ts           # Typed API client calling Django backend
├── tests/                   # Pytest suite with mock HTTP calls
├── .env                     # Server environment variables
├── requirements_django.txt  # Python dependencies
└── pytest.ini               # Test configuration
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
pip install -r requirements_django.txt
```

### 4. Configure environment variables

```powershell
Copy-Item .env.example .env
# Edit .env and set at minimum:
#   NANGO_SECRET_KEY=<your Nango secret>
#   DJANGO_SECRET_KEY=<a strong random key>
```

### 5. Apply Django migrations

```powershell
python django_app/manage.py migrate
```

### 6. Create a Django superuser (optional)

```powershell
python django_app/manage.py createsuperuser
```

---

## Running the Services

### Django Backend (port 8000)

```powershell
$env:DJANGO_SETTINGS_MODULE = "django_app.core.settings"
python django_app/manage.py runserver 8000
```

### Frontend (Next.js - port 3000)

```powershell
cd frontend
npm install
npm run dev
```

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
Django ← GET /oauth/callback?connection_id=<uuid>
    │
    ├── Validates connection_id from local DB
    ├── Validates token with Notion POST /v1/search (via Nango proxy)
    └── Returns { valid, has_data, message } — token NEVER in response
```

---

## API Reference

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| GET | `/auth/notion/connect` | Token/Session | Returns Nango connect token and Django connection ID |
| POST | `/auth/notion/save-connection-id` | Token/Session | Saves assigned Nango connection ID to user profile |
| GET | `/oauth/callback?connection_id=<uuid>` | None | OAuth callback handler that validates connection via Nango proxy |
| GET | `/notion/fetch-notion-data` | Token/Session | Proxies requests to Notion API and syncs documents to Supabase |
| GET | `/notion/documents` | Token/Session | Retrieves cached Notion documents straight from Supabase |
| POST | `/api-token-auth/` | None | Obtain DRF auth token for user sessions |
| GET | `/health` | None | Service liveness probe |

---

## Running Tests

```powershell
pytest tests/ -v
```

All tests are fully mocked (using the `responses` library) — no real API credentials needed and no external network traffic occurs.

Expected output:
```
tests/test_nango_client.py::test_get_connection_success           PASSED
...
tests/test_notion_service.py::test_validate_token_valid_with_data PASSED
...
tests/test_supabase_service.py::test_upsert_documents_multiple    PASSED
...
============================= 20 passed in 1.54s ==============================
```

---

## Security Notes

- Access tokens are **never** logged, retrieved by Django, or returned in API responses.
- The `NangoClient` exclusively uses Nango's `/proxy` endpoints, where Nango injects the token server-side.
- Set `DJANGO_DEBUG=False` in production (disables loose CORS routing).
