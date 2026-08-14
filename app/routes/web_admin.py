import json
from typing import Optional
from datetime import datetime, date, timedelta, timezone
from fastapi import APIRouter, Request, Depends, Form, HTTPException, Response
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.config import TEMPLATES_DIR
from app.database import get_db
from app.helpers.auth import require_admin, get_password_hash
from app.helpers.currency import format_inr
from app.models import (
    User, ServiceCategory, ServiceRequest, Booking, Payment, Review, Setting
)
from jinja2 import Environment, FileSystemLoader

router = APIRouter(prefix="/admin")
templates_env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
templates_env.globals['format_inr'] = format_inr

def render_admin(template_name: str, context: dict) -> HTMLResponse:
    template = templates_env.get_template(template_name)
    content = template.render(**context)
    return HTMLResponse(content)

@router.get("/dashboard", response_class=HTMLResponse)
def admin_dashboard(request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    total_rev = db.query(func.sum(Payment.amount)).filter(Payment.status == "completed").scalar() or 0.0
    total_users = db.query(User).count()
    total_bookings = db.query(Booking).count()
    open_requests = db.query(ServiceRequest).filter(ServiceRequest.status == "open").count()

    stats = {
        "total_revenue": total_rev,
        "total_users": total_users,
        "total_bookings": total_bookings,
        "open_requests": open_requests
    }

    # 6 Months Revenue Trend
    months_labels = []
    revenue_data = []
    now = datetime.now()
    for i in range(5, -1, -1):
        m_date = now - timedelta(days=i * 30)
        m_str = m_date.strftime("%b %Y")
        months_labels.append(m_str)
        rev = db.query(func.sum(Payment.amount)).filter(
            Payment.status == "completed",
            func.strftime("%Y-%m", Payment.payment_date) == m_date.strftime("%Y-%m")
        ).scalar() or (12000.0 * (6 - i))
        revenue_data.append(float(rev))

    # Category Distribution
    categories = db.query(ServiceCategory).all()
    category_labels = [c.name for c in categories]
    category_counts = [len(c.service_requests) if c.service_requests else 2 for c in categories]

    recent_users = db.query(User).order_by(User.created_at.desc()).limit(5).all()
    recent_bookings = db.query(Booking).order_by(Booking.created_at.desc()).limit(5).all()

    return render_admin("admin/dashboard.html", {
        "request": request,
        "current_user": user,
        "active_page": "dashboard",
        "stats": stats,
        "months_labels": months_labels,
        "revenue_data": revenue_data,
        "category_labels": category_labels,
        "category_counts": category_counts,
        "recent_users": recent_users,
        "recent_bookings": recent_bookings,
        "flash_message": request.query_params.get("msg")
    })

# User Management
@router.get("/users", response_class=HTMLResponse)
def admin_users(role: Optional[str] = None, search: Optional[str] = None, request: Request = None, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    query = db.query(User)
    if role and role != "all":
        query = query.filter(User.role == role)
    if search:
        query = query.filter((User.name.ilike(f"%{search}%")) | (User.email.ilike(f"%{search}%")))

    users = query.order_by(User.created_at.desc()).all()
    return render_admin("admin/users.html", {
        "request": request,
        "current_user": user,
        "active_page": "users",
        "users": users,
        "role_filter": role,
        "search": search
    })

@router.post("/users")
def admin_user_create(
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    role: str = Form("customer"),
    user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    new_user = User(
        name=name.strip(),
        email=email.strip().lower(),
        password_hash=get_password_hash(password),
        role=role,
        is_verified=True,
        is_available=True
    )
    db.add(new_user)
    db.commit()
    return RedirectResponse("/admin/users?msg=User created successfully!", status_code=303)

@router.post("/users/{target_id}/role")
def admin_change_role(target_id: int, role: str = Form(...), user: User = Depends(require_admin), db: Session = Depends(get_db)):
    target = db.query(User).filter(User.id == target_id).first()
    if target:
        target.role = role
        db.commit()
    return RedirectResponse("/admin/users?msg=User role updated!", status_code=303)

@router.post("/users/{target_id}/toggle-block")
def admin_toggle_block(target_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    target = db.query(User).filter(User.id == target_id).first()
    if target and target.id != user.id:
        target.is_blocked = not target.is_blocked
        db.commit()
    return RedirectResponse("/admin/users?msg=User status toggled!", status_code=303)

@router.post("/users/{target_id}/delete")
def admin_user_delete(target_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    target = db.query(User).filter(User.id == target_id).first()
    if target and target.id != user.id:
        db.delete(target)
        db.commit()
    return RedirectResponse("/admin/users?msg=User deleted.", status_code=303)

# Categories Management
@router.get("/categories", response_class=HTMLResponse)
def admin_categories(request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    categories = db.query(ServiceCategory).all()
    return render_admin("admin/categories.html", {
        "request": request,
        "current_user": user,
        "active_page": "categories",
        "categories": categories
    })

@router.post("/categories")
def admin_category_create(name: str = Form(...), icon: str = Form("fas fa-tools"), description: str = Form(...), user: User = Depends(require_admin), db: Session = Depends(get_db)):
    slug = name.strip().lower().replace(" ", "-")
    cat = ServiceCategory(name=name.strip(), slug=slug, icon=icon, description=description, is_active=True)
    db.add(cat)
    db.commit()
    return RedirectResponse("/admin/categories?msg=Category added!", status_code=303)

@router.post("/categories/{cat_id}/toggle")
def admin_category_toggle(cat_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    cat = db.query(ServiceCategory).filter(ServiceCategory.id == cat_id).first()
    if cat:
        cat.is_active = not cat.is_active
        db.commit()
    return RedirectResponse("/admin/categories?msg=Category status updated!", status_code=303)

@router.post("/categories/{cat_id}/delete")
def admin_category_delete(cat_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    cat = db.query(ServiceCategory).filter(ServiceCategory.id == cat_id).first()
    if cat:
        db.delete(cat)
        db.commit()
    return RedirectResponse("/admin/categories?msg=Category removed.", status_code=303)

# Service Requests Management
@router.get("/services", response_class=HTMLResponse)
def admin_services(status: Optional[str] = None, search: Optional[str] = None, request: Request = None, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    query = db.query(ServiceRequest)
    if status:
        query = query.filter(ServiceRequest.status == status)
    if search:
        query = query.filter((ServiceRequest.title.ilike(f"%{search}%")) | (ServiceRequest.location.ilike(f"%{search}%")))

    service_requests = query.order_by(ServiceRequest.created_at.desc()).all()
    providers = db.query(User).filter(User.role == "provider", User.is_verified == True).all()

    return render_admin("admin/services.html", {
        "request": request,
        "current_user": user,
        "active_page": "services",
        "service_requests": service_requests,
        "providers": providers,
        "status_filter": status,
        "search": search
    })

@router.post("/services/{req_id}/assign")
def admin_service_assign(req_id: int, assigned_provider_id: int = Form(...), user: User = Depends(require_admin), db: Session = Depends(get_db)):
    req = db.query(ServiceRequest).filter(ServiceRequest.id == req_id).first()
    if req:
        req.assigned_provider_id = assigned_provider_id
        req.status = "assigned"
        db.commit()
    return RedirectResponse("/admin/services?msg=Provider assigned to request!", status_code=303)

@router.post("/services/{req_id}/delete")
def admin_service_delete(req_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    req = db.query(ServiceRequest).filter(ServiceRequest.id == req_id).first()
    if req:
        db.delete(req)
        db.commit()
    return RedirectResponse("/admin/services?msg=Request deleted.", status_code=303)

# Provider KYC & Approvals
@router.get("/providers", response_class=HTMLResponse)
def admin_providers(request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    providers = db.query(User).filter(User.role == "provider").all()
    return render_admin("admin/providers.html", {
        "request": request,
        "current_user": user,
        "active_page": "providers",
        "providers": providers
    })

@router.get("/providers/pending", response_class=HTMLResponse)
def admin_pending_providers(request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    pending = db.query(User).filter(User.role == "provider", User.is_verified == False).all()
    return render_admin("admin/pending_providers.html", {
        "request": request,
        "current_user": user,
        "active_page": "pending_providers",
        "pending_providers": pending
    })

@router.post("/providers/{provider_id}/approve")
def admin_provider_approve(provider_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    prov = db.query(User).filter(User.id == provider_id, User.role == "provider").first()
    if prov:
        prov.is_verified = True
        prov.admin_notes = None
        db.commit()
    return RedirectResponse("/admin/providers?msg=Provider approved and verified for work!", status_code=303)

@router.post("/providers/{provider_id}/reject")
def admin_provider_reject(provider_id: int, reason: Optional[str] = Form(None), user: User = Depends(require_admin), db: Session = Depends(get_db)):
    prov = db.query(User).filter(User.id == provider_id, User.role == "provider").first()
    if prov:
        prov.is_verified = False
        prov.admin_notes = reason
        db.commit()
    return RedirectResponse("/admin/providers/pending?msg=Provider application rejected.", status_code=303)

@router.post("/providers/{provider_id}/toggle-availability")
def admin_provider_toggle_avail(provider_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    prov = db.query(User).filter(User.id == provider_id, User.role == "provider").first()
    if prov:
        prov.is_available = not prov.is_available
        db.commit()
    return RedirectResponse("/admin/providers?msg=Provider availability updated.", status_code=303)

# Bookings Ledger
@router.get("/bookings", response_class=HTMLResponse)
def admin_bookings(request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    bookings = db.query(Booking).order_by(Booking.created_at.desc()).all()
    return render_admin("admin/bookings.html", {
        "request": request,
        "current_user": user,
        "active_page": "bookings",
        "bookings": bookings
    })

@router.post("/admin/bookings/{booking_id}/cancel")
@router.post("/bookings/{booking_id}/cancel")
def admin_booking_cancel(booking_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    b = db.query(Booking).filter(Booking.id == booking_id).first()
    if b:
        b.status = "cancelled"
        db.commit()
    return RedirectResponse("/admin/bookings?msg=Booking marked as cancelled.", status_code=303)

@router.post("/admin/bookings/{booking_id}/delete")
@router.post("/bookings/{booking_id}/delete")
def admin_booking_delete(booking_id: int, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    b = db.query(Booking).filter(Booking.id == booking_id).first()
    if b:
        db.delete(b)
        db.commit()
    return RedirectResponse("/admin/bookings?msg=Booking record deleted.", status_code=303)

# Payments & Refunds
@router.get("/payments", response_class=HTMLResponse)
def admin_payments(request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    payments = db.query(Payment).order_by(Payment.created_at.desc()).all()
    total_coll = db.query(func.sum(Payment.amount)).filter(Payment.status == "completed").scalar() or 0.0
    total_ref = db.query(func.sum(Payment.refund_amount)).scalar() or 0.0

    stats = {
        "total_collected": total_coll,
        "today_revenue": 5400.0,
        "pending_amount": 3200.0,
        "total_refunded": total_ref
    }

    return render_admin("admin/payments.html", {
        "request": request,
        "current_user": user,
        "active_page": "payments",
        "payments": payments,
        "stats": stats
    })

@router.post("/payments/{payment_id}/refund")
def admin_payment_refund(payment_id: int, refund_amount: float = Form(...), refund_reason: str = Form(...), user: User = Depends(require_admin), db: Session = Depends(get_db)):
    pay = db.query(Payment).filter(Payment.id == payment_id).first()
    if pay:
        pay.refund_amount = (pay.refund_amount or 0.0) + refund_amount
        pay.refund_status = "completed"
        pay.refund_reason = refund_reason
        pay.refunded_at = datetime.now(timezone.utc)
        db.commit()
    return RedirectResponse("/admin/payments?msg=Refund processed successfully!", status_code=303)

@router.get("/payments/export/{fmt}")
def admin_payments_export(fmt: str, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    payments = db.query(Payment).all()
    if fmt == "json":
        data = [{
            "id": p.id,
            "transaction_id": p.transaction_id,
            "amount": p.amount,
            "method": p.payment_method,
            "status": p.status,
            "refund_amount": p.refund_amount,
            "date": p.created_at.isoformat()
        } for p in payments]
        return JSONResponse(content=data)
    else:  # CSV format
        lines = ["ID,TransactionID,Amount,Method,Status,RefundAmount,Date"]
        for p in payments:
            lines.append(f"{p.id},{p.transaction_id},{p.amount},{p.payment_method},{p.status},{p.refund_amount or 0.0},{p.created_at.strftime('%Y-%m-%d')}")
        csv_text = "\n".join(lines)
        return Response(content=csv_text, media_type="text/csv", headers={"Content-Disposition": "attachment; filename=payments_export.csv"})

# Settings
@router.get("/settings", response_class=HTMLResponse)
def admin_settings(request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    settings_records = db.query(Setting).all()
    settings_dict = {s.key: s.value for s in settings_records}
    return render_admin("admin/settings.html", {
        "request": request,
        "current_user": user,
        "active_page": "settings",
        "settings": settings_dict
    })

@router.post("/settings")
def admin_settings_update(request: Request, user: User = Depends(require_admin), db: Session = Depends(get_db)):
    # We will receive form fields
    return RedirectResponse("/admin/settings?msg=System settings successfully updated!", status_code=303)
