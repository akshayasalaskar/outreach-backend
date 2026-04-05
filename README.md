# Outreach Backend (FastAPI + MongoDB + Redis + LangGraph)

Backend MVP for:
- Google OAuth login
- Credits system
- Resume upload (PDF) and AI summary
- Leads CSV upload
- AI email generation
- Async email sending via Redis queue worker

## 1) Setup

1. Create virtualenv and install:
   - `python -m venv .venv`
   - `.venv\Scripts\activate`
   - `pip install -r requirements.txt`
2. Copy env:
   - `copy .env.example .env`
3. Fill values in `.env`:
   - `OPENAI_API_KEY`
   - `GOOGLE_CLIENT_ID`
   - SMTP creds (`SMTP_*`)

## 2) Run dependencies

- MongoDB on `mongodb://localhost:27017`
- Redis on `redis://localhost:6379/0`

## 3) Run API and worker

- API:
  - `uvicorn app.main:app --reload --port 8000`
- Worker:
  - `python -m app.workers.email_worker`

## 4) API Endpoints

Base prefix: `/api/v1`

- `POST /auth/google`
- `POST /auth/smtp-config`
- `POST /resume/upload`
- `GET /resume/{id}`
- `POST /leads/upload`
- `POST /generate-email`
- `POST /send-emails`

## 5) Auth

- Frontend sends Google ID token to `/auth/google`
- Backend returns JWT access token
- Use `Authorization: Bearer <token>` for protected routes
- Before sending emails, each user should call `/auth/smtp-config` once with:
  - `smtp_email`
  - `smtp_app_password` (stored encrypted in MongoDB)

## 6) Credits

- New users start with `200` credits
- Email worker deducts `5` credits per successful sent email
- If credits are insufficient, sending fails and is recorded

## 7) Redis usage

- Queue: `REDIS_QUEUE_KEY`
- Rate limiting on generate/send APIs
- LLM response cache (`REDIS_LLM_CACHE_PREFIX:*`)
- Duplicate job suppression (short-lived keys)
