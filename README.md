<div align="center">

# AuthCentre

**A modern JWT authentication service built with Django REST Framework.**

[![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)](https://python.org)
[![Django](https://img.shields.io/badge/Django-6.0.3-092E20?logo=django&logoColor=white)](https://djangoproject.com)
[![DRF](https://img.shields.io/badge/DRF-REST%20Framework-ff1709?logo=django&logoColor=white)](https://www.django-rest-framework.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

[Getting Started](#getting-started) · [API Reference](#api-reference) · [Architecture](#architecture) · [Configuration](#configuration)

</div>

---

## Overview

AuthCentre is a standalone authentication microservice that provides JWT-based auth with Google OAuth integration. It includes a built-in dev console UI for testing auth flows in real time.

### Features

- **JWT Authentication** — Access + refresh token flow with configurable TTLs
- **Google OAuth 2.0** — One-click sign-in with automatic account provisioning
- **Role-Based Access** — `admin`, `write`, and `readonly` roles out of the box
- **Dev Console** — Built-in UI with live token inspection, countdown timers, and request logging
- **Dashboard** — Post-login view showing user profile, session stats, and token management
- **Token Rotation** — Secure refresh token rotation on every renewal

---

## Getting Started

### Prerequisites

- Python 3.14+
- pip

### Installation

```bash
# Clone the repository
git clone https://github.com/your-username/AuthcentreV2.git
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
```

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Django secret key | — |
| `JWT_SECRET` | JWT signing key (min 32 chars recommended) | — |
| `JWT_ACCESS_EXP` | Access token TTL in seconds | `900` |
| `JWT_REFRESH_EXP` | Refresh token TTL in seconds | `86400` |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID | — |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret | — |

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

### Endpoints

#### `POST /auth/signup/`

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

#### `POST /auth/login/`

Authenticate and receive tokens.

```json
{
  "email": "john@example.com",
  "password": "securepass"
}
```

**Response** `200`
```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "550e8400-e29b..."
}
```

---

#### `POST /auth/refresh/`

Rotate tokens. Requires `Authorization: Bearer <access_token>` header.

```json
{ "refresh_token": "550e8400-e29b..." }
```

**Response** `200`
```json
{
  "access_token": "eyJhbGciOi...",
  "refresh_token": "6fa459ea-ee8a..."
}
```

---

#### `POST /auth/logout/`

Invalidate refresh token. Requires `Authorization: Bearer <access_token>` header.

```json
{ "refresh_token": "550e8400-e29b..." }
```

**Response** `200`
```json
{ "message": "Successfully logged out" }
```

---

#### `GET /auth/google/`

Redirects to Google OAuth consent screen.

#### `GET /auth/google/callback/`

Handles Google OAuth callback. Redirects to frontend with tokens.

---

## Architecture

```
AuthcentreV2/
├── config/                 # Django project configuration
│   ├── settings.py         # Settings, JWT config, OAuth credentials
│   ├── urls.py             # Root URL routing (/, /dashboard/, /auth/*)
│   ├── wsgi.py
│   └── asgi.py
├── auth_app/               # Authentication application
│   ├── models.py           # Users, refreshTokens models
│   ├── views.py            # SIGNUP, LOGIN, LOGOUT, REFRESH views
│   ├── oauth.py            # GOOGLE_LOGIN, GOOGLE_CALLBACK views
│   ├── jwt_utils.py        # generate/decode access & refresh tokens
│   ├── auth_middleware.py   # JWT authentication class for DRF
│   ├── serializers.py       # Request validation (signup, login)
│   ├── urls.py             # /auth/* route definitions
│   └── templates/
│       ├── index.html      # Login/signup dev console
│       └── dashboard.html  # Post-auth dashboard
├── manage.py
├── requirements.txt
└── .env                    # Environment variables (not committed)
```

### Auth Flow

```
┌──────────┐      POST /auth/login/       ┌──────────────┐
│  Client   │ ──────────────────────────── │   LOGIN View  │
│  (UI)     │                              │               │
│           │ ◄─── { access, refresh } ─── │  Validates    │
│           │                              │  credentials  │
│           │      POST /auth/refresh/     │  Issues JWT   │
│           │ ──────────────────────────── │               │
│           │ ◄─── { new access, refresh } │  REFRESH View │
└──────────┘                              └──────────────┘
     │
     │  GET /auth/google/
     ▼
┌──────────────┐    callback    ┌──────────────────┐
│ Google OAuth  │ ────────────► │ GOOGLE_CALLBACK   │
│ Consent       │               │ Creates/maps user │
└──────────────┘               │ Issues tokens     │
                                │ Redirects to UI   │
                                └──────────────────┘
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

### User Roles

| Role | Description |
|------|-------------|
| `admin` | Full access |
| `write` | Read and write access |
| `readonly` | Read-only access (default) |

---

## Configuration

### Google OAuth Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable **Google+ API** and **Google Identity** services
4. Create OAuth 2.0 credentials under **APIs & Services > Credentials**
5. Set authorized redirect URI to `http://localhost:8000/auth/google/callback/`
6. Copy Client ID and Client Secret to `.env`

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | Django 6.0.3, Django REST Framework |
| Auth | PyJWT (HS256) |
| OAuth | Google OAuth 2.0 |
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