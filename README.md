<div align="center">

# AuthCentre

**A modern JWT authentication service built with Django REST Framework.**

[![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)](https://python.org)
[![Django](https://img.shields.io/badge/Django-6.0.4-092E20?logo=django&logoColor=white)](https://djangoproject.com)
[![DRF](https://img.shields.io/badge/DRF-REST%20Framework-ff1709?logo=django&logoColor=white)](https://www.django-rest-framework.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[Getting Started](#getting-started) · [API Reference](#api-reference) · [Architecture](#architecture) · [Configuration](#configuration)

</div>

---

## Overview

AuthCentre is a standalone authentication microservice that provides JWT-based auth with Google and GitHub OAuth integrations. Refresh tokens ride in HttpOnly cookies, OAuth handshakes are CSRF-protected with a session-bound `state` parameter, and OAuth users can add a password later to enable email login. Comes with a small dev console UI for watching the auth flow happen in real time.

### Features

- **JWT Authentication** — Access + refresh token flow with configurable TTLs and rotation on every refresh
- **Google OAuth 2.0** — Sign in with Google, automatic account provisioning by email
- **GitHub OAuth** — Sign in with GitHub, with `/user/emails` fallback for users who keep their email private
- **CSRF-Protected Handshakes** — `state` parameter, stored on the user's session, validated on every callback
- **HttpOnly Refresh Cookies** — Refresh token is invisible to JavaScript and `SameSite=Strict` to block cross-origin sends
- **Set-Password Flow** — OAuth users can set a password on the dashboard to enable email login alongside their OAuth method
- **Role-Based Access** — `admin`, `write`, and `readonly` roles out of the box
- **Dev Console** — Built-in UI with live token inspection, expiry countdown, refresh button, and a request log
- **Hashed Refresh Tokens** — Refresh tokens are stored as SHA-256 hashes in the DB; raw value lives only in the cookie

---

## Getting Started

### Prerequisites

- Python 3.14+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/kalyanramchimmili/AuthcentreV2.git
cd AuthcentreV2

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Environment Setup

Create a `.env` file in the project root:

```env
SECRET_KEY=your-django-secret-key
JWT_SECRET=your-jwt-signing-key-min-32-chars
JWT_ACCESS_EXP=900
JWT_REFRESH_EXP=86400
GOOGLE_CLIENT_ID=your-google-client-id
GOOGLE_CLIENT_SECRET=your-google-client-secret
GITHUB_CLIENT_ID=your-github-client-id
GITHUB_CLIENT_SECRET=your-github-client-secret
```

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | — |
| `JWT_SECRET` | JWT signing key (min 32 chars; HS256) | — |
| `JWT_ACCESS_EXP` | Access token TTL in seconds | `900` |
| `JWT_REFRESH_EXP` | Refresh token TTL in seconds | `86400` |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID | — |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret | — |
| `GITHUB_CLIENT_ID` | GitHub OAuth client ID | — |
| `GITHUB_CLIENT_SECRET` | GitHub OAuth client secret | — |

> All JWT-related env vars are loaded with `os.environ[...]`, so the server fails to start if any are missing — no silent fallbacks. Generate a strong `JWT_SECRET` with `python -c "import secrets; print(secrets.token_urlsafe(48))"`.

### Database Setup

```bash
python manage.py makemigrations
python manage.py migrate
```

### Run

```bash
python manage.py runserver
```

Open [http://localhost:8000](http://localhost:8000) to access the dev console.

---

## API Reference

Base URL: `http://localhost:8000/auth/`

> **Cookie convention:** the refresh token is set as an `HttpOnly`, `SameSite=Strict` cookie named `refresh_token`. It is **never** returned in a response body and **never** sent in a request body — the browser handles it. JS calls should pass `credentials: 'include'` so cookies are sent on cross-origin requests.

### `POST /auth/signup/`

Create a new user account.

```json
{
  "fname": "John",
  "lname": "Doe",
  "email": "john@example.com",
  "password": "securepass",
  "confirm_password": "securepass"
}
```

**Response** `201`
```json
{ "message": "User created successfully" }
```

---

### `POST /auth/login/`

Authenticate with email + password.

```json
{
  "email": "john@example.com",
  "password": "securepass"
}
```

**Response** `200`
```json
{ "access_token": "eyJhbGciOi..." }
```

Sets the `refresh_token` cookie (HttpOnly).

---

### `POST /auth/refresh/`

Rotate tokens. Requires only the `refresh_token` cookie — **no `Authorization` header needed** (and the access token can be expired; that's the point).

**Response** `200`
```json
{ "access_token": "eyJhbGciOi..." }
```

A fresh `refresh_token` cookie replaces the old one. The DB row is rotated in place.

---

### `POST /auth/logout/`

Invalidate the refresh token. Requires `Authorization: Bearer <access_token>` header. Reads the cookie to find the row to delete.

**Response** `200`
```json
{ "message": "Successfully logged out" }
```

The `refresh_token` cookie is cleared.

---

### `POST /auth/set-password/`

Set or change the user's password. Requires `Authorization: Bearer <access_token>` header.

For OAuth users with no password yet:
```json
{
  "new_password": "newsecurepass",
  "confirm_password": "newsecurepass"
}
```

For users who already have a password:
```json
{
  "old_password": "currentpass",
  "new_password": "newsecurepass",
  "confirm_password": "newsecurepass"
}
```

**Response** `200`
```json
{ "message": "Password updated" }
```

| Status | Meaning |
|---|---|
| `400` | New ≠ confirm, password too short, or `old_password` missing for an existing-password user |
| `401` | `old_password` was wrong |

---

### `GET /auth/google/`

Redirects to Google's consent screen. Generates a CSRF `state` UUID, stores it on the user's session, and includes it in the authorize URL.

### `GET /auth/google/callback/`

Validates the `state` echo against session, exchanges the `code` for the user's profile, finds-or-creates the user by email, mints a JWT pair, sets the refresh cookie, and redirects to `/` with the access token in the query string.

### `GET /auth/github/`

Same as `/auth/google/` but for GitHub. Same `state` CSRF protection.

### `GET /auth/github/callback/`

Same flow as Google's callback, with two GitHub-specific quirks:
- Token POST sends `Accept: application/json` (GitHub returns form-urlencoded by default).
- If `/user` returns `email: null` (private email), the callback hits `/user/emails` and picks the entry where `primary` and `verified` are both `true`. No verified primary → `400`.

---

## Architecture

```
AuthcentreV2/
├── config/                 # Django project configuration
│   ├── settings.py         # JWT_SECRET, OAuth creds, SQLite, DRF defaults
│   ├── urls.py             # Root URL routing (/, /dashboard/, /auth/*)
│   ├── wsgi.py
│   └── asgi.py
├── auth_app/               # Authentication application
│   ├── models.py           # Users (UID PK), refreshTokens (FK + SHA-256 hash)
│   ├── views.py            # SIGNUP, LOGIN, LOGOUT, REFRESH, CHANGEPASSWORD
│   ├── oauth.py            # GOOGLE_LOGIN, GOOGLE_CALLBACK, GITHUB_LOGIN, GITHUB_CALLBACK
│   ├── jwt_utils.py        # encode/decode HS256 tokens, UUID refresh generation
│   ├── auth_middleware.py  # DRF BaseAuthentication subclass (per-view opt-in)
│   ├── serializers.py      # signup, login, passwordReset
│   ├── urls.py             # /auth/* route definitions
│   └── templates/auth_app/
│       ├── index.html      # Login/signup dev console
│       └── dashboard.html  # Post-auth dashboard with set-password form
├── manage.py
├── requirements.txt
└── .env                    # Environment variables (not committed)
```

### Auth Flow

```
┌──────────┐    POST /auth/login/      ┌──────────────┐
│  Client  │ ─────────────────────────►│  LOGIN View  │
│   (UI)   │                           │  Verifies    │
│          │◄── access_token (body)    │  credentials │
│          │   refresh_token (cookie)  │  Issues JWT  │
└──────────┘                           └──────────────┘
     │
     │   POST /auth/refresh/  (cookie only)
     ▼
┌──────────┐                           ┌──────────────┐
│  Client  │◄── new access_token ──── │ REFRESH View │
│          │   rotated cookie          │ Validates +  │
└──────────┘                           │ rotates row  │
                                       └──────────────┘

┌──────────┐  GET /auth/google/        ┌─────────────────┐
│  Client  │ ─────────────────────────►│ GOOGLE_LOGIN    │
│          │                           │ Sets state in   │
│          │◄── 302 to Google ──────── │ session, redir. │
└──────────┘                           └─────────────────┘
     │
     │  Google approves → /auth/google/callback/?code&state
     ▼
┌──────────────────┐
│ GOOGLE_CALLBACK  │  validates state, exchanges code,
│                  │  fetches profile, find-or-creates
│                  │  user, mints JWT pair, sets cookie,
│                  │  redirects to /?access_token=...
└──────────────────┘

(GitHub flow is identical with its own CSRF state and the
 /user/emails fallback for private-email accounts.)
```

### JWT Payload

```json
{
  "uid": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "role": "readonly",
  "exp": 1710532800,
  "iat": 1710531900
}
```

Signed with HS256 using `JWT_SECRET`.

### User Roles

| Role | Description |
|------|-------------|
| `admin` | Full access |
| `write` | Read and write access |
| `readonly` | Read-only access (default for new accounts) |

### Authentication Strategy

`auth_middleware.jwt_authentication` is a DRF `BaseAuthentication` subclass — applied **per-view** via `authentication_classes = [jwt_authentication]`. It is *not* wired into Django's global `MIDDLEWARE`, and `REST_FRAMEWORK['DEFAULT_AUTHENTICATION_CLASSES']` is `[]`. So every protected view must opt in explicitly. `/auth/login/` and `/auth/signup/` deliberately don't (the user has no token yet); `/auth/refresh/` deliberately doesn't (the access token might be expired); `/auth/logout/`, `/auth/set-password/` do.

---

## Configuration

### Google OAuth Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable **Google Identity** services
4. Create OAuth 2.0 credentials under **APIs & Services → Credentials**
5. Set authorized redirect URI to `http://localhost:8000/auth/google/callback/`
6. Copy Client ID and Client Secret to `.env` as `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET`

### GitHub OAuth Setup

1. Go to [GitHub → Settings → Developer settings → OAuth Apps](https://github.com/settings/developers)
2. Click **New OAuth App**
3. **Homepage URL**: `http://localhost:8000`
4. **Authorization callback URL**: `http://localhost:8000/auth/github/callback/` (must match exactly, trailing slash included)
5. Leave **Device Flow** unchecked
6. Generate a Client Secret and copy both values to `.env` as `GITHUB_CLIENT_ID` / `GITHUB_CLIENT_SECRET`

> Both `GOOGLE_REDIRECT_URI` and `GITHUB_REDIRECT_URI` are hardcoded in `config/settings.py`. Change them there, not in `.env`.

### Production Notes

- Flip `secure=True` on the refresh cookie (currently `False` for local HTTP). Cookies marked `Secure` are only sent over HTTPS, which is non-negotiable in prod.
- Set `DEBUG=False` and configure `ALLOWED_HOSTS`.
- SQLite is fine for dev — swap for Postgres or similar in prod.
- `JWT_SECRET` should be at least 32 bytes; rotate periodically.

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | Django 6.0.4, Django REST Framework |
| Auth | PyJWT (HS256) |
| OAuth | Google OAuth 2.0, GitHub OAuth |
| Database | SQLite (dev) |
| Frontend | Vanilla HTML/CSS/JS |
| Fonts | Inter, JetBrains Mono |

---

## Running Tests

```bash
python manage.py test
python manage.py test auth_app.tests.TestClassName  # single class
```

---

<div align="center">

Built with Django REST Framework and PyJWT

</div>
