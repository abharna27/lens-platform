from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.core.db import SessionLocal
from app.core.limiter import limiter
from app.core.models import Entity, User, Watchlist
from app.core.security import create_access_token
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_rate_limiter_and_cleanup():
    limiter.reset()
    yield
    db = SessionLocal()
    try:
        test_users = db.query(User).filter(User.email.like("test_%@example.com")).all()
        user_ids = [u.id for u in test_users]
        if user_ids:
            db.query(Watchlist).filter(Watchlist.user_id.in_(user_ids)).delete(
                synchronize_session=False
            )
            db.query(User).filter(User.id.in_(user_ids)).delete(
                synchronize_session=False
            )
            db.commit()
    finally:
        db.close()
    limiter.reset()


def test_register_duplicate_email_fails():
    email = "test_dup@example.com"
    r1 = client.post("/api/v1/auth/register", json={"email": email, "password": "secret123"})
    assert r1.status_code == 201

    r2 = client.post("/api/v1/auth/register", json={"email": email, "password": "secret123"})
    assert r2.status_code == 400
    assert r2.json()["detail"] == "Email already registered"


def test_login_wrong_password_fails():
    email = "test_wrongpw@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "correct_password"})

    r = client.post("/api/v1/auth/login", json={"email": email, "password": "wrong_password"})
    assert r.status_code == 401


def test_me_unauthenticated_returns_401():
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401


def test_valid_token_returns_right_user():
    email = "test_me@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "secret123"})
    login_res = client.post("/api/v1/auth/login", json={"email": email, "password": "secret123"})
    token = login_res.json()["access_token"]

    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    assert me_res.json()["email"] == email


def test_expired_token_returns_401():
    email = "test_expired@example.com"
    reg = client.post("/api/v1/auth/register", json={"email": email, "password": "secret123"})
    user_id = reg.json()["id"]

    expired_token = create_access_token(user_id, expires_delta=timedelta(seconds=-5))
    r = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert r.status_code == 401


def test_cannot_access_other_users_watchlist_by_id():
    symbol = "TEST_AUTH_SYM.NS"
    db = SessionLocal()
    created_entity = None
    try:
        entity = db.query(Entity).filter(Entity.symbol == symbol).first()
        if not entity:
            entity = Entity(symbol=symbol, name="Auth Test Entity")
            db.add(entity)
            db.commit()
            db.refresh(entity)
            created_entity = entity
    finally:
        db.close()

    try:
        client.post(
            "/api/v1/auth/register",
            json={"email": "test_usera@example.com", "password": "secret123"},
        )
        token_a = client.post(
            "/api/v1/auth/login",
            json={"email": "test_usera@example.com", "password": "secret123"},
        ).json()["access_token"]

        client.post(
            "/api/v1/auth/register",
            json={"email": "test_userb@example.com", "password": "secret123"},
        )
        token_b = client.post(
            "/api/v1/auth/login",
            json={"email": "test_userb@example.com", "password": "secret123"},
        ).json()["access_token"]

        created = client.post(
            "/api/v1/watchlists",
            json={"symbol": symbol},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        assert created.status_code == 201
        watchlist_id = created.json()["id"]

        # User B tries to read and delete User A's watchlist item directly by ID -> blocked!
        get_b = client.get(
            f"/api/v1/watchlists/{watchlist_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert get_b.status_code == 404

        del_b = client.delete(
            f"/api/v1/watchlists/{watchlist_id}",
            headers={"Authorization": f"Bearer {token_b}"},
        )
        assert del_b.status_code == 404
    finally:
        if created_entity:
            db = SessionLocal()
            try:
                db.query(Watchlist).filter(
                    Watchlist.entity_id == created_entity.id
                ).delete(synchronize_session=False)
                db.query(Entity).filter(Entity.id == created_entity.id).delete(
                    synchronize_session=False
                )
                db.commit()
            finally:
                db.close()


def test_login_rate_limiting_blocks_after_limit():
    email = "test_ratelimit@example.com"
    client.post("/api/v1/auth/register", json={"email": email, "password": "secret123"})

    for _ in range(10):
        res = client.post("/api/v1/auth/login", json={"email": email, "password": "wrong"})
        assert res.status_code == 401

    blocked = client.post("/api/v1/auth/login", json={"email": email, "password": "wrong"})
    assert blocked.status_code == 429
