from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import ServiceCategory, ServiceRequest, User, Booking, Payment
from app.schemas import (
    CategoryOut, CategoryCreate, UserOut, ServiceRequestCreate, BookingCreate, PaymentCreate
)

router = APIRouter(prefix="/api/v1", tags=["REST API"])

# Categories API
@router.get("/categories", response_model=List[CategoryOut])
def get_categories(db: Session = Depends(get_db)):
    """Fetch all active service categories."""
    return db.query(ServiceCategory).filter(ServiceCategory.is_active == True).all()

@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(cat: CategoryCreate, db: Session = Depends(get_db)):
    """Create a new service category."""
    slug = cat.slug or cat.name.lower().replace(" ", "-")
    db_cat = ServiceCategory(name=cat.name, slug=slug, description=cat.description, icon=cat.icon, is_active=cat.is_active)
    db.add(db_cat)
    db.commit()
    db.refresh(db_cat)
    return db_cat

# Providers API
@router.get("/providers", response_model=List[UserOut])
def get_providers(category_id: Optional[int] = None, city: Optional[str] = None, db: Session = Depends(get_db)):
    """Search and filter verified service providers."""
    query = db.query(User).filter(User.role == "provider", User.is_verified == True)
    if category_id:
        query = query.filter(User.category_id == category_id)
    if city:
        query = query.filter(User.city.ilike(f"%{city}%"))
    return query.all()

@router.get("/providers/{provider_id}", response_model=UserOut)
def get_provider(provider_id: int, db: Session = Depends(get_db)):
    """Get single provider details."""
    prov = db.query(User).filter(User.id == provider_id, User.role == "provider").first()
    if not prov:
        raise HTTPException(status_code=404, detail="Provider not found")
    return prov

# Service Requests API
@router.get("/services")
def list_service_requests(status: Optional[str] = None, db: Session = Depends(get_db)):
    """List open and assigned customer service requests."""
    query = db.query(ServiceRequest)
    if status:
        query = query.filter(ServiceRequest.status == status)
    return query.all()

# System Metrics API
@router.get("/stats")
def get_platform_stats(db: Session = Depends(get_db)):
    """Get high level operational KPIs."""
    return {
        "total_users": db.query(User).count(),
        "total_providers": db.query(User).filter(User.role == "provider").count(),
        "total_bookings": db.query(Booking).count(),
        "open_requests": db.query(ServiceRequest).filter(ServiceRequest.status == "open").count(),
    }
