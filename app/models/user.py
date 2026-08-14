from datetime import datetime, timezone
import json
from sqlalchemy import (
    Column, Integer, String, Text, Boolean, Float, DateTime, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from app.database import Base

def utcnow():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=True)
    address = Column(Text, nullable=True)
    profile_photo = Column(String(255), nullable=True)
    role = Column(String(50), default="customer")  # admin, provider, customer
    
    # Provider verification & profile fields
    is_verified = Column(Boolean, default=False)
    is_available = Column(Boolean, default=True)
    is_blocked = Column(Boolean, default=False)
    admin_notes = Column(Text, nullable=True)
    company_name = Column(String(255), nullable=True)
    hourly_rate = Column(Float, default=0.0)
    rating = Column(Float, default=5.0)
    completed_jobs = Column(Integer, default=0)
    experience_years = Column(Integer, default=0)
    qualification = Column(String(255), nullable=True)
    working_hours_start = Column(String(50), nullable=True, default="09:00")
    working_hours_end = Column(String(50), nullable=True, default="18:00")
    city = Column(String(100), nullable=True, default="Mumbai")
    state = Column(String(100), nullable=True, default="Maharashtra")
    service_areas = Column(Text, nullable=True)  # JSON or comma-separated
    certifications = Column(Text, nullable=True) # JSON or comma-separated
    fb_link = Column(String(255), nullable=True)
    ig_link = Column(String(255), nullable=True)
    li_link = Column(String(255), nullable=True)
    tw_link = Column(String(255), nullable=True)
    professional_title = Column(String(255), nullable=True)
    bio = Column(Text, nullable=True)
    category_id = Column(Integer, ForeignKey("service_categories.id"), nullable=True)

    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    # Relationships
    category = relationship("ServiceCategory", back_populates="providers")
    addresses = relationship("Address", back_populates="user", cascade="all, delete-orphan")
    bank_detail = relationship("ProviderBankDetail", back_populates="user", uselist=False, cascade="all, delete-orphan")
    holidays = relationship("ProviderHoliday", back_populates="user", cascade="all, delete-orphan")
    availability_schedules = relationship("AvailabilitySchedule", back_populates="user", cascade="all, delete-orphan")
    support_tickets = relationship("SupportTicket", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")
    payout_requests = relationship("PayoutRequest", back_populates="user", cascade="all, delete-orphan")
    proposals = relationship("Proposal", back_populates="provider", foreign_keys="Proposal.provider_id")
    customer_service_requests = relationship("ServiceRequest", back_populates="customer", foreign_keys="ServiceRequest.customer_id")
    assigned_service_requests = relationship("ServiceRequest", back_populates="assigned_provider", foreign_keys="ServiceRequest.assigned_provider_id")
    customer_bookings = relationship("Booking", back_populates="customer", foreign_keys="Booking.customer_id")
    provider_bookings = relationship("Booking", back_populates="provider", foreign_keys="Booking.provider_id")
    given_reviews = relationship("Review", back_populates="customer", foreign_keys="Review.customer_id")
    received_reviews = relationship("Review", back_populates="provider", foreign_keys="Review.provider_id")
    favorites = relationship("Favorite", back_populates="user", foreign_keys="Favorite.user_id", cascade="all, delete-orphan")

    @property
    def service_areas_list(self):
        if not self.service_areas:
            return []
        try:
            val = json.loads(self.service_areas)
            if isinstance(val, list):
                return val
        except Exception:
            pass
        return [x.strip() for x in self.service_areas.split(",") if x.strip()]

    @property
    def certifications_list(self):
        if not self.certifications:
            return []
        try:
            val = json.loads(self.certifications)
            if isinstance(val, list):
                return val
        except Exception:
            pass
        return [x.strip() for x in self.certifications.split(",") if x.strip()]


class Address(Base):
    __tablename__ = "addresses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(100), default="Home")
    address_line1 = Column(String(255), nullable=False)
    address_line2 = Column(String(255), nullable=True)
    city = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False)
    postal_code = Column(String(20), nullable=False)
    is_default = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="addresses")


class Favorite(Base):
    __tablename__ = "favorites"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    provider_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", foreign_keys=[user_id], back_populates="favorites")
    provider = relationship("User", foreign_keys=[provider_id])


class ProviderBankDetail(Base):
    __tablename__ = "provider_bank_details"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    account_holder_name = Column(String(255), nullable=True)
    account_number = Column(String(100), nullable=True)
    ifsc_code = Column(String(50), nullable=True)
    upi_id = Column(String(100), nullable=True)
    pan_number = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="bank_detail")


class ProviderHoliday(Base):
    __tablename__ = "provider_holidays"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    holiday_date = Column(String(50), nullable=False)  # YYYY-MM-DD
    reason = Column(String(255), nullable=True)
    is_recurring = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="holidays")


class AvailabilitySchedule(Base):
    __tablename__ = "availability_schedules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    day_of_week = Column(String(50), nullable=False)  # Monday, Tuesday, ...
    start_time = Column(String(50), nullable=True, default="09:00")
    end_time = Column(String(50), nullable=True, default="18:00")
    is_available = Column(Boolean, default=True)
    breaks = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="availability_schedules")
