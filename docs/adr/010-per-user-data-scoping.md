# ADR 010: Per-User Data Scoping (Row-Level Multi-Tenancy Rule)

## Status
Accepted

## Context
Once multiple users can register and create personal `Watchlist` items and `Alert` rules, the system must guarantee that User A can never read, modify, or delete User B's personal records—even if User A guesses or enumerates sequential integer IDs (e.g., `GET /api/v1/watchlists/1`, `DELETE /api/v1/alerts/2`). This vulnerability class is known as **IDOR (Insecure Direct Object Reference)** or broken object-level authorization.

We evaluated two strategies:
1. **Separate Databases / Schemas per User:** Strong physical isolation, but creates severe operational, migration, and connection-pooling overhead for thousands of users.
2. **Shared Tables with Mandatory `user_id` Scoping:** Store all users' rows in shared tables (`watchlists`, `alerts`) with a non-null `user_id` foreign key (`ForeignKey("users.id")`, indexed), and enforce `user_id == current_user.id` in every query.

## Decision
Enforce **strict per-user data scoping on shared tables** as the core multi-tenancy rule in `backend/app/core/routes.py`:
- **Identity Derived Only from Verified JWT:** Every protected endpoint injects `current_user: User = Depends(get_current_user)`—the client never passes `user_id` in the request body or URL.
- **Every Query Scoped by `current_user.id`:** Both collection queries (`list_watchlists`, `list_alerts`) and single-record lookups (`get_watchlist_item`, `delete_watchlist_item`, `delete_alert`) filter by `.filter(Model.id == item_id, Model.user_id == current_user.id)`.
- **`404 Not Found` on Cross-User Access:** If a record exists but belongs to a different user, the API returns `404` rather than `403`, avoiding leaking whether another user's ID exists.

## Consequences
### Positive
- **IDOR Prevention by Construction:** Guessing another user's integer ID never exposes or mutates their data.
- **Simple Schema & Migrations:** One `alembic upgrade head` evolves schemas for every tenant simultaneously, with indexed `user_id` columns keeping queries fast.
- **Domain-Pack Agnostic:** Because `User`, `Watchlist`, and `Alert` live in `app/core/`, future domain packs automatically inherit the same scoping pattern.

### Tradeoffs
- **Developer Discipline Required:** Every new user-owned endpoint must remember to include `.filter(..., Model.user_id == current_user.id)` (verified via cross-user integration tests in `backend/tests/test_auth.py`).
