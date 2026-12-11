import asyncio

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.limiter import limiter
from app.core.routes import router as auth_router
from app.core.routes import user_router
from app.packs.markets.routes import router as markets_router
from app.packs.markets.ws import router as markets_ws_router

app = FastAPI(title="Lens API")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(markets_router)
app.include_router(markets_ws_router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.websocket("/ws/test")
async def websocket_test(websocket: WebSocket):
    await websocket.accept()
    count = 0
    try:
        while True:
            await websocket.send_json({"count": count})
            count += 1
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass
