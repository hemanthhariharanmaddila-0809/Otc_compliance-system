from pydantic import BaseModel, Field

class LoginRequest(BaseModel):
    lei: str = Field(..., min_length=20, max_length=20)

class TradeSubmit(BaseModel):
    bank_a_lei: str
    bank_b_lei: str
    asset_class: str
    is_cleared: bool
    platform: str
    is_cross_border: bool
    role: str
