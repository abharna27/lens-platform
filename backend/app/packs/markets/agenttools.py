from sqlalchemy.orm import Session

from app.core.models import Document, Entity
from app.packs.markets.models import MarketBar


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
]

TOOL_FUNCTIONS = {
    "get_price_history": get_price_history,
    "get_recent_news": get_recent_news,
}