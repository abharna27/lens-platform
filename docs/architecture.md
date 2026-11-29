# Lens Architecture

## Status
- **Phase 0:** Complete (Monorepo, Docker Compose, CI, FastAPI & React skeletons).
- **Phase 1:** Complete (Database models, TimescaleDB hypertable, Alembic migrations, idempotent historical data loader, REST API v1 endpoints, tests, and CI service).
- **Phase 2:** Complete (Dashboard frontend, Watchlist sidebar, TradingView candlestick charts, TanStack Query integration, comprehensive loading/error states, and production API environment config).

---

## High-Level Architecture

```
                    ┌─────────────────────────────────────────┐
                    │          Dashboard Frontend             │
                    │   (React + TypeScript + Vite + TanStack)│
                    │   • Watchlist (Entities selection)      │
                    │   • PriceChart (Lightweight Charts)     │
                    └────────────────────┬────────────────────┘
                                         │ HTTP / REST (/api/v1)
                                         ▼
                    ┌─────────────────────────────────────────┐
                    │               FastAPI App               │
                    │          (app/packs/markets)            │
                    └────────────────────┬────────────────────┘
                                         │ SQLAlchemy ORM
                                         ▼
                    ┌─────────────────────────────────────────┐
                    │        PostgreSQL + TimescaleDB         │
                    │ ─────────────────────────────────────── │
                    │ • entities    (Relational table)        │
                    │ • market_bars (Timescale Hypertable)    │
                    └─────────────────────────────────────────┘
```

---

## Frontend Architecture

The Lens frontend (`web/`) is built with React 19, TypeScript, and Vite.

### 1. Component Structure
- **`App`:** Layout container providing the two-column dashboard structure: navigation sidebar on the left and primary content workspace on the right.
- **`Watchlist`:** Sidebar component querying `GET /api/v1/entities`. Displays tracked stocks with ticker symbols and company names, active selection styling, animated loading skeletons, and interactive error-retry states.
- **`PriceChart`:** Canvas-rendered financial candlestick chart utilizing TradingView's `lightweight-charts`. Renders OHLCV daily bars for the currently selected stock, complete with loading spinners, empty-data fallbacks, window resize listeners, and proper lifecycle cleanup.

### 2. State Management & Data Fetching
- **Server State:** Managed via **TanStack Query (`@tanstack/react-query`)**. Handles server caching, request deduplication, background re-fetching, and declarative `isLoading`, `isError`, and `data` states.
- **Client State:** Lightweight local React state (`useState`) manages UI interactions like `selectedSymbol`.
- **API Abstraction (`lib/api.ts`):** Centralized HTTP layer with strongly typed interfaces (`Entity`, `MarketBar`) matching backend Pydantic models. Reads `import.meta.env.VITE_API_BASE_URL` with a local fallback (`http://localhost:8000`) for seamless cloud hosting deployment.

### 3. Resilient UI States
Every user-facing component provides dedicated UI states:
- **Loading:** Non-blocking skeleton cards and spinners maintaining layout height to prevent layout shifts.
- **Error:** Descriptive alert boxes displaying failure causes with a one-click "Try Again" refetch button.
- **Empty:** Helpful guidance messages when no stock is selected or when a stock has no historical candles.

---

## Architectural Principles

1. **Monorepo Structure**: Backend and frontend reside in one repo with independent package management.
2. **Core vs. Packs Separation**:
   - `app/core/`: Domain-agnostic entities, database session management, shared base classes.
   - `app/packs/markets/`: Stock market models, Pydantic schemas, and endpoints. Core must never import from packs.
3. **Database as Single Source of Truth**:
   - PostgreSQL for relational data (`entities`).
   - TimescaleDB hypertables for time-series candles (`market_bars`).
   - Alembic for programmatic, version-controlled migrations.
4. **API-First Design**: Versioned REST endpoints (`/api/v1`) with strictly typed Pydantic response models and configurable frontend endpoints.

---

## Architecture Decision Records (ADRs)

- [ADR 001: Monorepo Structure](adr/001-monorepo-structure.md)
- [ADR 002: PostgreSQL + TimescaleDB for Relational and Time-Series Data](adr/002-timescaledb-for-timeseries.md)
- [ADR 003: REST API Versioning, SQLAlchemy ORM, and Alembic Migrations](adr/003-rest-api-versioning-and-sqlalchemy.md)
- [ADR 004: Charting Library Choice (TradingView Lightweight Charts)](adr/004-chart-library-choice.md)
