import asyncio

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.core.routes import router as auth_router
from app.packs.markets.routes import router as markets_router
from app.packs.markets.ws import router as markets_ws_router

app = FastAPI(title="Lens API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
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
