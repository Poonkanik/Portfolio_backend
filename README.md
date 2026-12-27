# Portfolio Backend (Python / FastAPI)

Lightweight Python FastAPI backend powering the portfolio contact form via the free [Resend](https://resend.com/) HTTPS API (works on Render free tier without outbound SMTP).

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

- `RESEND_API_KEY` — Resend API key
- `EMAIL_TO` — Destination inbox (`poonkanikannan@gmail.com`)
- `EMAIL_FROM` — Verified Resend sender (defaults to `Portfolio Contact <onboarding@resend.dev>`)
- `PORT` — Listening port (defaults to `8081` locally, `8080` in Docker)
- `ALLOWED_ORIGINS` — Optional comma-separated CORS origin override
