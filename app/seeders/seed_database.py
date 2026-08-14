import random
from datetime import datetime, date, timedelta, timezone
from sqlalchemy.orm import Session
from app.database import engine, Base, SessionLocal
from app.models import (
    User, ServiceCategory, ServiceRequest, Booking, Payment, Setting,
    AvailabilitySchedule, ProviderBankDetail, SupportTicket, Review
)
from app.helpers.auth import get_password_hash

def seed(db: Session):
    print("[SEED] Creating database tables...")
    Base.metadata.create_all(bind=engine)

    print("[SEED] Seeding system settings...")
    settings = [
        {"key": "site_name", "value": "AnySolution", "group": "general"},
        {"key": "site_email", "value": "contact@anysolution.com", "group": "general"},
        {"key": "commission_rate", "value": "10", "group": "operational"},
        {"key": "min_payout", "value": "500", "group": "operational"},
        {"key": "support_phone", "value": "+91 98765 43210", "group": "contact"},
    ]
    for s in settings:
        existing = db.query(Setting).filter(Setting.key == s["key"]).first()
        if not existing:
            db.add(Setting(**s))
    db.commit()

    print("[SEED] Seeding users (Admin, Customer)...")
    # Admin User
    admin = db.query(User).filter(User.email == "admin@anysolution.com").first()
    if not admin:
        admin = User(
            name="Admin User",
            email="admin@anysolution.com",
            password_hash=get_password_hash("admin123"),
            role="admin",
            phone="+91 98765 00000",
            address="Corporate Towers, BKC, Mumbai",
            is_verified=True,
            is_available=True,
        )
        db.add(admin)

    # Test Customer
    customer = db.query(User).filter(User.email == "test@example.com").first()
    if not customer:
        customer = User(
            name="Test User",
            email="test@example.com",
            password_hash=get_password_hash("password"),
            role="customer",
            phone="+91 98201 12345",
            address="Flat 402, Sunshine Heights, Andheri West, Mumbai",
            city="Mumbai",
            state="Maharashtra",
        )
        db.add(customer)
    db.commit()

    print("[SEED] Seeding service categories & providers...")
    categories_data = [
        {"name": "Home Cleaning", "slug": "home-cleaning", "description": "Professional deep cleaning services for your home or office.", "icon": "fas fa-broom", "is_active": True},
        {"name": "Plumbing", "slug": "plumbing", "description": "Fixing leaks, drain unclogging, pipes, and all plumbing issues.", "icon": "fas fa-faucet", "is_active": True},
        {"name": "Electrician", "slug": "electrician", "description": "Electrical repairs, wiring, installations, and appliance safety maintenance.", "icon": "fas fa-bolt", "is_active": True},
        {"name": "Painting", "slug": "painting", "description": "Professional interior and exterior wall painting and waterproofing.", "icon": "fas fa-paint-roller", "is_active": True},
        {"name": "Gardening", "slug": "gardening", "description": "Lawn care, pruning, landscaping, and garden terrace maintenance.", "icon": "fas fa-seedling", "is_active": True},
        {"name": "AC Repair", "slug": "ac-repair", "description": "Air conditioning gas charging, servicing, and repair services.", "icon": "fas fa-wind", "is_active": True},
        {"name": "Pest Control", "slug": "pest-control", "description": "Safe and effective solutions to keep your home pest-free.", "icon": "fas fa-bug", "is_active": True},
        {"name": "Carpentry", "slug": "carpentry", "description": "Custom woodwork, hinge fixes, and furniture repair services.", "icon": "fas fa-hammer", "is_active": True},
    ]

    cat_map = {}
    for cat in categories_data:
        existing_cat = db.query(ServiceCategory).filter(ServiceCategory.slug == cat["slug"]).first()
        if not existing_cat:
            existing_cat = ServiceCategory(**cat)
            db.add(existing_cat)
            db.commit()
            db.refresh(existing_cat)
        cat_map[cat["slug"]] = existing_cat

        # Seed 2 providers per category
        for i in (1, 2):
            p_name = f"{cat['name']} Pro {i}"
            p_email = f"{cat['name'].lower().replace(' ', '')}.pro{i}@anysolution.com"
            existing_p = db.query(User).filter(User.email == p_email).first()
            if not existing_p:
                p_user = User(
                    name=p_name,
                    email=p_email,
                    password_hash=get_password_hash("password"),
                    role="provider",
                    is_verified=True,
                    is_available=True,
                    category_id=existing_cat.id,
                    professional_title=f"Expert {cat['name']} Specialist",
                    company_name=f"{p_name} Services Ltd",
                    bio=f"With over 8 years of professional experience, I provide high-quality {cat['name'].lower()} services with a focus on punctuality and customer satisfaction.",
                    hourly_rate=float(random.randint(400, 900)),
                    rating=round(4.5 + (random.randint(0, 5) / 10), 1),
                    completed_jobs=random.randint(45, 180),
                    experience_years=random.randint(5, 15),
                    city="Mumbai",
                    state="Maharashtra",
                    phone=f"+91 98200 {random.randint(10000, 99999)}",
                    address=f"Shop #{i * 10}, Linking Road, Bandra, Mumbai",
                    service_areas='["Andheri", "Bandra", "Juhu", "Powai", "BKC"]',
                    certifications='["Govt Certified Technician", "ISO 9001 Safety Standard"]'
                )
                db.add(p_user)
    db.commit()

    # Demo Provider (providerdemo@123gmail.com)
    demo_provider = db.query(User).filter(User.email == "providerdemo@123gmail.com").first()
    if not demo_provider:
        cleaning_cat = cat_map.get("home-cleaning") or list(cat_map.values())[0]
        demo_provider = User(
            name="Demo Provider",
            email="providerdemo@123gmail.com",
            password_hash=get_password_hash("password"),
            role="provider",
            is_verified=True,
            is_available=True,
            category_id=cleaning_cat.id,
            company_name="Apex Elite Care Services",
            professional_title="Master Cleaning & Maintenance Expert",
            bio="Certified professional home technician providing top-rated repairs and deep sanitization across Mumbai.",
            hourly_rate=500.0,
            rating=4.9,
            completed_jobs=120,
            experience_years=10,
            city="Mumbai",
            state="Maharashtra",
            phone="+91 98200 88888",
            address="102, Crystal Plaza, Andheri West, Mumbai",
            service_areas='["Andheri", "Bandra", "Borivali", "Goregaon", "Santacruz"]',
            certifications='["Certified Sanitization Expert", "Advanced Electrical & Fixture Repair"]',
            working_hours_start="09:00",
            working_hours_end="19:00"
        )
        db.add(demo_provider)
        db.commit()
        db.refresh(demo_provider)

        # Bank detail for demo provider
        bank = ProviderBankDetail(
            user_id=demo_provider.id,
            account_holder_name="Demo Provider",
            account_number="98765432101234",
            ifsc_code="HDFC0001234",
            upi_id="providerdemo@hdfcbank",
            pan_number="ABCDE1234F"
        )
        db.add(bank)

        # Availability schedules (Monday to Sunday)
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        for day in days:
            db.add(AvailabilitySchedule(
                user_id=demo_provider.id,
                day_of_week=day,
                start_time="09:00",
                end_time="19:00",
                is_available=(day != 'Sunday')
            ))
        db.commit()

    print("[SEED] Seeding service requests, bookings, and payments...")
    customer = db.query(User).filter(User.email == "test@example.com").first()
    demo_provider = db.query(User).filter(User.email == "providerdemo@123gmail.com").first()

    if customer and demo_provider:
        # Request 1: Urgent AC Repair
        req1 = db.query(ServiceRequest).filter(ServiceRequest.title == "Urgent AC Repair").first()
        if not req1:
            req1 = ServiceRequest(
                customer_id=customer.id,
                category_id=demo_provider.category_id,
                title="Urgent AC Repair",
                description="My AC stopped working in the middle of the night. Need urgent inspection.",
                budget_min=500.0,
                budget_max=1500.0,
                location="Andheri West, Mumbai",
                status="assigned",
                assigned_provider_id=demo_provider.id,
                preferred_date=datetime.now(timezone.utc) + timedelta(hours=3),
                expires_at=datetime.now(timezone.utc) + timedelta(days=6)
            )
            db.add(req1)

        # Request 2: Kitchen Deep Cleaning
        req2 = db.query(ServiceRequest).filter(ServiceRequest.title == "Kitchen Deep Cleaning").first()
        if not req2:
            req2 = ServiceRequest(
                customer_id=customer.id,
                category_id=demo_provider.category_id,
                title="Kitchen Deep Cleaning",
                description="Need a thorough deep cleaning of kitchen cabinets, chimneys, and tiles.",
                budget_min=1000.0,
                budget_max=3000.0,
                location="Bandra West, Mumbai",
                status="assigned",
                assigned_provider_id=demo_provider.id,
                preferred_date=datetime.now(timezone.utc) + timedelta(days=1),
                expires_at=datetime.now(timezone.utc) + timedelta(days=5)
            )
            db.add(req2)
        db.commit()

        # Bookings
        b1 = db.query(Booking).filter(Booking.service_request_id == req1.id).first() if req1 else None
        if not b1 and req1:
            b1 = Booking(
                service_request_id=req1.id,
                customer_id=customer.id,
                provider_id=demo_provider.id,
                booking_date=date.today(),
                start_time="10:00:00",
                end_time="12:00:00",
                status="confirmed",
                total_amount=800.0,
                payment_status="paid",
                payment_method="upi",
                transaction_id="TXN" + datetime.now().strftime("%Y%m%d%H%M%S") + "01"
            )
            db.add(b1)

        b2 = db.query(Booking).filter(Booking.service_request_id == req2.id).first() if req2 else None
        if not b2 and req2:
            b2 = Booking(
                service_request_id=req2.id,
                customer_id=customer.id,
                provider_id=demo_provider.id,
                booking_date=date.today() + timedelta(days=1),
                start_time="14:00:00",
                end_time="17:00:00",
                status="confirmed",
                total_amount=1500.0,
                payment_status="paid",
                payment_method="card",
                transaction_id="TXN" + datetime.now().strftime("%Y%m%d%H%M%S") + "02"
            )
            db.add(b2)
        db.commit()

        # Historical completed bookings for monthly trends
        for idx in range(1, 6):
            hist_date = date.today() - timedelta(days=20 + idx * 5)
            hist_b = Booking(
                service_request_id=req1.id if req1 else None,
                customer_id=customer.id,
                provider_id=demo_provider.id,
                booking_date=hist_date,
                start_time="09:00:00",
                end_time="11:00:00",
                status="completed",
                total_amount=650.0 + (idx * 100),
                payment_status="paid",
                payment_method="upi",
                transaction_id=f"TXNHIST{idx:04d}",
                confirmed_at=datetime.now(timezone.utc) - timedelta(days=20 + idx * 5)
            )
            db.add(hist_b)
        db.commit()

        # Seed Payments (INR)
        if b1 and db.query(Payment).count() == 0:
            # Large Payment (to test Lakhs formatting: ₹1,25,000.50)
            p1 = Payment(
                booking_id=b1.id,
                customer_id=customer.id,
                provider_id=demo_provider.id,
                amount=125000.50,
                transaction_id="TXN" + datetime.now().strftime("%Y%m%d") + "LAKH01",
                payment_method="upi",
                status="completed",
                currency="INR",
                payment_date=datetime.now(timezone.utc)
            )
            db.add(p1)

            # Revenue payment
            p2 = Payment(
                booking_id=b1.id,
                customer_id=customer.id,
                provider_id=demo_provider.id,
                amount=5400.0,
                transaction_id="TXN" + datetime.now().strftime("%Y%m%d") + "REV02",
                payment_method="card",
                status="completed",
                currency="INR",
                payment_date=datetime.now(timezone.utc)
            )
            db.add(p2)

            # Pending payment
            p3 = Payment(
                booking_id=b1.id,
                customer_id=customer.id,
                provider_id=demo_provider.id,
                amount=3200.0,
                transaction_id="TXN" + datetime.now().strftime("%Y%m%d") + "PEND03",
                payment_method="netbanking",
                status="pending",
                currency="INR",
                payment_date=datetime.now(timezone.utc)
            )
            db.add(p3)

            # Partially refunded payment
            p4 = Payment(
                booking_id=b1.id,
                customer_id=customer.id,
                provider_id=demo_provider.id,
                amount=10000.0,
                transaction_id="TXN" + datetime.now().strftime("%Y%m%d") + "REF04",
                payment_method="wallet",
                status="completed",
                refund_status="completed",
                refund_amount=2500.0,
                refund_reason="Service partially completed to customer satisfaction",
                refunded_at=datetime.now(timezone.utc) - timedelta(hours=12),
                currency="INR",
                payment_date=datetime.now(timezone.utc) - timedelta(days=1)
            )
            db.add(p4)
            db.commit()

        # Seed reviews
        rev = db.query(Review).filter(Review.provider_id == demo_provider.id).first()
        if not rev and b1:
            db.add(Review(
                booking_id=b1.id,
                customer_id=customer.id,
                provider_id=demo_provider.id,
                rating=5,
                comment="Exceptional service! Arrived exactly on time and repaired everything smoothly. Highly recommended.",
                provider_response="Thank you so much! It was a pleasure assisting you.",
                responded_at=datetime.now(timezone.utc)
            ))
            db.commit()

        # Seed support ticket
        ticket = db.query(SupportTicket).filter(SupportTicket.user_id == customer.id).first()
        if not ticket:
            db.add(SupportTicket(
                user_id=customer.id,
                subject="Billing inquiry about recent booking",
                description="I would like an updated invoice with GST details for my office claim.",
                priority="medium",
                status="open"
            ))
            db.commit()

    print("[SUCCESS] Database successfully initialized and seeded with all test data!")

if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()
