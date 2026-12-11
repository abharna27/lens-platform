from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.limiter import limiter
from app.core.models import Alert, Entity, User, Watchlist
from app.core.schemas import (
    AlertCreate,
    AlertOut,
    RefreshRequest,
    UserCreate,
    UserOut,
    WatchlistCreate,
    WatchlistOut,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
user_router = APIRouter(prefix="/api/v1", tags=["watchlists-and-alerts"])


@router.post("/register", response_model=UserOut, status_code=201)
@limiter.limit("10/minute")
def register(request: Request, payload: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(email=payload.email, hashed_password=hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login")
@limiter.limit("10/minute")
def login(request: Request, payload: UserCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    return {
        "access_token": create_access_token(user.id),
        "refresh_token": create_refresh_token(user.id),
        "token_type": "bearer",
    }


@router.post("/refresh")
def refresh_token(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        decoded = decode_token(payload.refresh_token)
    except ValueError as err:
        raise HTTPException(status_code=401, detail="Invalid or expired token") from err

    if decoded.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Wrong token type")

    user = db.query(User).filter(User.id == int(decoded["sub"])).first()
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
    }


@router.get("/me", response_model=UserOut)
def read_me(current_user: User = Depends(get_current_user)):
    return current_user


@user_router.get("/watchlists", response_model=list[WatchlistOut])
def list_watchlists(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Watchlist, Entity.symbol)
        .join(Entity, Watchlist.entity_id == Entity.id)
        .filter(Watchlist.user_id == current_user.id)
        .all()
    )
    return [
        WatchlistOut(id=w.id, entity_id=w.entity_id, symbol=symbol)
        for w, symbol in rows
    ]


@user_router.post("/watchlists", response_model=WatchlistOut, status_code=201)
def add_watchlist(
    payload: WatchlistCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entity = db.query(Entity).filter(Entity.symbol == payload.symbol).first()
    if not entity:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {payload.symbol}")

    item = Watchlist(user_id=current_user.id, entity_id=entity.id)
    db.add(item)
    db.commit()
    db.refresh(item)
    return WatchlistOut(id=item.id, entity_id=item.entity_id, symbol=entity.symbol)


@user_router.get("/watchlists/{watchlist_id}", response_model=WatchlistOut)
def get_watchlist_item(
    watchlist_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(Watchlist, Entity.symbol)
        .join(Entity, Watchlist.entity_id == Entity.id)
        .filter(Watchlist.id == watchlist_id, Watchlist.user_id == current_user.id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Watchlist item not found")
    item, symbol = row
    return WatchlistOut(id=item.id, entity_id=item.entity_id, symbol=symbol)


@user_router.delete("/watchlists/{watchlist_id}", status_code=204)
def delete_watchlist_item(
    watchlist_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(Watchlist)
        .filter(Watchlist.id == watchlist_id, Watchlist.user_id == current_user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Watchlist item not found")
    db.delete(item)
    db.commit()


@user_router.get("/alerts", response_model=list[AlertOut])
def list_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(Alert).filter(Alert.user_id == current_user.id).all()


@user_router.post("/alerts", response_model=AlertOut, status_code=201)
def create_alert(
    payload: AlertCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    entity = db.query(Entity).filter(Entity.symbol == payload.symbol).first()
    if not entity:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {payload.symbol}")

    alert = Alert(
        user_id=current_user.id,
        entity_id=entity.id,
        threshold_pct=payload.threshold_pct,
    )
    db.add(alert)
    db.commit()
    db.refresh(alert)
    return alert


@user_router.delete("/alerts/{alert_id}", status_code=204)
def delete_alert(
    alert_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    alert = (
        db.query(Alert)
        .filter(Alert.id == alert_id, Alert.user_id == current_user.id)
        .first()
    )
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    db.delete(alert)
    db.commit()
