# MERIDIAN Enterprise Command Centre

A local, database-backed procurement workflow demonstration built with Python 3.11+, the standard-library HTTP server, SQLite, HTML, CSS and JavaScript. No paid APIs or Python packages are required.

## Run on Windows 10/11

1. Install Python 3.11 or newer and enable **Add Python to PATH**.
2. Extract this ZIP.
3. Open PowerShell in the extracted `MERIDIAN_Enterprise_Command_Centre` folder.
4. Run:

```powershell
py --version
py run.py
```

5. Open `http://localhost:8000`.

The server binds to `0.0.0.0` so other devices on the same network can connect. For same-Wi-Fi access, find the host PC IPv4 address with `ipconfig` and open `http://YOUR-IP:8000` on the other device. Allow Python through Windows Defender Firewall on a **Private network only**. Do not expose this demo server directly to the public internet.

## Demo accounts

| Role | Login | Password |
|---|---|---|
| Admin | admin@meridian.local | Admin@123 |
| Manager | manager@meridian.local | Manager@123 |
| Employee | employee@meridian.local | Employee@123 |

Change demo passwords before any real use. Demo records are seeded automatically on first run in `database/meridian.db`.

## Included workflows

- Separate employee and management dashboards.
- Session-based login and logout; PBKDF2-HMAC-SHA256 password hashes.
- Backend role checks for admin-only employee/vendor/audit access and manager/admin approval.
- CSRF token checks on state-changing API requests.
- Create and list purchase requests with status filtering and search.
- Approval, rejection with reason, and request-more-information decisions.
- High-value (₹50,000+) purchases require Admin approval.
- Department budget overview, vendor directory, policy library P01–P10 and audit events.
- Responsive cream, white and blue interface.

## Tests

```powershell
py -m unittest discover -s tests -v
```

## Project structure

- `app/` — application configuration, server, security, database and seed logic
- `database/` — SQLite database created on first run
- `models/`, `routes/`, `services/` — extension points for future modularization
- `static/` — browser assets
- `templates/` — template extension point
- `uploads/` — reserved for validated supporting documents
- `logs/` — runtime log extension point
- `tests/` — automated tests
- `docs/` — architecture and API notes

## Important production-readiness notes

This is a competition/demo starter, not a production security certification. The standard-library HTTP server is not a hardened internet-facing application server. Before production use, add HTTPS termination, rate limiting, password reset and account lockout, session rotation/cleanup, stricter manager-to-department mapping, full request edit/timeline endpoints, attachment upload scanning and access control, backups, database migrations, centralized structured logs, CSP/security headers, and independent security testing. The current supporting-document field is intentionally not wired to arbitrary file uploads. `Remember me` and email-based password recovery are not implemented because they require a durable identity/recovery policy.

## Network use

Localhost works only on the same PC. Same Wi-Fi access uses the PC's LAN IPv4 address. Access from a different Wi-Fi/network requires a properly secured deployment on a reachable server or VPN; do not simply port-forward this development server.


## Deploy to Render (demo / free tier)

1. Push this project folder to a private GitHub repository.
2. In Render, choose **New + → Blueprint** and connect the repository containing `render.yaml`, or create a Web Service manually.
3. If using the Blueprint, enter `MERIDIAN_ADMIN_EMAIL` and a unique `MERIDIAN_ADMIN_PASSWORD` when prompted. Use a long password (16+ characters).
4. Deploy. The health check is `/healthz`; Render assigns `PORT` automatically and the app binds to `0.0.0.0`.
5. Open the generated `https://...onrender.com` URL and sign in with the administrator email and password you configured.

**Free-tier limitation:** Render free web services have ephemeral filesystems and sleep after 15 minutes idle. The SQLite database can reset on restart, spin-down or redeploy. This free configuration is suitable for a demonstration only, not for important business data. Render persistent disks require a paid service. For persistent business data, use a paid Render web service with a persistent disk mounted at `/var/data`, then set `MERIDIAN_DB_PATH=/var/data/meridian.db`; alternatively migrate the application to a managed PostgreSQL database.

Never commit passwords, `.env` files, database files, or customer information to GitHub. The built-in Python HTTP server is a demonstration-grade server; complete an independent security review and add production-grade application serving, backups, monitoring, rate limiting and recovery before real organizational use.
