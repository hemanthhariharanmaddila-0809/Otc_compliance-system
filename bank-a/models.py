from pydantic import BaseModel, Field
from typing import Optional

class LoginRequest(BaseModel):
    lei: str = Field(..., min_length=20, max_length=20)

class TradeInitiate(BaseModel):
    """Model for initiating a new trade"""
    counterparty_lei: str
    asset_class: str
    amount: float = 0
    is_cleared: bool = False
    platform: str = "OTC"
    is_cross_border: bool = False
    role: str = "creator"

class TradeAccept(BaseModel):
    """Model for accepting a trade"""
    trade_uuid: str

class TradeReject(BaseModel):
    """Model for rejecting a trade"""
    trade_uuid: str

class TradeResponse(BaseModel):
    """Response model for trade operations"""
    success: bool
    message: str
    trade: Optional[dict] = None
