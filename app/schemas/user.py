from typing import Optional, List
from datetime import datetime, date
from pydantic import BaseModel, EmailStr

class UserBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    address: Optional[str] = None
    role: str = "customer"

class UserCreate(UserBase):
    password: str

class UserUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    company_name: Optional[str] = None
    bio: Optional[str] = None
    hourly_rate: Optional[float] = None
    experience_years: Optional[int] = None
    qualification: Optional[str] = None
    professional_title: Optional[str] = None
    fb_link: Optional[str] = None
    ig_link: Optional[str] = None
    li_link: Optional[str] = None
    tw_link: Optional[str] = None

class UserOut(UserBase):
    id: int
    is_verified: bool
    is_available: bool
    is_blocked: bool
    rating: float
    completed_jobs: int
    hourly_rate: float
    city: Optional[str] = None
    state: Optional[str] = None
    professional_title: Optional[str] = None
    company_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class AddressSchema(BaseModel):
    id: Optional[int] = None
    title: str = "Home"
    address_line1: str
    address_line2: Optional[str] = None
    city: str
    state: str
    postal_code: str
    is_default: bool = False

    class Config:
        from_attributes = True

class BankDetailSchema(BaseModel):
    account_holder_name: Optional[str] = None
    account_number: Optional[str] = None
    ifsc_code: Optional[str] = None
    upi_id: Optional[str] = None
    pan_number: Optional[str] = None

    class Config:
        from_attributes = True
