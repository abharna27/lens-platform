import pytest

from app.core.db import SessionLocal
from app.core.models import Document, Entity
from app.packs.markets.agent_tools import (
    get_price_history,
    get_recent_news,
    run_safe_sql_query,
)


def test_get_price_history_known_symbol():
    db = SessionLocal()
    try:
        entity = db.query(Entity).filter(Entity.symbol == "TCS.NS").first()
        if not entity:
            pytest.skip("Run scripts/load_historical.py first to seed data")

        result = get_price_history(db, "TCS.NS", days=5)
        assert result["symbol"] == "TCS.NS"
        assert isinstance(result["bars"], list)
        assert len(result["bars"]) > 0
        assert {"ts", "close"}.issubset(result["bars"][0].keys())
    finally:
        db.close()


def test_get_recent_news_known_symbol():
    db = SessionLocal()
    try:
        entity = db.query(Entity).filter(Entity.symbol == "TCS.NS").first()
        if not entity:
            pytest.skip("Run scripts/load_historical.py first to seed data")

        has_docs = db.query(Document).filter(Document.entity_id == entity.id).first()
        if not has_docs:
            pytest.skip("Run worker/news.py first to seed news documents")

        result = get_recent_news(db, "TCS.NS", limit=3)
        assert result["symbol"] == "TCS.NS"
        assert isinstance(result["articles"], list)
        assert len(result["articles"]) > 0
        assert {"title", "sentiment", "published_at"}.issubset(result["articles"][0].keys())
    finally:
        db.close()


def test_unknown_symbol_returns_error_dict():
    db = SessionLocal()
    try:
        price_res = get_price_history(db, "FAKE_SYMBOL")
        news_res = get_recent_news(db, "FAKE_SYMBOL")

        assert price_res == {"error": "Unknown symbol: FAKE_SYMBOL"}
        assert news_res == {"error": "Unknown symbol: FAKE_SYMBOL"}
    finally:
        db.close()


def test_run_safe_sql_query_blocks_destructive_sql():
    for bad_sql in [
        "DELETE FROM entities",
        "DROP TABLE entities",
        "SELECT 1; DROP TABLE entities",
        "UPDATE entities SET symbol = 'X'",
    ]:
        res = run_safe_sql_query(None, bad_sql)
        assert res == {"error": "Only SELECT queries are permitted."}
