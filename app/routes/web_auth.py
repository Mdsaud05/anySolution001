from typing import Optional
from fastapi import APIRouter, Request, Depends, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session
from app.config import TEMPLATES_DIR
from app.database import get_db
from app.helpers.auth import (
    verify_password, get_password_hash, set_auth_cookie, clear_auth_cookie, get_current_user
)
from app.models import User, ServiceCategory
from jinja2 import Environment, FileSystemLoader

router = APIRouter()
templates_env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))

def render_template(template_name: str, context: dict) -> HTMLResponse:
    template = templates_env.get_template(template_name)
    content = template.render(**context)
    return HTMLResponse(content)

@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, next: Optional[str] = None, db: Session = Depends(get_db)):
    if get_current_user(request, db):
        return RedirectResponse("/customer/dashboard", status_code=303)
    return render_template("auth/login.html", {
        "request": request,
        "next_url": next,
        "flash_message": request.query_params.get("msg"),
        "flash_error": request.query_params.get("error")
    })

@router.post("/login")
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    next: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(User.email == email.strip()).first()
    if not user or not verify_password(password, user.password_hash):
        return RedirectResponse("/login?error=Invalid email or password credentials.", status_code=303)

    if user.is_blocked:
        return RedirectResponse("/login?error=Your account has been suspended by administration.", status_code=303)

    # Determine redirect destination based on role
    target_url = "/customer/dashboard"
    if user.role == "admin":
        target_url = "/admin/dashboard"
    elif user.role == "provider":
        target_url = "/provider/dashboard"

    if next and next.startswith("/"):
        target_url = next

    response = RedirectResponse(target_url, status_code=303)
    set_auth_cookie(response, user.id)
    return response

@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request, db: Session = Depends(get_db)):
    if get_current_user(request, db):
        return RedirectResponse("/customer/dashboard", status_code=303)
    categories = db.query(ServiceCategory).filter(ServiceCategory.is_active == True).all()
    return render_template("auth/register.html", {
        "request": request,
        "categories": categories,
        "flash_error": request.query_params.get("error")
    })

@router.post("/register")
def register_submit(
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    phone: Optional[str] = Form(None),
    role: str = Form("customer"),
    category_id: Optional[int] = Form(None),
    db: Session = Depends(get_db)
):
    existing = db.query(User).filter(User.email == email.strip()).first()
    if existing:
        return RedirectResponse("/register?error=Email address is already registered. Please sign in.", status_code=303)

    user = User(
        name=name.strip(),
        email=email.strip().lower(),
        password_hash=get_password_hash(password),
        phone=phone,
        role=role if role in ["customer", "provider"] else "customer",
        category_id=category_id if role == "provider" else None,
        is_verified=(role != "provider"),  # Providers must be approved by admin
        is_available=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    target_url = "/customer/dashboard" if user.role == "customer" else "/provider/dashboard"
    response = RedirectResponse(f"{target_url}?msg=Welcome to AnySolution!", status_code=303)
    set_auth_cookie(response, user.id)
    return response

@router.post("/logout")
def logout():
    response = RedirectResponse("/?msg=You have signed out successfully.", status_code=303)
    clear_auth_cookie(response)
    return response

@router.get("/forgot-password", response_class=HTMLResponse)
def forgot_password_page(request: Request):
    return render_template("auth/forgot_password.html", {"request": request})

@router.post("/forgot-password")
def forgot_password_submit(email: str = Form(...)):
    return RedirectResponse("/login?msg=If your email is registered, password reset instructions have been dispatched.", status_code=303)
