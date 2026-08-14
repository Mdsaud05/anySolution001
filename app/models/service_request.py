from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, Float, DateTime, ForeignKey
)
from sqlalchemy.orm import relationship
from app.database import Base

def utcnow():
    return datetime.now(timezone.utc)

class ServiceRequest(Base):
    __tablename__ = "service_requests"

    STATUS_OPEN = "open"
    STATUS_ASSIGNED = "assigned"
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELLED = "cancelled"

    STATUSES = [
        STATUS_OPEN,
        STATUS_ASSIGNED,
        STATUS_IN_PROGRESS,
        STATUS_COMPLETED,
        STATUS_CANCELLED,
    ]

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    category_id = Column(Integer, ForeignKey("service_categories.id"), nullable=False)
    assigned_provider_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    budget_min = Column(Float, nullable=False)
    budget_max = Column(Float, nullable=False)
    location = Column(String(255), nullable=False)
    status = Column(String(50), default=STATUS_OPEN, index=True)
    preferred_date = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    # Relationships
    customer = relationship("User", foreign_keys=[customer_id], back_populates="customer_service_requests")
    assigned_provider = relationship("User", foreign_keys=[assigned_provider_id], back_populates="assigned_service_requests")
    category = relationship("ServiceCategory", back_populates="service_requests")
    proposals = relationship("Proposal", back_populates="service_request", cascade="all, delete-orphan")
    bookings = relationship("Booking", back_populates="service_request", cascade="all, delete-orphan")


class Proposal(Base):
    __tablename__ = "proposals"

    STATUS_PENDING = "pending"
    STATUS_ACCEPTED = "accepted"
    STATUS_REJECTED = "rejected"

    id = Column(Integer, primary_key=True, index=True)
    service_request_id = Column(Integer, ForeignKey("service_requests.id"), nullable=False)
    provider_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    proposed_price = Column(Float, nullable=False)
    estimated_days = Column(Integer, default=1)
    message = Column(Text, nullable=False)
    notes = Column(Text, nullable=True)
    status = Column(String(50), default=STATUS_PENDING)

    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    service_request = relationship("ServiceRequest", back_populates="proposals")
    provider = relationship("User", foreign_keys=[provider_id], back_populates="proposals")
