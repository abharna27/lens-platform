# Lens

A context-aware analytics and AI-agent platform. Give it an entity (a stock
today; products, restaurants or portfolios later) and it returns live data,
analytics, and an AI-generated explanation grounded in real data.

Status: Phase 6 complete. Interactive dashboard, Watchlist, TradingView candlestick charts, TimescaleDB, REST API v1, live Redis Pub/Sub WebSocket streaming, analytics engine, news/FinBERT sentiment pipeline, grounded Gemini AI agent, and JWT-authenticated user watchlists/alerts are operational.

## Vision

- Real-time and historical market data, shown on a live web dashboard
- An analytics engine (indicators, correlations, anomaly detection)
- A news and sentiment pipeline
- An AI agent that answers questions using verified data, not guesses
- Built API-first so a browser extension and other domains can plug in later

## Planned architecture

Clients (React dashboard, later a browser extension)
→ FastAPI backend → PostgreSQL/TimescaleDB + Redis
→ background workers (ingestion, news, sentiment, alerts)

See [docs/architecture.md](docs/architecture.md) and [docs/adr/](docs/adr/) for detailed architectural decisions.

## Planned tech stack

Python, FastAPI, PostgreSQL + TimescaleDB, Redis, React + TypeScript,
Docker, GitHub Actions, Terraform, Prometheus + Grafana.

## Roadmap

- [x] Phase 0: Repo, Docker Compose, CI
- [x] Phase 1: Data layer and historical API
- [x] Phase 2: Dashboard frontend
- [x] Phase 3: Real-time pipeline
- [x] Phase 4: Analytics engine
- [x] Phase 5: News, sentiment and AI agent
- [x] Phase 6: Auth and alerts
- [ ] Phase 7: Production DevOps
- [ ] Phase 8: Polish and demo

## API & WebSockets

Once the backend is running, interactive API documentation is available at `http://localhost:8000/docs`:

- `GET /health` — Service health check.
- `GET /api/v1/entities` — List tracked stock entities.
- `GET /api/v1/entities/{symbol}/bars?limit=100` — Retrieve historical OHLCV price bars for a symbol (e.g. `TCS.NS`, `RELIANCE.NS`, `INFY.NS`).
- `GET /api/v1/analytics/correlation?symbols=TCS.NS,INFY.NS` — Compute (and Redis-cache for 1 hour) the closing-price correlation matrix across symbols.
- `POST /api/v1/agent/ask?question=...` — Ask the grounded Gemini AI agent about recent prices, news sentiment, or SQL summaries (`agent_market_summary`).
- `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `GET /api/v1/auth/me` — Rate-limited JWT authentication endpoints.
- `GET/POST/DELETE /api/v1/watchlists` & `GET/POST/DELETE /api/v1/alerts` — Per-user scoped watchlist and price-alert endpoints.
- `WS /ws/prices` — Real-time WebSocket stream broadcasting live price ticks from Redis Pub/Sub (`prices` channel).

## Running locally

### 1. Start the database and Redis
```powershell
docker compose up -d db redis
```

### 2. Run migrations
```powershell
cd backend
.venv\Scripts\Activate.ps1
alembic upgrade head
```

### 3. Load historical stock data
```powershell
python scripts/load_historical.py
```

### 4. Run the API
```powershell
uvicorn app.main:app --reload
```

### 5. Run the real-time ingestion worker (in a separate terminal)
```powershell
cd backend
.venv\Scripts\Activate.ps1
python worker/ingest.py
```

### 6. Fetch news & score sentiment (optional, for AI agent news context)
```powershell
cd backend
.venv\Scripts\Activate.ps1
python worker/news.py        # Ctrl+C after initial fetch
python worker/sentiment.py   # scores pending articles with FinBERT
```

### 7. Run the Frontend Dashboard
```powershell
cd web
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) to view the interactive dashboard, live watchlist prices, and historical candlestick charts.
