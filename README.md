# Django API Starter Template

A production-ready Django REST API starter template with complete authentication system, standardized API responses, and reusable utilities.

## Features

- **Authentication**: Email/Password, OTP-based (passwordless), Google OAuth
- **JWT Tokens**: Access & refresh tokens with blacklisting
- **Email Verification**: Link-based or OTP-based (configurable)
- **Standardized Responses**: Consistent API response structure
- **UUID Primary Keys**: Secure, non-guessable IDs
- **Soft Delete**: Safe deletion with restore capability
- **Role-Based Permissions**: Flexible permission system
- **Rate Limiting**: Protect against abuse
- **API Documentation**: Swagger UI & ReDoc

## Quick Start

### Prerequisites

- Python 3.10+
- PostgreSQL (or SQLite for development)

### Installation

```bash
# Clone and setup
git clone <your-repo-url>
cd django_authentication_module

# Virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Environment setup
cp .env.example .env
# Edit .env with your database and settings

# Database
python manage.py migrate
python manage.py createsuperuser  # optional

# Run
python manage.py runserver
```

### Using Docker

```bash
docker-compose up --build -d
```

Access at `http://localhost:8000`

## API Documentation

- **Swagger UI**: http://localhost:8000/api/docs/
- **ReDoc**: http://localhost:8000/api/redoc/
- **Admin Panel**: http://localhost:8000/admin/

## Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/auth/register/` | POST | Register new user |
| `/api/v1/auth/login/` | POST | Login with email/password |
| `/api/v1/auth/logout/` | POST | Logout (blacklist token) |
| `/api/v1/auth/token/refresh/` | POST | Refresh access token |
| `/api/v1/auth/verify/` | POST | Verify email with OTP |
| `/api/v1/auth/otp/request/` | POST | Request OTP for login |
| `/api/v1/auth/otp/login/` | POST | Login with OTP |
| `/api/v1/auth/me/` | GET/PATCH | Get/Update profile |
| `/api/v1/auth/me/avatar/` | POST/DELETE | Upload/Delete avatar |

## Configuration

Key environment variables (see `.env.example` for all options):

```env
SECRET_KEY=your-secret-key
DEBUG=True
DATABASE_URL=postgres://user:pass@localhost:5432/dbname

# Authentication methods
AUTH_EMAIL_PASSWORD=True
AUTH_OTP_LOGIN=True
AUTH_GOOGLE_OAUTH=False

# Email verification
ACCOUNT_EMAIL_VERIFICATION=mandatory  # mandatory, optional, none
EMAIL_VERIFICATION_METHOD=otp         # otp or link
```

## Project Structure

```
├── config/             # Django settings (base, development, production)
├── core/               # Reusable utilities (responses, exceptions, mixins, etc.)
├── users/              # Authentication app (models, views, services)
├── templates/          # Email templates
└── test_api.py         # API integration tests
```

## Documentation

- **[GUIDE.md](GUIDE.md)** - Detailed guide for using reusable utilities, response structure, mixins, permissions, and more.

## Running Tests

```bash
# Unit tests
python manage.py test users

# API integration tests (server must be running)
python test_api.py
```

## License

MIT License
