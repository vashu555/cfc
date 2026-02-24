# CFC Backend + Frontend Onboarding

## 1) Project Overview
This project is a single FastAPI backend serving a single-page frontend (`web-frontend/index.HTML`).

Core responsibilities:
- OTP-based auth (email via SMTP, phone OTP shown in backend console).
- Role-based dashboards (`customer`, `introducer`).
- Signup flow with profile completion.
- HubSpot CRM sync during signup.
- Local SQLite persistence (`cfc.db`).

---

## 2) Repository Structure
Key files and folders:

- `app/main.py`
  - FastAPI app entrypoint.
  - Serves frontend on `/`.
  - Registers routers.
- `app/core/config.py`
  - Environment-driven settings.
- `app/db/session.py`
  - SQLAlchemy engine/session.
  - Runtime SQLite migration helper for newly added columns.
- `app/models/user.py`
  - ORM models: `User`, `Lead`.
- `app/api/v1/endpoints/auth.py`
  - OTP send/verify, signup completion, HubSpot prefill/upsert.
- `app/api/v1/endpoints/customer.py`
  - Customer dashboard (token-protected).
- `app/api/v1/endpoints/introducer.py`
  - Introducer dashboard/leads (token-protected).
- `app/api/v1/endpoints/admin.py`
  - Superadmin operations (currently not token-protected).
- `app/services/otp.py`
  - OTP generation/send/verify + signup-email verification state.
- `app/services/hubspot.py`
  - HubSpot contact search/create/update/upsert.
- `app/services/session_auth.py`
  - In-memory bearer token session store and auth dependency.
- `web-frontend/index.HTML`
  - Full frontend UI + JS logic (landing, auth, dashboards, superadmin).

---

## 3) Runtime Architecture

## Backend
- Framework: FastAPI
- ORM: SQLAlchemy
- DB: SQLite (`cfc.db`)
- Email: SMTP (configured through `.env`)
- CRM: HubSpot REST APIs
- Session: in-memory bearer tokens

## Frontend
- Single HTML file with:
  - Tailwind CDN
  - Lucide icons
  - Vanilla JS state machine for views and auth flow

---

## 4) Data Model

## `users` table
- `id` (PK)
- `identifier` (unique) -> current login identifier, primarily email
- `first_name`
- `last_name`
- `phone_number` (unique)
- `role` (`customer` or `introducer`)
- `referral_code` (for introducer)
- `aum`
- `commission_rate`

## `leads` table
- `id` (PK)
- `introducer_id` (FK users.id)
- `customer_id` (FK users.id)
- `status` (`registered` or `converted`)
- `date`

---

## 5) Auth and Signup Flow (Current)

## Login
1. Frontend sends `/auth/send-otp` with `action=login`, identifier can be email or phone.
2. Backend validates user exists.
3. OTP:
   - email => SMTP send + console print
   - phone => console print only
4. Frontend sends `/auth/verify`.
5. Backend validates OTP and returns user + bearer token.
6. Frontend stores user in `localStorage` as `cfc_user`.

## Signup
1. Frontend sends `/auth/send-otp` with `action=signup`, email-only.
2. Backend verifies email not already registered.
3. OTP sent to email.
4. Frontend sends `/auth/verify`.
5. Backend:
   - marks signup email as verified (temporary in-memory store),
   - queries HubSpot by email,
   - returns `hubspot_prefill`.
6. Frontend shows profile form (first name, last name, phone).
   - If HubSpot contact exists, fields prefill and “Welcome back” banner appears.
7. Frontend sends `/auth/complete-signup`.
8. Backend:
   - writes local DB user (+ lead linkage if referral code),
   - upserts HubSpot contact,
   - creates session token,
   - returns user + token.

---

## 6) API Map

## Auth
- `POST /auth/send-otp`
- `POST /auth/verify`
- `POST /auth/complete-signup`

## Customer (token + role/user-id enforced)
- `GET /customer/dashboard/{uid}`

## Introducer (token + role/user-id enforced)
- `GET /introducer/dashboard/{uid}`
- `GET /introducer/leads/{uid}`

## Superadmin (currently open)
- `GET /superadmin/all-users`
- `POST /superadmin/set-user-commission/{uid}?rate=...`
- `POST /superadmin/update-customer-aum/{uid}?aum_value=...`
- `POST /superadmin/convert-lead/{customer_id}`

---

## 7) Frontend State Model

Main views:
- `view-landing`
- `view-auth`
- `view-dash-customer`
- `view-dash-introducer`
- `view-dash-superadmin`

Key client state:
- `currentAuthRole`
- `currentAuthMode` (`login` / `signup`)
- `currentIdentifier`
- `verifiedSignupEmail`
- `hubspotPrefill`
- `localStorage.cfc_user` (includes bearer token)

Token usage:
- Protected dashboard fetches include `Authorization: Bearer <token>`.

---

## 8) Environment Configuration
Copy `.env.example` to `.env` and set real values:

- DB/settings:
  - `PROJECT_NAME`
  - `DATABASE_URL`
  - `SECRET_KEY`
- SMTP:
  - `SMTP_HOST`
  - `SMTP_PORT`
  - `SMTP_SSL_PORT`
  - `SMTP_USE_TLS`
  - `SMTP_USERNAME`
  - `SMTP_PASSWORD` (for Gmail use App Password)
  - `SMTP_FROM_EMAIL`
- HubSpot:
  - `HUBSPOT_BASE_URL`
  - `HUBSPOT_ACCESS_TOKEN`
  - `HUBSPOT_TIMEOUT_SECONDS`
- Auth/session:
  - `OTP_EXPIRY_MINUTES`
  - `SESSION_TTL_HOURS`

---

## 9) Run Locally
From project root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open:
- App: `http://127.0.0.1:8000/`
- Docs: `http://127.0.0.1:8000/docs`

---

## 10) Known Gaps and Risks

1. Sessions are in-memory only.
- Restarting backend invalidates all tokens.
- Not suitable for multi-instance deployment.

2. OTP stores are in-memory only.
- Restart clears pending OTPs and verified-signup state.

3. Superadmin endpoints are not protected.
- They should require admin auth immediately.

4. CORS is permissive (`*`) with credentials enabled.
- Needs tightening before production.

5. Runtime schema migration is SQLite-only and minimal.
- Move to Alembic migrations for proper schema management.

6. Frontend calls `/customer/education`, but backend route does not currently exist.
- This causes runtime fetch error on customer dashboard academy section.

7. `identifier` currently stores email for signup flow.
- Login allows phone by querying both `identifier` and `phone_number`.

---

## 11) Recommended Next Steps for New Developer

1. Protect `/superadmin/*` with role-based token checks.
2. Introduce persistent session + OTP store (Redis recommended).
3. Replace runtime DB migration with Alembic.
4. Add missing `/customer/education` endpoint or remove frontend call.
5. Add tests for:
   - signup OTP + HubSpot prefill
   - complete-signup DB + HubSpot upsert rollback
   - dashboard access control (401/403 cases)
6. Move frontend JS into modular files if this app continues to grow.

---

## 12) Quick Troubleshooting

## OTP not sent to email
- Check SMTP env values.
- For Gmail, use App Password, not account password.
- Check backend logs for SMTP exception.

## OTP not visible
- Email OTP and phone OTP both print in backend console in current implementation.

## HubSpot prefill not appearing
- Ensure `HUBSPOT_ACCESS_TOKEN` is set.
- Verify HubSpot contact has `firstname`, `lastname`, `phone` properties.
- Check `/auth/verify` response payload for `hubspot_prefill`.

## 401/403 on dashboard
- User token missing/expired/invalid.
- Re-login to refresh `localStorage.cfc_user`.

