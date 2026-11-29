# Lumio backend

## Architecture

The repository contains both the React + Vite frontend (`lumio---adaptive-learning/`)
and the Python + FastAPI backend (`herhackbackend/`). The backend entry point is
`main.py`. It registers the auth router, SQLAlchemy models, CORS middleware, and
health endpoints. Database configuration is in `config.py` and `database.py`;
authentication routes are in `routers/auth.py`.

The backend currently exposes authentication and health endpoints only. Student,
learning, and assessment models/services exist, but no corresponding API routers
are registered. No placeholder routes have been added.

## API endpoints

| Method | Path | Purpose | Authentication |
| --- | --- | --- | --- |
| GET | `/` | API welcome response | No |
| GET | `/health` | Backend health | No |
| GET | `/api/v1/health` | Versioned backend health | No |
| POST | `/api/v1/auth/register` | Register a user | No |
| POST | `/api/v1/auth/login` | Sign in and receive a JWT | No |
| POST | `/api/v1/auth/verify` | Verify JWT and return user summary | Bearer JWT |
| GET | `/api/v1/auth/me` | Return current user's profile | Bearer JWT |
| POST | `/api/v1/auth/refresh` | Refresh JWT | Bearer JWT |
| POST | `/api/v1/auth/logout` | Client-side logout acknowledgement | Bearer JWT |
| GET | `/api/v1/auth/health` | Auth router health | No |

Auth requests and responses use JSON. Login accepts `email` and `password`, and
returns `access_token`, `token_type`, `user_id`, and `email`. Send the returned
token on protected requests as `Authorization: Bearer <access_token>`.
Registration accepts `email`, `password`, `full_name`, and optional
`education_level`; it returns the created user profile. API errors use FastAPI's
standard `{"detail": ...}` response.

## Configuration and running locally

The Vite development server uses `http://localhost:3000`. CORS allows this origin
by default. Set `CORS_ORIGINS` to a comma-separated list of exact frontend origins
to allow additional origins, including the production frontend. Do not include
paths or trailing slashes.

Set `DATABASE_URL` to the SQLAlchemy database URL. `SECRET_KEY` is used to sign
JWTs; the development fallback must not be used in production. Production startup
requires a unique `SECRET_KEY` and `ENVIRONMENT=production`.

Install dependencies from `requirements.txt`, then run the backend from this
directory:

```powershell
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Interactive API documentation is available at `/docs`.

## Frontend integration gaps

- Configure the frontend API base URL as the backend origin plus `/api/v1`.
- Use JSON for registration and login, then attach the Bearer token to protected
  requests.
- Student profile updates, learning paths, and assessments are not currently
  exposed as backend API endpoints.
- Set the deployed frontend origin in backend `CORS_ORIGINS` before deployment.
