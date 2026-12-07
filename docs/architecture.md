# Lens Architecture

## Status
- **Phase 0:** Complete (Monorepo, Docker Compose, CI, FastAPI & React skeletons).
- **Phase 1:** Complete (Database models, TimescaleDB hypertable, Alembic migrations, idempotent historical data loader, REST API v1 endpoints, tests, and CI service).
- **Phase 2:** Complete (Dashboard frontend, Watchlist sidebar, TradingView candlestick charts, TanStack Query integration, comprehensive loading/error states, and production API environment config).
- **Phase 3:** Complete (Real-time price ingestion worker, Redis Pub/Sub broadcasting, FastAPI `/ws/prices` WebSocket endpoint, and live frontend `usePriceStream` integration).
- **Phase 4:** Complete (Analytics engine with SMA, RSI, cross-symbol correlation matrix with Redis caching, z-score anomaly detection, and unit tests).

---

## High-Level Architecture

```
                    ┌─────────────────────────────────────────┐
                    │          Dashboard Frontend             │
                    │   (React + TypeScript + Vite + TanStack)│
                    │   • Watchlist (usePriceStream live WS)  │
                    │   • PriceChart (Lightweight Charts)     │
                    └──────────┬──────────────────▲───────────┘
                               │ REST (/api/v1)   │ WebSocket (/ws/prices)
                               ▼                  │
                    ┌─────────────────────────────────────────┐
                    │               FastAPI App               │
                    │  • routes.py (REST)  • ws.py (Pub/Sub)  │
                    └──────────┬──────────────────▲───────────┘
                               │ SQLAlchemy       │ SUBSCRIBE prices
                               ▼                  │
              ┌────────────────────────┐  ┌───────┴─────────────────┐
              │ PostgreSQL+TimescaleDB │  │          Redis          │
              │ • entities             │  │ • Pub/Sub ("prices")    │
              │ • market_bars          │  │ • Cache (latest:symbol) │
              └────────────────────────┘  └───────▲─────────────────┘
                                                  │ PUBLISH prices
                                          ┌───────┴─────────────────┐
                                          │    Ingestion Worker     │
                                          │ (worker/ingest.py)      │
                                          └─────────────────────────┘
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
