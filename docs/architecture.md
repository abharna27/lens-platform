# Lens Architecture

## Status
- **Phase 0:** Complete (Monorepo, Docker Compose, CI, FastAPI & React skeletons).
- **Phase 1:** Complete (Database models, TimescaleDB hypertable, Alembic migrations, idempotent historical data loader, REST API v1 endpoints, tests, and CI service).
- **Phase 2:** Complete (Dashboard frontend, Watchlist sidebar, TradingView candlestick charts, TanStack Query integration, comprehensive loading/error states, and production API environment config).
- **Phase 3:** Complete (Real-time price ingestion worker, Redis Pub/Sub broadcasting, FastAPI `/ws/prices` WebSocket endpoint, and live frontend `usePriceStream` integration).
- **Phase 4:** Complete (Analytics engine with SMA, RSI, cross-symbol correlation matrix with Redis caching, z-score anomaly detection, and unit tests).
- **Phase 5:** Complete (RSS news ingestion worker, FinBERT sentiment scoring, grounded Gemini AI agent with hand-written tool loop, 4-layer text-to-SQL safety, and `AgentChat` UI).
- **Phase 6:** Complete (Bcrypt password hashing, stateless JWT access + refresh auth, `slowapi` rate limiting, `Watchlist` and `Alert` models with per-user data scoping, and auth/isolation tests).

---

## High-Level Architecture

```
                    ┌─────────────────────────────────────────┐
                    │          Dashboard Frontend             │
                    │   (React + TypeScript + Vite + TanStack)│
                    │   • Watchlist (usePriceStream live WS)  │
                    │   • PriceChart (Lightweight Charts)     │
                    │   • AgentChat (useMutation → /agent/ask)│
                    └──────────┬──────────────────▲───────────┘
                               │ REST (/api/v1)   │ WebSocket (/ws/prices)
                               ▼                  │
                    ┌─────────────────────────────────────────┐
                    │               FastAPI App               │
                    │  • routes.py (REST + AI Agent)          │
                    │  • ws.py (Pub/Sub)                      │
                    └──────────┬──────────┬───────▲───────────┘
                               │          │       │ SUBSCRIBE prices
                               │          ▼       │
              ┌────────────────┴───────┐  ┌───────┴─────────────────┐
              │ PostgreSQL+TimescaleDB │  │          Redis          │
              │ • entities             │  │ • Pub/Sub ("prices")    │
              │ • market_bars          │  │ • Cache (latest, corr)  │
              │ • documents (news+sent)│  └───────▲─────────────────┘
              │ • agent_market_summary │          │ PUBLISH prices
              └──────────▲─────────────┘  ┌───────┴─────────────────┐
                         │                │    Ingestion Worker     │
              ┌──────────┴─────────────┐  │ (worker/ingest.py)      │
              │  News & FinBERT Workers│  └─────────────────────────┘
              │ (news.py, sentiment.py)│
              └────────────────────────┘
```

---

## Frontend Architecture

The Lens frontend (`web/`) is built with React 19, TypeScript, and Vite.

### 1. Component Structure
- **`App`:** Layout container providing the two-column dashboard structure: navigation sidebar on the left and primary content workspace on the right.
- **`Watchlist`:** Sidebar component querying `GET /api/v1/entities` and subscribing to live ticks via `usePriceStream()`. Displays tracked stocks with ticker symbols, company names, live price badges, active selection styling, animated loading skeletons, and interactive error-retry states.
- **`PriceChart`:** Canvas-rendered financial candlestick chart utilizing TradingView's `lightweight-charts`. Renders OHLCV daily bars for the currently selected stock, complete with loading spinners, empty-data fallbacks, window resize listeners, and proper lifecycle cleanup.

### 2. State Management & Data Fetching
- **Server State:** Managed via **TanStack Query (`@tanstack/react-query`)**. Handles server caching, request deduplication, background re-fetching, and declarative `isLoading`, `isError`, and `data` states.
- **Real-Time State:** Managed via `usePriceStream()` (`web/src/lib/usePriceStream.ts`), which connects to `/ws/prices` and merges incoming symbol ticks into component state.
- **Client State:** Lightweight local React state (`useState`) manages UI interactions like `selectedSymbol`.
- **API Abstraction (`lib/api.ts`):** Centralized HTTP layer with strongly typed interfaces (`Entity`, `MarketBar`) matching backend Pydantic models. Reads `import.meta.env.VITE_API_BASE_URL` with a local fallback (`http://localhost:8000`) for seamless cloud hosting deployment.

### 3. Resilient UI States
Every user-facing component provides dedicated UI states:
- **Loading:** Non-blocking skeleton cards and spinners maintaining layout height to prevent layout shifts.
- **Error:** Descriptive alert boxes displaying failure causes with a one-click "Try Again" refetch button.
- **Empty:** Helpful guidance messages when no stock is selected or when a stock has no historical candles.

---

## Real-Time Pipeline

Lens streams live market ticks using a decoupled **Publisher → Broker → WebSocket Gateway → Client** architecture:

1. **Ingestion Worker (`backend/worker/ingest.py`):** Runs independently from the FastAPI web server. On each tick cycle, it serializes `{"symbol", "price", "ts"}` to JSON, publishes it to the Redis `prices` channel (`r.publish("prices", message)`), and updates `latest:{symbol}` (`r.set(...)`).
2. **Redis Pub/Sub (`redis:7-alpine`):** Acts as the zero-polling message bus between the worker and the API server.
3. **WebSocket Gateway (`backend/app/packs/markets/ws.py`):** Exposes `@router.websocket("/ws/prices")`. For each connected client, it opens an async Redis Pub/Sub subscription (`pubsub.subscribe("prices")`) and pushes messages down the WebSocket as soon as they arrive, cleaning up on `WebSocketDisconnect`.
4. **Resilience:** Because the worker and WebSocket server only interact through Redis, stopping or restarting `worker/ingest.py` never crashes the API or drops open browser WebSockets—streaming simply pauses and automatically resumes when the worker comes back online.

---

## Analytics Engine

Lens computes technical and statistical indicators on historical OHLCV bars inside `backend/app/packs/markets/analytics.py` using `pandas`:

1. **Data Preparation (`bars_to_dataframe`):** Normalizes OHLCV bar dictionaries into a chronologically sorted, `DatetimeIndex`-indexed `DataFrame`.
2. **Trend & Momentum Indicators:**
   - **Simple Moving Average (`simple_moving_average`):** Rolling closing price mean over a configurable `window` (default `20` bars).
   - **Relative Strength Index (`relative_strength_index`):** 0–100 momentum oscillator comparing rolling average gains vs. losses (default `14` bars).
3. **Cross-Symbol Correlation (`correlation_matrix`):** Computes pairwise Pearson correlation coefficients across multiple symbols' closing prices.
   - Exposed via `GET /api/v1/analytics/correlation?symbols=TCS.NS,INFY.NS,...` in `app/packs/markets/routes.py`.
   - Results are cached in Redis under `correlation:{symbols}` with a 1-hour TTL (`setex(..., 3600, ...)`), avoiding repeated database queries and `pandas` recalculation on repeated requests.
4. **Anomaly Detection (`detect_anomalies`):** Flags days whose daily percentage return exceeds `threshold` standard deviations (`z_scores.abs() > 2.5`) from the series mean—keeping flagged events transparent and verifiable without ML black boxes (see ADR 006).
5. **Testing:** Pure-function unit tests in `backend/tests/test_analytics.py` verify indicator math deterministically using synthetic price series without touching PostgreSQL or external APIs.

---

## News, Sentiment & AI Agent Pipeline

Phase 5 grounds an AI assistant in verified database facts (prices, news headlines, and sentiment scores):

1. **News Ingestion (`backend/worker/news.py`):** Polls Google News RSS feeds via `feedparser` for tracked symbols (`TCS.NS`, `RELIANCE.NS`, `INFY.NS`) and deduplicates articles by unique `url` into the `documents` table.
2. **Local Sentiment Scoring (`backend/worker/sentiment.py`):** Queries unscored rows (`sentiment_score IS NULL`) and scores headlines locally using Hugging Face `ProsusAI/finbert`, storing both `sentiment_label` and numeric `sentiment_score`.
3. **Grounded Tool-Calling Agent (`backend/app/packs/markets/agent.py` & `agent_tools.py`):**
   - Uses a hand-written 5-round tool loop over `google-genai` (`gemini-3.5-flash-lite`) rather than an opaque framework (see ADR 007).
   - Provides three tools: `get_price_history`, `get_recent_news`, and `run_safe_sql_query`.
   - Protects SQL execution via four defense-in-depth layers: `readonly_agent` Postgres role, allowlisted `agent_market_summary` view, Python `SELECT`-only filter + `LIMIT 100` subquery + `3000ms` statement timeout, and prompt-level data/instruction separation (see ADR 008).
4. **Frontend Chat (`web/src/components/AgentChat.tsx`):** Uses TanStack Query's `useMutation` to call `POST /api/v1/agent/ask` on user submission with explicit pending, error, and formatted answer states.

---

## Authentication, Multi-Tenancy & Alerts

Phase 6 adds user accounts, protected personal watchlists, and alert configuration in `backend/app/core/`:

1. **Password Security & JWTs (`app/core/security.py`):**
   - Passwords are hashed with `bcrypt` via `passlib`.
   - `POST /api/v1/auth/register` and `POST /api/v1/auth/login` issue short-lived `HS256` access tokens (`15m`, `"type": "access"`) and refresh tokens (`7d`, `"type": "refresh"`), with `POST /api/v1/auth/refresh` issuing new access tokens (see ADR 009).
   - Both `/register` and `/login` are rate-limited (`10/minute` per IP) via `slowapi` (`app/core/limiter.py`) to mitigate brute-force guessing.
2. **Per-User Data Scoping (`app/core/models.py` & `routes.py`):**
   - `Watchlist` (`watchlists`) and `Alert` (`alerts`) tables tie each record to `users.id` via indexed foreign keys.
   - All `/api/v1/watchlists` and `/api/v1/alerts` endpoints extract identity exclusively from `Depends(get_current_user)` and filter every lookup/delete by `user_id == current_user.id`, returning `404` if another user's ID is requested (see ADR 010).
3. **Verification (`backend/tests/test_auth.py`):** Covers duplicate registration (`400`), wrong-password login (`401`), missing/expired tokens (`401`), valid `/me` lookup, cross-user watchlist ID isolation (`404`), and rate-limit enforcement (`429`).

---

## Architectural Principles

1. **Monorepo Structure**: Backend and frontend reside in one repo with independent package management.
2. **Core vs. Packs Separation**:
   - `app/core/`: Domain-agnostic entities, database session management, shared base classes.
   - `app/packs/markets/`: Stock market models, Pydantic schemas, REST endpoints, and WebSocket handlers. Core must never import from packs.
3. **Database as Single Source of Truth**:
   - PostgreSQL for relational data (`entities`).
   - TimescaleDB hypertables for time-series candles (`market_bars`).
   - Alembic for programmatic, version-controlled migrations.
4. **API-First Design**: Versioned REST endpoints (`/api/v1`) and WebSocket streams (`/ws/prices`) with strictly typed contracts.

---

## Architecture Decision Records (ADRs)

- [ADR 001: Monorepo Structure](adr/001-monorepo-structure.md)
- [ADR 002: PostgreSQL + TimescaleDB for Relational and Time-Series Data](adr/002-timescaledb-for-timeseries.md)
- [ADR 003: REST API Versioning, SQLAlchemy ORM, and Alembic Migrations](adr/003-rest-api-versioning-and-sqlalchemy.md)
- [ADR 004: Charting Library Choice (TradingView Lightweight Charts)](adr/004-chart-library-choice.md)
- [ADR 005: Real-Time Market Streaming via WebSockets and Redis Pub/Sub](adr/005-websockets-and-redis-pubsub.md)
- [ADR 006: Z-Score Anomaly Detection Over Machine Learning](adr/006-zscore-anomaly-detection.md)
- [ADR 007: Hand-Written Tool-Calling Loop Over Agent Frameworks](adr/007-hand-written-tool-loop.md)
- [ADR 008: Layered Text-to-SQL Safety (Defense in Depth)](adr/008-layered-text-to-sql-safety.md)
- [ADR 009: Stateless JWT Authentication (Access + Refresh Tokens) & Auth Rate Limiting](adr/009-jwt-access-and-refresh-tokens.md)
- [ADR 010: Per-User Data Scoping (Row-Level Multi-Tenancy Rule)](adr/010-per-user-data-scoping.md)
