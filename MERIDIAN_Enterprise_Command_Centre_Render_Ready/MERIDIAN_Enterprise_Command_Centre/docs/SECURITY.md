# Security notes

Passwords use PBKDF2-HMAC-SHA256 with per-password random salts. Session IDs and CSRF tokens are generated with `secrets`; session cookies are HttpOnly and SameSite=Strict. SQL values are parameterized. Authorization is enforced server-side for sensitive endpoints and decisions.

This starter is intended for local demonstrations. It does not yet implement TLS, rate limiting, password reset, file upload, account lockout, CSP, production session rotation, comprehensive department-role policy, or deployment hardening. Do not use demo credentials or expose the built-in HTTP server to the public internet.
