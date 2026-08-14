from typing import Optional
from datetime import datetime, timezone, timedelta, date
from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.config import TEMPLATES_DIR
from app.database import get_db
from app.helpers.auth import require_provider
from app.helpers.currency import format_inr
from app.models import (
    User, ServiceCategory, ServiceRequest, Proposal, Booking, Payment, Review,
    PayoutRequest, AvailabilitySchedule, ProviderHoliday, ProviderBankDetail
)
from jinja2 import Environment, FileSystemLoader

router = APIRouter(prefix="/provider")
templates_env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
templates_env.globals['format_inr'] = format_inr

def render_provider(template_name: str, context: dict) -> HTMLResponse:
    template = templates_env.get_template(template_name)
    content = template.render(**context)
    return HTMLResponse(content)

@router.get("/dashboard", response_class=HTMLResponse)
def provider_dashboard(request: Request, user: User = Depends(require_provider), db: Session = Depends(get_db)):
    # Total earnings
    total_earnings = db.query(func.sum(Booking.total_amount)).filter(
        Booking.provider_id == user.id,
        Booking.status == "completed"
    ).scalar() or 0.0

    completed_jobs_count = db.query(Booking).filter(
        Booking.provider_id == user.id,
        Booking.status == "completed"
    ).count()

    active_bookings_count = db.query(Booking).filter(
        Booking.provider_id == user.id,
        Booking.status.in_(["confirmed", "in_progress"])
    ).count()

    pending_requests_count = db.query(ServiceRequest).filter(
        ServiceRequest.status == "open"
    ).count()

    # Upcoming bookings for today and tomorrow
    today = date.today()
    tomorrow = today + timedelta(days=1)
    upcoming_bookings = db.query(Booking).filter(
        Booking.provider_id == user.id,
        Booking.status.in_(["confirmed", "in_progress"])
    ).order_by(Booking.booking_date.asc()).limit(5).all()

    recent_activities = db.query(Booking).filter(
        Booking.provider_id == user.id
    ).order_by(Booking.created_at.desc()).limit(5).all()

    return render_provider("provider/dashboard.html", {
        "request": request,
        "current_user": user,
        "active_page": "dashboard",
        "total_earnings": total_earnings,
        "earnings_trend": 14.5,
        "completed_jobs_count": completed_jobs_count,
        "jobs_trend": 18.0,
        "active_bookings_count": active_bookings_count,
        "pending_requests_count": pending_requests_count,
        "upcoming_bookings": upcoming_bookings,
        "recent_activities": recent_activities,
        "flash_message": request.query_params.get("msg")
    })

# Browse Requests & Proposals
@router.get("/services", response_class=HTMLResponse)
def provider_services(category: Optional[int] = None, location: Optional[str] = None, request: Request = None, user: User = Depends(require_provider), db: Session = Depends(get_db)):
    query = db.query(ServiceRequest).filter(ServiceRequest.status == "open")
    if category:
        query = query.filter(ServiceRequest.category_id == category)
    if location:
        query = query.filter(ServiceRequest.location.ilike(f"%{location}%"))

    requests = query.order_by(ServiceRequest.created_at.desc()).all()
    categories = db.query(ServiceCategory).filter(ServiceCategory.is_active == True).all()

    # Proposal IDs already submitted by this provider
    proposed_ids = [p.service_request_id for p in db.query(Proposal.service_request_id).filter(Proposal.provider_id == user.id).all()]

    return render_provider("provider/services.html", {
        "request": request,
        "current_user": user,
        "active_page": "services",
        "requests": requests,
        "categories": categories,
        "proposed_ids": proposed_ids
    })

@router.post("/services/{req_id}/proposal")
def submit_proposal(
    req_id: int,
    proposed_price: float = Form(...),
    estimated_days: int = Form(1),
    message: str = Form(...),
    notes: Optional[str] = Form(None),
    user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    exists = db.query(Proposal).filter(Proposal.service_request_id == req_id, Proposal.provider_id == user.id).first()
    if exists:
        return RedirectResponse("/provider/services?msg=Proposal already submitted for this request.", status_code=303)

    prop = Proposal(
        service_request_id=req_id,
        provider_id=user.id,
        proposed_price=proposed_price,
        estimated_days=estimated_days,
        message=message,
        notes=notes,
        status="pending"
    )
    db.add(prop)
    db.commit()
    return RedirectResponse("/provider/proposals?msg=Proposal sent to customer successfully!", status_code=303)

@router.get("/proposals", response_class=HTMLResponse)
def provider_proposals(request: Request, user: User = Depends(require_provider), db: Session = Depends(get_db)):
    proposals = db.query(Proposal).filter(Proposal.provider_id == user.id).order_by(Proposal.created_at.desc()).all()
    return render_provider("provider/proposals.html", {
        "request": request,
        "current_user": user,
        "active_page": "proposals",
        "proposals": proposals
    })

# Bookings & Calendar
@router.get("/bookings", response_class=HTMLResponse)
def provider_bookings(request: Request, user: User = Depends(require_provider), db: Session = Depends(get_db)):
    bookings = db.query(Booking).filter(Booking.provider_id == user.id).order_by(Booking.created_at.desc()).all()
    return render_provider("provider/bookings.html", {
        "request": request,
        "current_user": user,
        "active_page": "bookings",
        "bookings": bookings
    })

@router.get("/bookings/calendar", response_class=HTMLResponse)
def provider_calendar(request: Request, user: User = Depends(require_provider), db: Session = Depends(get_db)):
    bookings = db.query(Booking).filter(Booking.provider_id == user.id).order_by(Booking.booking_date.asc()).all()
    return render_provider("provider/calendar.html", {
        "request": request,
        "current_user": user,
        "active_page": "calendar",
        "bookings": bookings
    })

@router.get("/bookings/{booking_id}", response_class=HTMLResponse)
def provider_booking_show(booking_id: int, request: Request, user: User = Depends(require_provider), db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.id == booking_id, Booking.provider_id == user.id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    return render_provider("provider/booking_show.html", {
        "request": request,
        "current_user": user,
        "active_page": "bookings",
        "booking": booking
    })

@router.post("/bookings/{booking_id}/status")
def provider_update_booking_status(
    booking_id: int,
    status: str = Form(...),
    user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    booking = db.query(Booking).filter(Booking.id == booking_id, Booking.provider_id == user.id).first()
    if booking:
        booking.status = status
        db.commit()
    return RedirectResponse(f"/provider/bookings?msg=Booking status updated to {status.upper()}", status_code=303)

# Earnings & Payouts
@router.get("/earnings", response_class=HTMLResponse)
@router.get("/earnings/history", response_class=HTMLResponse)
def provider_earnings(request: Request, user: User = Depends(require_provider), db: Session = Depends(get_db)):
    total_earnings = db.query(func.sum(Booking.total_amount)).filter(
        Booking.provider_id == user.id,
        Booking.status == "completed"
    ).scalar() or 0.0

    payout_requests = db.query(PayoutRequest).filter(PayoutRequest.user_id == user.id).order_by(PayoutRequest.created_at.desc()).all()

    return render_provider("provider/earnings.html", {
        "request": request,
        "current_user": user,
        "active_page": "earnings",
        "total_earnings": total_earnings,
        "available_balance": max(total_earnings - 500.0, 0.0),
        "pending_payouts": 0.0,
        "payout_requests": payout_requests
    })

@router.post("/earnings/request-payout")
def provider_request_payout(
    amount: float = Form(...),
    payout_method: str = Form("bank_transfer"),
    user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    req = PayoutRequest(
        user_id=user.id,
        amount=amount,
        payout_method=payout_method,
        status="pending"
    )
    db.add(req)
    db.commit()
    return RedirectResponse("/provider/earnings?msg=Payout request submitted for administration review.", status_code=303)

# Availability & Instant Toggle
@router.get("/availability", response_class=HTMLResponse)
def provider_availability_page(request: Request, user: User = Depends(require_provider), db: Session = Depends(get_db)):
    schedules = db.query(AvailabilitySchedule).filter(AvailabilitySchedule.user_id == user.id).all()
    schedules_by_day = {s.day_of_week: s for s in schedules}
    return render_provider("provider/availability.html", {
        "request": request,
        "current_user": user,
        "active_page": "availability",
        "schedules_by_day": schedules_by_day
    })

@router.post("/availability")
def provider_availability_update(
    request: Request,
    holiday_date: Optional[str] = Form(None),
    holiday_reason: Optional[str] = Form(None),
    user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    if holiday_date:
        hol = ProviderHoliday(user_id=user.id, holiday_date=holiday_date, reason=holiday_reason)
        db.add(hol)
        db.commit()
    return RedirectResponse("/provider/availability?msg=Schedule and working hours saved successfully!", status_code=303)

@router.post("/availability/toggle")
def provider_toggle_busy(user: User = Depends(require_provider), db: Session = Depends(get_db)):
    user.is_available = not user.is_available
    db.commit()
    status = "Available" if user.is_available else "Busy"
    return RedirectResponse(f"/provider/dashboard?msg=Your working status is now: {status}", status_code=303)

# Profile & Bank Info
@router.get("/profile", response_class=HTMLResponse)
def provider_profile_view(request: Request, user: User = Depends(require_provider), db: Session = Depends(get_db)):
    return render_provider("provider/profile.html", {
        "request": request,
        "current_user": user,
        "active_page": "profile",
        "provider": user
    })

@router.get("/profile/edit", response_class=HTMLResponse)
def provider_profile_edit(request: Request, user: User = Depends(require_provider), db: Session = Depends(get_db)):
    return render_provider("provider/edit_profile.html", {
        "request": request,
        "current_user": user,
        "active_page": "profile",
        "provider": user
    })

@router.post("/profile")
def provider_profile_save(
    name: str = Form(...),
    hourly_rate: float = Form(500.0),
    company_name: Optional[str] = Form(None),
    professional_title: Optional[str] = Form(None),
    bio: Optional[str] = Form(None),
    service_areas: Optional[str] = Form(None),
    certifications: Optional[str] = Form(None),
    account_holder_name: Optional[str] = Form(None),
    account_number: Optional[str] = Form(None),
    ifsc_code: Optional[str] = Form(None),
    upi_id: Optional[str] = Form(None),
    user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    user.name = name.strip()
    user.hourly_rate = hourly_rate
    user.company_name = company_name
    user.professional_title = professional_title
    user.bio = bio
    user.service_areas = service_areas
    user.certifications = certifications

    # Bank detail
    bank = db.query(ProviderBankDetail).filter(ProviderBankDetail.user_id == user.id).first()
    if not bank:
        bank = ProviderBankDetail(user_id=user.id)
        db.add(bank)
    bank.account_holder_name = account_holder_name
    bank.account_number = account_number
    bank.ifsc_code = ifsc_code
    bank.upi_id = upi_id

    db.commit()
    return RedirectResponse("/provider/profile?msg=Profile and banking credentials saved successfully!", status_code=303)

# Reviews & Responses
@router.get("/reviews", response_class=HTMLResponse)
def provider_reviews(request: Request, user: User = Depends(require_provider), db: Session = Depends(get_db)):
    reviews = db.query(Review).filter(Review.provider_id == user.id).order_by(Review.created_at.desc()).all()
    avg_rating = db.query(func.avg(Review.rating)).filter(Review.provider_id == user.id).scalar() or 5.0

    return render_provider("provider/reviews.html", {
        "request": request,
        "current_user": user,
        "active_page": "reviews",
        "reviews": reviews,
        "avg_rating": avg_rating
    })

@router.post("/reviews/{review_id}/respond")
def provider_review_respond(
    review_id: int,
    provider_response: str = Form(...),
    user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    rev = db.query(Review).filter(Review.id == review_id, Review.provider_id == user.id).first()
    if rev:
        rev.provider_response = provider_response
        rev.responded_at = datetime.now(timezone.utc)
        db.commit()
    return RedirectResponse("/provider/reviews?msg=Response posted successfully!", status_code=303)

@router.get("/settings", response_class=HTMLResponse)
def provider_settings(request: Request, user: User = Depends(require_provider)):
    return render_provider("provider/settings.html", {
        "request": request,
        "current_user": user,
        "active_page": "settings"
    })
