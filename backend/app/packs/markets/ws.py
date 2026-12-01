import os

import redis.asyncio as aioredis
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
if not os.path.exists("/.dockerenv") and "://redis:" in REDIS_URL:
    REDIS_URL = REDIS_URL.replace("://redis:", "://localhost:")


@router.websocket("/ws/prices")
async def websocket_prices(websocket: WebSocket):
    await websocket.accept()
    redis_client = aioredis.from_url(REDIS_URL)
    pubsub = redis_client.pubsub()
    await pubsub.subscribe("prices")

    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            await websocket.send_text(message["data"].decode())
    except WebSocketDisconnect:
        print("Client disconnected")
    finally:
        await pubsub.unsubscribe("prices")
        await redis_client.aclose()
