# ADR 005: Real-Time Market Streaming via WebSockets and Redis Pub/Sub

## Status
Accepted

## Context
In Phase 3, Lens needs to display live price ticks in the dashboard without requiring the user to manually refresh the page. We needed a transport mechanism from the backend to the browser and a messaging pattern between the price ingestion worker and the API server.

We evaluated three approaches for client-server updates:
1. **HTTP Short Polling (`setInterval` + `fetch`):** Simple to implement, but wastes bandwidth and server/database resources sending repeated requests even when prices haven't changed, and introduces artificial latency up to the polling interval.
2. **Server-Sent Events (SSE):** Lightweight HTTP streaming for one-way server-to-client messages, but lacks native bidirectional channels if future phases require client subscriptions or interactive commands over the same socket.
3. **WebSockets + Redis Pub/Sub:** Persistent, full-duplex connection between browser and FastAPI, decoupled from the data ingestion worker via Redis Pub/Sub channels.

## Decision
Adopt **FastAPI WebSockets (`/ws/prices`) backed by Redis Pub/Sub (`prices` channel)**, completely decoupled from the standalone ingestion worker (`backend/worker/ingest.py`):
- **Ingestion Worker (`worker/ingest.py`):** Fetches or generates price ticks, publishes JSON payloads to the Redis `prices` channel (`PUBLISH`), and caches the latest tick under `latest:{symbol}` (`SET`).
- **API WebSocket Handler (`app/packs/markets/ws.py`):** Subscribes to the Redis `prices` channel via `redis.asyncio` (`pubsub.listen()`) and immediately forwards each message to connected WebSocket clients.
- **Frontend Hook (`web/src/lib/usePriceStream.ts`):** Opens a single WebSocket connection to `/ws/prices` on mount and updates React state (`latestPrices`) on each incoming tick.

## Consequences
### Positive
- **Zero Polling Overhead:** Updates are pushed to browsers the millisecond a tick is published, with no idle HTTP requests.
- **Fault Isolation & Resilience:** Because the worker and API only communicate through Redis, killing or restarting the ingestion worker does not crash the FastAPI WebSocket endpoint or drop browser connections—live updates simply pause and automatically resume when the worker restarts.
- **Horizontal Scalability:** Multiple API server instances can subscribe to the same Redis `prices` channel and fan out ticks to all connected clients.

### Tradeoffs
- **Stateful Connections:** WebSocket connections stay open per client, requiring explicit disconnect handling (`WebSocketDisconnect`) and proper Redis pubsub cleanup on unmount.
- **Fire-and-Forget Delivery:** Redis Pub/Sub does not replay missed messages while a client is disconnected (mitigated by storing `latest:{symbol}` in Redis and historical bars in TimescaleDB).
