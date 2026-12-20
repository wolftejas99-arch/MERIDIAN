# Architecture

Browser UI (`static/`) calls JSON endpoints on the Python standard-library HTTP server (`app/server.py`). The server authenticates requests using an HttpOnly session cookie, validates CSRF tokens for mutations, applies role checks, and persists records in SQLite (`app/db.py`). Seed data is created by `app/seed.py`.

## Main endpoints

- `POST /api/login`, `POST /api/logout`, `GET /api/me`
- `GET /api/dashboard`
- `GET|POST /api/requests`
- `POST /api/requests/{id}/decision`
- `GET|POST /api/vendors` (Admin)
- `GET|POST /api/employees` (Admin)
- `GET /api/budgets`, `GET /api/policies`
- `GET /api/audit` (Admin)

All JSON mutations require the CSRF token returned by `/api/me`.
