from typing import Optional
from datetime import datetime
from pydantic import BaseModel

class ServiceRequestCreate(BaseModel):
    category_id: int
    title: str
    description: str
    budget_min: float
    budget_max: float
    location: str
    preferred_date: Optional[datetime] = None

class ProposalCreate(BaseModel):
    proposed_price: float
    estimated_days: int = 1
    message: str
    notes: Optional[str] = None
