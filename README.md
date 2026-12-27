# Portfolio Backend (Python / FastAPI)

Lightweight Python FastAPI backend powering the portfolio contact form via Gmail SMTP.

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Service info |
| `GET` | `/health` | Health check (`{"status": "UP"}`) |
| `POST` | `/api/contact` | Validates and sends a contact form message |

## Local Development

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Install dependencies
pip install -r requirements.txt
# Copy environment template and fill in values
Copy-Item .env.example .env
# Start server
uvicorn app.main:app --reload --port 8081
```

Interactive API docs are available at `http://localhost:8081/docs` (auto-disabled when `ENVIRONMENT=production`).

## Environment Variables

- `SMTP_HOST` — SMTP host (defaults to `smtp.gmail.com`)
- `SMTP_PORT` — SMTP port (defaults to `587`)
- `SMTP_USER` — Gmail address used to authenticate and send
- `SMTP_PASSWORD` — Gmail 16-character App Password
- `EMAIL_TO` — Destination inbox (defaults to `SMTP_USER`)
- `EMAIL_FROM` — Optional sender display header (defaults to `Portfolio Contact <SMTP_USER>`)
- `PORT` — Listening port (defaults to `8081` locally, `8080` in Docker)
- `ALLOWED_ORIGINS` — Optional comma-separated CORS origin override
