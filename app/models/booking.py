from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, Float, DateTime, ForeignKey, Date
)
from sqlalchemy.orm import relationship
from app.database import Base

def utcnow():
    return datetime.now(timezone.utc)

class Booking(Base):
    __tablename__ = "bookings"

    STATUS_PENDING = "pending"
    STATUS_CONFIRMED = "confirmed"
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_COMPLETED = "completed"
    STATUS_CANCELLED = "cancelled"
    STATUS_NO_SHOW = "no_show"

    STATUSES = [
        STATUS_PENDING,
        STATUS_CONFIRMED,
        STATUS_IN_PROGRESS,
        STATUS_COMPLETED,
        STATUS_CANCELLED,
        STATUS_NO_SHOW,
    ]

    PAYMENT_PENDING = "pending"
    PAYMENT_PAID = "paid"
    PAYMENT_REFUNDED = "refunded"

    PAYMENT_STATUSES = [
        PAYMENT_PENDING,
        PAYMENT_PAID,
        PAYMENT_REFUNDED,
    ]

    id = Column(Integer, primary_key=True, index=True)
    service_request_id = Column(Integer, ForeignKey("service_requests.id"), nullable=True)
    customer_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    provider_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    # For quick bookings (/book/{type})
    service_type = Column(String(100), nullable=True)
    name = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    email = Column(String(255), nullable=True)
    service_date = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)

    # Standard booking fields
    booking_date = Column(Date, nullable=True)
    start_time = Column(String(50), nullable=True)
    end_time = Column(String(50), nullable=True)
    status = Column(String(50), default=STATUS_PENDING, index=True)
    total_amount = Column(Float, default=0.0)
    payment_status = Column(String(50), default=PAYMENT_PENDING)
    payment_method = Column(String(50), default="online")
    transaction_id = Column(String(100), nullable=True)
    customer_notes = Column(Text, nullable=True)
    provider_notes = Column(Text, nullable=True)
    cancellation_reason = Column(Text, nullable=True)
    cancelled_by = Column(String(50), nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    confirmed_at = Column(DateTime, nullable=True)
    completion_notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    # Relationships
    service_request = relationship("ServiceRequest", back_populates="bookings")
    customer = relationship("User", foreign_keys=[customer_id], back_populates="customer_bookings")
    provider = relationship("User", foreign_keys=[provider_id], back_populates="provider_bookings")
    payments = relationship("Payment", back_populates="booking", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="booking", cascade="all, delete-orphan")

    @property
    def duration(self):
        if not self.start_time or not self.end_time:
            return "1 hour"
        try:
            t1 = datetime.strptime(self.start_time.split()[0], "%H:%M:%S" if ":" in self.start_time and len(self.start_time.split(":")) == 3 else "%H:%M")
            t2 = datetime.strptime(self.end_time.split()[0], "%H:%M:%S" if ":" in self.end_time and len(self.end_time.split(":")) == 3 else "%H:%M")
            diff = (t2 - t1).total_seconds() / 60
            if diff < 60:
                return f"{int(diff)} mins"
            hours = int(diff // 60)
            mins = int(diff % 60)
            return f"{hours}h {mins}m" if mins > 0 else f"{hours}h"
        except Exception:
            return "1 hour"
