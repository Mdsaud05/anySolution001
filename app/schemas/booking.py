from typing import Optional
from datetime import date, datetime
from pydantic import BaseModel

class BookingCreate(BaseModel):
    service_request_id: Optional[int] = None
    provider_id: Optional[int] = None
    booking_date: Optional[date] = None
    start_time: Optional[str] = "09:00"
    end_time: Optional[str] = "10:00"
    total_amount: float = 0.0
    customer_notes: Optional[str] = None

class QuickBookingCreate(BaseModel):
    name: str
    phone: str
    email: Optional[str] = None
    service_date: datetime
    notes: Optional[str] = None
