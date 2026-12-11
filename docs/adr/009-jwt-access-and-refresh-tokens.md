# ADR 009: Stateless JWT Authentication (Access + Refresh Tokens) & Auth Rate Limiting

## Status
Accepted

## Context
In Phase 6, Lens introduces user accounts (`users`), personal watchlists (`watchlists`), and price-move alerts (`alerts`). We need an authentication mechanism for the FastAPI REST API that:
- Works cleanly with a decoupled React/TypeScript SPA (`web/`) and future browser extensions.
- Keeps passwords secure in PostgreSQL (`bcrypt` via `passlib`).
- Minimizes database session lookups on every API request while still limiting the blast radius of a leaked token.
- Protects authentication endpoints (`/register`, `/login`) against credential-stuffing and brute-force attacks.

We considered two primary session patterns:
1. **Server-Side Sessions (Cookie + Redis/DB Session Store):** Instant revocation, but requires a session store lookup on every authenticated request and CSRF cookie plumbing across cross-origin API clients.
2. **Stateless JWT Access + Refresh Tokens:** Short-lived signed access tokens (`15 minutes`) paired with longer-lived refresh tokens (`7 days`), verified via `HS256` HMAC signatures using `JWT_SECRET`.

## Decision
Adopt **JWT access + refresh tokens** (`backend/app/core/security.py` & `routes.py`) alongside **`slowapi` rate limiting** (`10/minute` per client IP) on `/api/v1/auth/register` and `/api/v1/auth/login`:
- **Password Hashing:** `passlib` (`CryptContext(schemes=["bcrypt"])`) hashes passwords with per-user salts before storing `hashed_password`.
- **Short-Lived Access Token (`15m`, `"type": "access"`):** Sent via `Authorization: Bearer <token>`. Rejected cleanly with `401` if expired, malformed, or if a `"refresh"` token is submitted instead.
- **Longer-Lived Refresh Token (`7d`, `"type": "refresh"`):** Exchanged at `POST /api/v1/auth/refresh` for a fresh access token without re-entering a password.
- **Brute-Force Protection:** `@limiter.limit("10/minute")` returns `429 Too Many Requests` when exceeded.

## Consequences
### Positive
- **Stateless Verification:** Signature and expiry checks happen locally in Python without extra Redis/session lookups.
- **Reduced Blast Radius:** A stolen access token expires within 15 minutes; explicit `"type"` claims prevent refresh tokens from being accepted on protected resource endpoints.
- **Brute-Force Mitigation:** Rate limiting caps password-guessing attempts on `/login` and account-spam on `/register`.

### Tradeoffs
- **Revocation Lag:** An already-issued access token remains valid until its 15-minute expiry unless a token blocklist is added in Redis later.
- **In-Memory Rate Limit Storage:** `slowapi`'s default in-memory storage tracks counts per API process; multi-instance production deployments (Phase 7) should point `Limiter` at Redis (`storage_uri=REDIS_URL`).
