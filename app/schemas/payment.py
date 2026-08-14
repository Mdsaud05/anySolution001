from typing import Optional
from datetime import datetime
from pydantic import BaseModel

class PaymentCreate(BaseModel):
    booking_id: int
    amount: float
    payment_method: str = "upi"

class RefundRequest(BaseModel):
    refund_amount: float
    refund_reason: Optional[str] = "Customer refund"

class PayoutCreate(BaseModel):
    amount: float
    payout_method: str = "bank_transfer"
