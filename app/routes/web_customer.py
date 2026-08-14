from typing import Optional
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Request, Depends, Form, HTTPException, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.config import TEMPLATES_DIR
from app.database import get_db
from app.helpers.auth import require_customer, get_password_hash, verify_password
from app.helpers.currency import format_inr
from app.helpers.pdf import generate_receipt_pdf
from app.helpers.notifications import send_notification
from app.models import (
    User, ServiceCategory, ServiceRequest, Proposal, Booking, Payment, Review,
    Favorite, Address, SupportTicket, Notification
)
from jinja2 import Environment, FileSystemLoader

router = APIRouter(prefix="/customer")
templates_env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
templates_env.globals['format_inr'] = format_inr

def render_customer(template_name: str, context: dict) -> HTMLResponse:
    template = templates_env.get_template(template_name)
    content = template.render(**context)
    return HTMLResponse(content)

@router.get("/dashboard", response_class=HTMLResponse)
def customer_dashboard(request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    open_requests_count = db.query(ServiceRequest).filter(
        ServiceRequest.customer_id == user.id,
        ServiceRequest.status == "open"
    ).count()

    active_bookings_count = db.query(Booking).filter(
        Booking.customer_id == user.id,
        Booking.status.in_(["confirmed", "in_progress", "pending"])
    ).count()

    total_spent = db.query(func.sum(Payment.amount)).filter(
        Payment.customer_id == user.id,
        Payment.status == "completed"
    ).scalar() or 0.0

    favorites_count = db.query(Favorite).filter(Favorite.user_id == user.id).count()

    recent_requests = db.query(ServiceRequest).filter(
        ServiceRequest.customer_id == user.id
    ).order_by(ServiceRequest.created_at.desc()).limit(5).all()

    recent_bookings = db.query(Booking).filter(
        Booking.customer_id == user.id
    ).order_by(Booking.created_at.desc()).limit(5).all()

    return render_customer("customer/dashboard.html", {
        "request": request,
        "current_user": user,
        "active_page": "dashboard",
        "open_requests_count": open_requests_count,
        "active_bookings_count": active_bookings_count,
        "total_spent": total_spent,
        "favorites_count": favorites_count,
        "recent_requests": recent_requests,
        "recent_bookings": recent_bookings,
        "flash_message": request.query_params.get("msg"),
        "flash_error": request.query_params.get("error")
    })

# Service Requests
@router.get("/services", response_class=HTMLResponse)
def customer_services(request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    requests = db.query(ServiceRequest).filter(
        ServiceRequest.customer_id == user.id
    ).order_by(ServiceRequest.created_at.desc()).all()

    return render_customer("customer/service_requests.html", {
        "request": request,
        "current_user": user,
        "active_page": "services",
        "requests": requests
    })

@router.get("/services/create", response_class=HTMLResponse)
def customer_service_create(category_id: Optional[int] = None, request: Request = None, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    categories = db.query(ServiceCategory).filter(ServiceCategory.is_active == True).all()
    return render_customer("customer/create_service_request.html", {
        "request": request,
        "current_user": user,
        "active_page": "services",
        "categories": categories,
        "selected_category_id": category_id
    })

@router.post("/services")
def customer_service_store(
    category_id: int = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    budget_min: float = Form(...),
    budget_max: float = Form(...),
    location: str = Form(...),
    preferred_date: Optional[str] = Form(None),
    user: User = Depends(require_customer),
    db: Session = Depends(get_db)
):
    try:
        pdate = datetime.fromisoformat(preferred_date) if preferred_date else None
    except Exception:
        pdate = None

    req = ServiceRequest(
        customer_id=user.id,
        category_id=category_id,
        title=title,
        description=description,
        budget_min=budget_min,
        budget_max=budget_max,
        location=location,
        status="open",
        preferred_date=pdate,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7)
    )
    db.add(req)
    db.commit()
    return RedirectResponse("/customer/services?msg=Service request posted! Providers can now submit proposals for the next 7 days.", status_code=303)

@router.get("/services/{req_id}", response_class=HTMLResponse)
def customer_service_show(req_id: int, request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    service_request = db.query(ServiceRequest).filter(
        ServiceRequest.id == req_id,
        ServiceRequest.customer_id == user.id
    ).first()
    if not service_request:
        raise HTTPException(status_code=404, detail="Service request not found")

    proposals = db.query(Proposal).filter(Proposal.service_request_id == req_id).all()

    return render_customer("customer/show_service_request.html", {
        "request": request,
        "current_user": user,
        "active_page": "services",
        "service_request": service_request,
        "proposals": proposals
    })

@router.post("/services/{req_id}/accept-proposal/{proposal_id}")
def accept_proposal(req_id: int, proposal_id: int, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    service_request = db.query(ServiceRequest).filter(
        ServiceRequest.id == req_id,
        ServiceRequest.customer_id == user.id
    ).first()
    if not service_request:
        raise HTTPException(status_code=404, detail="Request not found")

    proposal = db.query(Proposal).filter(Proposal.id == proposal_id, Proposal.service_request_id == req_id).first()
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")

    # Update request & proposals
    service_request.status = "assigned"
    service_request.assigned_provider_id = proposal.provider_id

    proposal.status = "accepted"
    db.query(Proposal).filter(Proposal.service_request_id == req_id, Proposal.id != proposal_id).update({"status": "rejected"})

    # Create Booking
    booking = Booking(
        service_request_id=service_request.id,
        customer_id=user.id,
        provider_id=proposal.provider_id,
        booking_date=service_request.preferred_date.date() if service_request.preferred_date else datetime.now().date() + timedelta(days=1),
        start_time="10:00",
        end_time="12:00",
        status="confirmed",
        total_amount=proposal.proposed_price,
        payment_status="paid",
        payment_method="upi",
        transaction_id="TXN" + datetime.now().strftime("%Y%m%d%H%M%S")
    )
    db.add(booking)
    db.commit()
    db.refresh(booking)

    # Create Payment record
    payment = Payment(
        booking_id=booking.id,
        customer_id=user.id,
        provider_id=proposal.provider_id,
        amount=proposal.proposed_price,
        transaction_id=booking.transaction_id,
        payment_method="upi",
        status="completed",
        currency="INR"
    )
    db.add(payment)
    db.commit()

    # Notify provider
    send_notification(
        db,
        user_id=proposal.provider_id,
        title="Proposal Accepted!",
        message=f"Customer {user.name} accepted your proposal for '{service_request.title}'. Visit scheduled."
    )

    return RedirectResponse("/customer/bookings?msg=Proposal accepted and confirmed appointment created!", status_code=303)

# Bookings
@router.get("/bookings", response_class=HTMLResponse)
def customer_bookings(request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    bookings = db.query(Booking).filter(Booking.customer_id == user.id).order_by(Booking.created_at.desc()).all()
    return render_customer("customer/bookings.html", {
        "request": request,
        "current_user": user,
        "active_page": "bookings",
        "bookings": bookings
    })

@router.get("/bookings/{booking_id}", response_class=HTMLResponse)
def customer_booking_show(booking_id: int, request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.id == booking_id, Booking.customer_id == user.id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    return render_customer("customer/booking_show.html", {
        "request": request,
        "current_user": user,
        "active_page": "bookings",
        "booking": booking
    })

@router.post("/bookings/{booking_id}/confirm")
def confirm_booking_completion(booking_id: int, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.id == booking_id, Booking.customer_id == user.id).first()
    if booking:
        booking.status = "completed"
        booking.confirmed_at = datetime.now(timezone.utc)
        db.commit()
    return RedirectResponse(f"/customer/bookings/{booking_id}?msg=Booking confirmed as successfully completed!", status_code=303)

# Payments & Receipts
@router.get("/payments", response_class=HTMLResponse)
def customer_payments(request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    payments = db.query(Payment).filter(Payment.customer_id == user.id).order_by(Payment.created_at.desc()).all()
    return render_customer("customer/payments.html", {
        "request": request,
        "current_user": user,
        "active_page": "payments",
        "payments": payments
    })

@router.get("/payments/{payment_id}/receipt", response_class=HTMLResponse)
def customer_receipt(payment_id: int, request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    payment = db.query(Payment).filter(Payment.id == payment_id, Payment.customer_id == user.id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Receipt not found")
    return render_customer("customer/receipt.html", {
        "request": request,
        "current_user": user,
        "active_page": "payments",
        "payment": payment
    })

@router.get("/payments/{payment_id}/download")
def download_receipt_pdf(payment_id: int, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    payment = db.query(Payment).filter(Payment.id == payment_id, Payment.customer_id == user.id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Receipt not found")

    pdf_bytes = generate_receipt_pdf(
        payment=payment,
        booking=payment.booking,
        customer=user,
        provider=payment.provider
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Receipt-REC-{payment.id:06d}.pdf"}
    )

# Reviews
@router.get("/reviews", response_class=HTMLResponse)
def customer_reviews(request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    reviews = db.query(Review).filter(Review.customer_id == user.id).all()
    return render_customer("customer/reviews.html", {
        "request": request,
        "current_user": user,
        "active_page": "reviews",
        "reviews": reviews
    })

@router.get("/reviews/{booking_id}/create", response_class=HTMLResponse)
def customer_review_form(booking_id: int, request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.id == booking_id, Booking.customer_id == user.id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    return render_customer("customer/review_form.html", {
        "request": request,
        "current_user": user,
        "active_page": "reviews",
        "booking": booking
    })

@router.post("/reviews")
def customer_review_store(
    booking_id: int = Form(...),
    provider_id: int = Form(...),
    rating: int = Form(...),
    comment: str = Form(...),
    user: User = Depends(require_customer),
    db: Session = Depends(get_db)
):
    rev = Review(
        booking_id=booking_id,
        customer_id=user.id,
        provider_id=provider_id,
        rating=rating,
        comment=comment
    )
    db.add(rev)
    db.commit()
    return RedirectResponse("/customer/reviews?msg=Thank you for submitting your verified review!", status_code=303)

# Favorites
@router.get("/favorites", response_class=HTMLResponse)
def customer_favorites(request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    favorites = db.query(Favorite).filter(Favorite.user_id == user.id).all()
    return render_customer("customer/favorites.html", {
        "request": request,
        "current_user": user,
        "active_page": "favorites",
        "favorites": favorites
    })

@router.post("/favorites/toggle/{provider_id}")
def toggle_favorite(provider_id: int, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    fav = db.query(Favorite).filter(Favorite.user_id == user.id, Favorite.provider_id == provider_id).first()
    if fav:
        db.delete(fav)
    else:
        db.add(Favorite(user_id=user.id, provider_id=provider_id))
    db.commit()
    return RedirectResponse("/customer/favorites?msg=Favorites updated!", status_code=303)

# Addresses
@router.get("/addresses", response_class=HTMLResponse)
def customer_addresses(request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    addresses = db.query(Address).filter(Address.user_id == user.id).all()
    return render_customer("customer/addresses.html", {
        "request": request,
        "current_user": user,
        "active_page": "addresses",
        "addresses": addresses
    })

@router.post("/addresses")
def customer_address_store(
    title: str = Form("Home"),
    address_line1: str = Form(...),
    address_line2: Optional[str] = Form(None),
    city: str = Form("Mumbai"),
    state: str = Form("Maharashtra"),
    postal_code: str = Form(...),
    user: User = Depends(require_customer),
    db: Session = Depends(get_db)
):
    addr = Address(
        user_id=user.id,
        title=title,
        address_line1=address_line1,
        address_line2=address_line2,
        city=city,
        state=state,
        postal_code=postal_code
    )
    db.add(addr)
    db.commit()
    return RedirectResponse("/customer/addresses?msg=Address saved successfully!", status_code=303)

@router.post("/addresses/{address_id}/delete")
def customer_address_delete(address_id: int, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    addr = db.query(Address).filter(Address.id == address_id, Address.user_id == user.id).first()
    if addr:
        db.delete(addr)
        db.commit()
    return RedirectResponse("/customer/addresses?msg=Address removed!", status_code=303)

# Notifications
@router.get("/notifications", response_class=HTMLResponse)
def customer_notifications(request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    notifications = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).all()
    return render_customer("customer/notifications.html", {
        "request": request,
        "current_user": user,
        "active_page": "notifications",
        "notifications": notifications
    })

@router.post("/notifications/read-all")
def mark_all_notifications_read(user: User = Depends(require_customer), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id).update({"is_read": True})
    db.commit()
    return RedirectResponse("/customer/notifications", status_code=303)

@router.post("/notifications/{notif_id}/delete")
def delete_notification(notif_id: int, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    notif = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == user.id).first()
    if notif:
        db.delete(notif)
        db.commit()
    return RedirectResponse("/customer/notifications", status_code=303)

# Support Desk
@router.get("/support", response_class=HTMLResponse)
def customer_support(request: Request, user: User = Depends(require_customer), db: Session = Depends(get_db)):
    tickets = db.query(SupportTicket).filter(SupportTicket.user_id == user.id).order_by(SupportTicket.created_at.desc()).all()
    return render_customer("customer/support.html", {
        "request": request,
        "current_user": user,
        "active_page": "support",
        "tickets": tickets
    })

@router.post("/support")
def customer_support_store(
    subject: str = Form(...),
    priority: str = Form("medium"),
    description: str = Form(...),
    user: User = Depends(require_customer),
    db: Session = Depends(get_db)
):
    ticket = SupportTicket(
        user_id=user.id,
        subject=subject,
        priority=priority,
        description=description,
        status="open"
    )
    db.add(ticket)
    db.commit()
    return RedirectResponse("/customer/support?msg=Support ticket dispatched to our Mumbai response center.", status_code=303)

# Settings & Profile
@router.get("/settings", response_class=HTMLResponse)
def customer_settings(request: Request, user: User = Depends(require_customer)):
    return render_customer("customer/settings.html", {
        "request": request,
        "current_user": user,
        "active_page": "settings"
    })

@router.post("/profile")
def customer_profile_update(
    name: str = Form(...),
    email: str = Form(...),
    phone: Optional[str] = Form(None),
    city: Optional[str] = Form(None),
    user: User = Depends(require_customer),
    db: Session = Depends(get_db)
):
    user.name = name.strip()
    user.email = email.strip().lower()
    user.phone = phone
    user.city = city
    db.commit()
    return RedirectResponse("/customer/settings?msg=Profile information updated!", status_code=303)

@router.post("/settings/password")
def customer_password_update(
    current_password: str = Form(...),
    new_password: str = Form(...),
    user: User = Depends(require_customer),
    db: Session = Depends(get_db)
):
    if not verify_password(current_password, user.password_hash):
        return RedirectResponse("/customer/settings?error=Current password incorrect.", status_code=303)
    user.password_hash = get_password_hash(new_password)
    db.commit()
    return RedirectResponse("/customer/settings?msg=Password successfully updated!", status_code=303)
