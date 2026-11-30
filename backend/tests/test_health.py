from fastapi.testclient import TestClient

from app.main import app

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
