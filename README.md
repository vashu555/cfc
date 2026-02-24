# CFC Backend

FastAPI backend + single-page frontend for Client First Capital.

This app currently supports:
- OTP-based authentication (email via SMTP, phone OTP in backend console)
- Customer and Introducer dashboards
- Signup flow with profile completion
- HubSpot contact prefill and sync during signup
- Local SQLite storage

## Project Docs
- Detailed developer onboarding: `docs/DEVELOPER_ONBOARDING.md`

## Tech Stack
- Backend: FastAPI, SQLAlchemy
- Frontend: Vanilla JS + Tailwind CDN (`web-frontend/index.HTML`)
- Database: SQLite (`cfc.db`)
- Integrations: SMTP, HubSpot CRM API

## Quick Start
1. Create and activate virtual environment:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:
```powershell
pip install -r requirements.txt
```

3. Create `.env` from `.env.example` and fill required values.

4. Run server:
```powershell
uvicorn app.main:app --reload
```

5. Open:
- App: `http://127.0.0.1:8000/`
- API docs: `http://127.0.0.1:8000/docs`

## Environment Variables
See `.env.example` for the full list. Critical variables:
- SMTP: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`
- HubSpot: `HUBSPOT_ACCESS_TOKEN`
- App: `DATABASE_URL`, `SECRET_KEY`

## Current Security Notes
- Customer/Introducer dashboards are token-protected.
- Superadmin endpoints are currently not protected and should be secured before production.
- Session tokens and OTP state are in-memory (non-persistent).
