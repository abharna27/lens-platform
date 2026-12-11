import json
import os

import redis
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import asc
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.models import Entity
from app.packs.markets.agent import run_agent
from app.packs.markets.analytics import bars_to_dataframe, correlation_matrix
from app.packs.markets.models import MarketBar
from app.packs.markets.schemas import EntityOut, MarketBarOut

router = APIRouter(prefix="/api/v1", tags=["markets"])

REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
if not os.path.exists("/.dockerenv") and "://redis:" in REDIS_URL:
    REDIS_URL = REDIS_URL.replace("://redis:", "://localhost:")

redis_client = redis.from_url(REDIS_URL)


@router.get("/entities", response_model=list[EntityOut])
def list_entities(db: Session = Depends(get_db)):
    return db.query(Entity).order_by(Entity.symbol).all()


@router.get("/entities/{symbol}/bars", response_model=list[MarketBarOut])
def get_bars(
    symbol: str,
    limit: int = Query(default=100, le=1000),
    db: Session = Depends(get_db),
):
    entity = db.query(Entity).filter(Entity.symbol == symbol).first()
    if not entity:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {symbol}")

    bars = (
        db.query(MarketBar)
        .filter(MarketBar.entity_id == entity.id)
        .order_by(asc(MarketBar.ts))
        .limit(limit)
        .all()
    )
    return bars


@router.get("/analytics/correlation")
def get_correlation(symbols: str, db: Session = Depends(get_db)):
    cache_key = f"correlation:{symbols}"
    cached = redis_client.get(cache_key)
    if cached:
        return json.loads(cached)

    symbol_list = [s.strip() for s in symbols.split(",") if s.strip()]
    price_series = {}

    for symbol in symbol_list:
        entity = db.query(Entity).filter(Entity.symbol == symbol).first()
        if not entity:
            raise HTTPException(status_code=404, detail=f"Unknown symbol: {symbol}")
        bars = (
            db.query(MarketBar)
            .filter(MarketBar.entity_id == entity.id)
            .order_by(MarketBar.ts)
            .all()
        )
        df = bars_to_dataframe([{"ts": b.ts, "close": b.close} for b in bars])
        price_series[symbol] = df["close"]

    corr = correlation_matrix(price_series)
    result = corr.to_dict()
    redis_client.setex(cache_key, 3600, json.dumps(result))
    return result

@router.post("/agent/ask")
def ask_agent(question: str, db: Session = Depends(get_db)):
    answer = run_agent(db, question)
    return {"answer": answer}

