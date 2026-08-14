# AnySolution — Python & FastAPI On-Demand Home Services Platform

A high-performance, production-ready full-stack Python & FastAPI platform migrated from Laravel PHP with 100% feature parity, interactive Jinja2 UI with Tailwind CSS, SQLAlchemy 2.0 ORM, ReportLab PDF receipt generator, Indian Rupee (INR ₹) currency formatting, and OpenAPI/Swagger REST documentation.

---

## 🚀 Quick Start & Running the Project

### 1. Requirements
- Python 3.10+ (Recommended: Python 3.14)
- Dependencies installed via `pip install -r requirements.txt`

### 2. One-Click Launch
Start the web application and auto-initialize the database with seed data:
```bash
cd D:\anySolution001-fastapi
python run.py
```

Or run via Uvicorn:
```bash
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### 3. Access URLs
- **Main Website**: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- **Interactive Swagger API Docs**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc Technical Docs**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

## 👥 Default Pre-seeded Test Accounts

| Role | Email | Password | Access Area |
|---|---|---|---|
| **Super Admin** | `admin@anysolution.com` | `admin123` | `/admin/dashboard` |
| **Verified Provider** | `providerdemo@123gmail.com` | `password` | `/provider/dashboard` |
| **Customer** | `test@example.com` | `password` | `/customer/dashboard` |

*(Quick 1-click login buttons are also embedded directly on the `/login` page for fast testing).*

---

## 📁 Project Architecture & Directory Map

```
D:\anySolution001-fastapi\
├── app\
│   ├── config.py                 # Application settings, session secrets, paths
│   ├── database.py               # SQLAlchemy 2.0 engine, SessionLocal, get_db
│   ├── models\                   # Database ORM models
│   │   ├── user.py               # User, Address, Favorite, ProviderBankDetail, AvailabilitySchedule
│   │   ├── category.py           # ServiceCategory
│   │   ├── service_request.py    # ServiceRequest, Proposal
│   │   ├── booking.py            # Booking
│   │   ├── payment.py            # Payment, PayoutRequest
│   │   ├── review.py             # Review
│   │   ├── support.py            # SupportTicket
│   │   ├── notification.py       # Notification
│   │   ├── setting.py            # Setting
│   │   └── misc.py               # ContactMessage, NewsletterSubscription
│   ├── schemas\                  # Pydantic validation schemas
│   ├── helpers\
│   │   ├── auth.py               # Native bcrypt password hashing & session management
│   │   ├── currency.py           # Indian Rupee (INR ₹, Lakhs, Crores, K) formatting
│   │   ├── pdf.py                # ReportLab tax invoice and receipt generator
│   │   └── notifications.py      # In-app event notifications
│   ├── seeders\
│   │   └── seed_database.py      # Automated table seeding with verified demo data
│   ├── routes\                   # Route controllers
│   │   ├── web_home.py           # Public pages, search, categories, express bookings
│   │   ├── web_auth.py           # Login, registration, role switcher, logout
│   │   ├── web_customer.py       # Customer portal (requests, bids, bookings, receipts)
│   │   ├── web_provider.py       # Provider portal (dashboard, schedule, earnings, proposals)
│   │   ├── web_admin.py          # Admin suite (analytics, KYC approvals, payment refunds)
│   │   └── api_v1.py             # REST API v1 endpoints with OpenAPI specs
│   └── templates\                # Modern Jinja2 templates styled with Tailwind CSS
├── cli\
│   └── commands.py               # Console commands (e.g. `check-expiry` for expired requests)
├── tests\
│   └── test_endpoints.py         # Automated verification test suite
├── static\                       # CSS, JavaScript, and Image assets
├── main.py                       # FastAPI application entry point
├── run.py                        # Launch script
└── requirements.txt              # Dependencies
```

---

## 🛠️ CLI Utilities & Background Tasks

### Check & Expire Stale Requests
Equivalent to `php artisan requests:check-expiry`:
```bash
python -m cli.commands check-expiry
```

### Re-seed Database
```bash
python -m cli.commands seed
```

### Run Full Test Suite
```bash
python -m tests.test_endpoints
```
