import os
import re

from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.models import Document, Entity
from app.packs.markets.models import MarketBar

READONLY_DATABASE_URL = os.environ.get(
    "READONLY_DATABASE_URL",
    "postgresql://readonly_agent:readonly_pw@localhost:5432/lens",
)
if not os.path.exists("/.dockerenv") and "@db:" in READONLY_DATABASE_URL:
    READONLY_DATABASE_URL = READONLY_DATABASE_URL.replace("@db:", "@localhost:")

readonly_engine = create_engine(
    READONLY_DATABASE_URL,
    connect_args={"options": "-c statement_timeout=3000"},  # 3 second max
)


def get_price_history(db: Session, symbol: str, days: int = 30) -> dict:
    entity = db.query(Entity).filter(Entity.symbol == symbol).first()
    if not entity:
        return {"error": f"Unknown symbol: {symbol}"}

    bars = (
        db.query(MarketBar)
        .filter(MarketBar.entity_id == entity.id)
        .order_by(MarketBar.ts.desc())
        .limit(days)
        .all()
    )
    return {
        "symbol": symbol,
        "bars": [{"ts": str(b.ts), "close": b.close} for b in reversed(bars)],
    }


def get_recent_news(db: Session, symbol: str, limit: int = 5) -> dict:
    entity = db.query(Entity).filter(Entity.symbol == symbol).first()
    if not entity:
        return {"error": f"Unknown symbol: {symbol}"}

    docs = (
        db.query(Document)
        .filter(Document.entity_id == entity.id)
        .order_by(Document.published_at.desc())
        .limit(limit)
        .all()
    )
    return {
        "symbol": symbol,
        "articles": [
            {"title": d.title, "sentiment": d.sentiment_label, "published_at": str(d.published_at)}
            for d in docs
        ],
    }


def run_safe_sql_query(_db: Session, sql: str) -> dict:
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned.lower().startswith("select"):
        return {"error": "Only SELECT queries are permitted."}

    forbidden = ("insert", "update", "delete", "drop", "alter", "create", "truncate")
    if any(re.search(rf"\b{word}\b", cleaned, re.IGNORECASE) for word in forbidden):
        return {"error": "Only SELECT queries are permitted."}

    try:
        with readonly_engine.connect() as conn:
            result = conn.execute(text(f"SELECT * FROM ({cleaned}) AS sub LIMIT 100"))
            rows = [
                {
                    k: (v.isoformat() if hasattr(v, "isoformat") else v)
                    for k, v in row._mapping.items()
                }
                for row in result
            ]
            return {"rows": rows}
    except SQLAlchemyError as e:
        return {"error": str(e)}


TOOL_DEFINITIONS = [
    {
        "name": "get_price_history",
        "description": "Get recent daily closing prices for a stock symbol.",
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "days": {"type": "integer", "default": 30},
            },
            "required": ["symbol"],
        },
    },
    {
        "name": "get_recent_news",
        "description": "Get recent news headlines and sentiment for a stock symbol.",
        "input_schema": {
            "type": "object",
            "properties": {
                "symbol": {"type": "string"},
                "limit": {"type": "integer", "default": 5},
            },
            "required": ["symbol"],
        },
    },
    {
        "name": "run_safe_sql_query",
        "description": (
            "Run a read-only SQL SELECT query against the agent_market_summary view "
            "(columns: symbol, ts, close, volume) for any aggregations, rankings, or "
            "questions the other tools don't cover. Results are capped at 100 rows."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "sql": {"type": "string"},
            },
            "required": ["sql"],
        },
    },
]

TOOL_FUNCTIONS = {
    "get_price_history": get_price_history,
    "get_recent_news": get_recent_news,
    "run_safe_sql_query": run_safe_sql_query,
}
