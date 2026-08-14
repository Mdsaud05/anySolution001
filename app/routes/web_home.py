from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.config import TEMPLATES_DIR
from app.database import get_db
from app.helpers.auth import get_current_user
from app.helpers.currency import format_inr
from app.models import (
    User, ServiceCategory, ServiceRequest, Booking, Review, ContactMessage, NewsletterSubscription
)
from jinja2 import Environment, FileSystemLoader

router = APIRouter()
templates_env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
templates_env.globals['format_inr'] = format_inr

def render_template(template_name: str, context: dict) -> HTMLResponse:
    template = templates_env.get_template(template_name)
    content = template.render(**context)
    return HTMLResponse(content)

@router.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    current_user = get_current_user(request, db)
    
    categories = db.query(ServiceCategory).filter(ServiceCategory.is_active == True).limit(8).all()
    featured_providers = db.query(User).filter(
        User.role == "provider",
        User.is_verified == True
    ).order_by(User.rating.desc()).limit(4).all()

    stats = {
        "customers": "10,000+",
        "providers": "500+",
        "completed": "25,000+",
        "cities": "50+",
    }

    return render_template("home/welcome.html", {
        "request": request,
        "current_user": current_user,
        "categories": categories,
        "featured_providers": featured_providers,
        "stats": stats,
        "flash_message": request.query_params.get("msg")
    })

@router.get("/category/{slug}", response_class=HTMLResponse)
def category_show(slug: str, request: Request, db: Session = Depends(get_db)):
    current_user = get_current_user(request, db)
    category = db.query(ServiceCategory).filter(ServiceCategory.slug == slug).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    providers = db.query(User).filter(
        User.role == "provider",
        User.category_id == category.id,
        User.is_verified == True
    ).all()

    return render_template("home/category_show.html", {
        "request": request,
        "current_user": current_user,
        "category": category,
        "providers": providers
    })

@router.get("/provider/{provider_id:int}", response_class=HTMLResponse)
def public_provider(provider_id: int, request: Request, db: Session = Depends(get_db)):
    current_user = get_current_user(request, db)
    provider = db.query(User).filter(User.id == provider_id, User.role == "provider").first()
    if not provider:
        raise HTTPException(status_code=404, detail="Provider not found")

    reviews = db.query(Review).filter(Review.provider_id == provider.id).order_by(Review.created_at.desc()).all()

    return render_template("home/public_provider.html", {
        "request": request,
        "current_user": current_user,
        "provider": provider,
        "reviews": reviews
    })

@router.get("/search", response_class=HTMLResponse)
def search(query: Optional[str] = None, location: Optional[str] = None, request: Request = None, db: Session = Depends(get_db)):
    current_user = get_current_user(request, db)
    q = query or ""
    loc = location or ""

    prov_query = db.query(User).filter(User.role == "provider")
    if q:
        prov_query = prov_query.filter(
            (User.professional_title.ilike(f"%{q}%")) |
            (User.bio.ilike(f"%{q}%")) |
            (User.name.ilike(f"%{q}%"))
        )
    if loc:
        prov_query = prov_query.filter(User.city.ilike(f"%{loc}%"))

    providers = prov_query.all()
    categories = db.query(ServiceCategory).filter(ServiceCategory.name.ilike(f"%{q}%")).all() if q else []

    return render_template("home/search_results.html", {
        "request": request,
        "current_user": current_user,
        "providers": providers,
        "categories": categories,
        "query": q,
        "location": loc
    })

@router.get("/book/{service_type}", response_class=HTMLResponse)
def book_form(service_type: str, request: Request, db: Session = Depends(get_db)):
    current_user = get_current_user(request, db)
    if service_type.lower() not in ["tiffin", "electrician"]:
        raise HTTPException(status_code=404, detail="Invalid booking type")
    return render_template("home/booking_form.html", {
        "request": request,
        "current_user": current_user,
        "type": service_type
    })

@router.post("/book/{service_type}")
def book_submit(
    service_type: str,
    name: str = Form(...),
    phone: str = Form(...),
    email: Optional[str] = Form(None),
    service_date: str = Form(...),
    notes: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    try:
        dt = datetime.fromisoformat(service_date)
    except Exception:
        dt = datetime.now()

    booking = Booking(
        service_type=service_type,
        name=name,
        phone=phone,
        email=email,
        service_date=dt,
        notes=notes,
        status="pending",
        total_amount=500.0 if service_type == "electrician" else 250.0
    )
    db.add(booking)
    db.commit()
    return RedirectResponse(f"/?msg={service_type.capitalize()} booking received successfully!", status_code=303)

@router.get("/about", response_class=HTMLResponse)
def about(request: Request, db: Session = Depends(get_db)):
    return render_template("home/about.html", {"request": request, "current_user": get_current_user(request, db)})

@router.get("/contact", response_class=HTMLResponse)
def contact(request: Request, db: Session = Depends(get_db)):
    return render_template("home/contact.html", {"request": request, "current_user": get_current_user(request, db)})

@router.post("/contact")
def send_contact(name: str = Form(...), email: str = Form(...), message: str = Form(...), db: Session = Depends(get_db)):
    msg = ContactMessage(name=name, email=email, message=message)
    db.add(msg)
    db.commit()
    return RedirectResponse("/?msg=Your message has been received! Our support team will contact you.", status_code=303)

@router.post("/newsletter")
def newsletter(email: str = Form(...), db: Session = Depends(get_db)):
    sub = db.query(NewsletterSubscription).filter(NewsletterSubscription.email == email).first()
    if not sub:
        db.add(NewsletterSubscription(email=email))
        db.commit()
    return RedirectResponse("/?msg=Thank you for subscribing to AnySolution updates!", status_code=303)

@router.get("/faqs", response_class=HTMLResponse)
def faqs(request: Request, db: Session = Depends(get_db)):
    return render_template("home/faqs.html", {"request": request, "current_user": get_current_user(request, db)})

@router.get("/how-it-works", response_class=HTMLResponse)
def how_it_works(request: Request, db: Session = Depends(get_db)):
    return render_template("home/how_it_works.html", {"request": request, "current_user": get_current_user(request, db)})

@router.get("/terms", response_class=HTMLResponse)
def terms(request: Request, db: Session = Depends(get_db)):
    return render_template("home/terms.html", {"request": request, "current_user": get_current_user(request, db)})

@router.get("/privacy", response_class=HTMLResponse)
def privacy(request: Request, db: Session = Depends(get_db)):
    return render_template("home/privacy.html", {"request": request, "current_user": get_current_user(request, db)})
