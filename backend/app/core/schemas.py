from pydantic import BaseModel, ConfigDict, EmailStr


class UserCreate(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str


class RefreshRequest(BaseModel):
    refresh_token: str


class WatchlistCreate(BaseModel):
    symbol: str


class WatchlistOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entity_id: int
    symbol: str


class AlertCreate(BaseModel):
    symbol: str
    threshold_pct: float


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    entity_id: int
    threshold_pct: float
    is_active: bool
