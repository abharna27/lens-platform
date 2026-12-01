import json
import threading
import time

import redis
from fastapi.testclient import TestClient

from app.main import app
from app.packs.markets.ws import REDIS_URL

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_websocket_test():
    with client.websocket_connect("/ws/test") as ws:
        msg0 = ws.receive_json()
        assert msg0 == {"count": 0}
        msg1 = ws.receive_json()
        assert msg1 == {"count": 1}


def test_websocket_prices_receives_published_tick():
    payload = {"symbol": "TCS.NS", "price": 3805.5, "ts": 123456.0}

    def publish_tick():
        time.sleep(0.3)
        r = redis.from_url(REDIS_URL)
        r.publish("prices", json.dumps(payload))
        r.close()

    t = threading.Thread(target=publish_tick)
    t.start()

    with client.websocket_connect("/ws/prices") as ws:
        received = json.loads(ws.receive_text())
        assert received == payload

    t.join()
