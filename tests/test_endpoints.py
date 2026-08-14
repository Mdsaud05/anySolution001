import sys
from fastapi.testclient import TestClient
from main import app
from app.helpers.auth import create_session_token
from app.config import SESSION_COOKIE_NAME
from app.database import SessionLocal
from app.models import User

client = TestClient(app)

def run_tests():
    print("\n=======================================================")
    print("[TEST] Running Comprehensive AnySolution Verification Tests")
    print("=======================================================\n")

    # 1. Test Public Endpoints
    print("1. Testing Public Endpoints...")
    res = client.get("/")
    assert res.status_code == 200, f"Failed on /: {res.status_code}"
    assert "AnySolution" in res.text
    print("  [OK] GET / (200 OK)")

    res = client.get("/about")
    assert res.status_code == 200
    print("  [OK] GET /about (200 OK)")

    res = client.get("/contact")
    assert res.status_code == 200
    print("  [OK] GET /contact (200 OK)")

    res = client.get("/faqs")
    assert res.status_code == 200
    print("  [OK] GET /faqs (200 OK)")

    res = client.get("/how-it-works")
    assert res.status_code == 200
    print("  [OK] GET /how-it-works (200 OK)")

    res = client.get("/search?query=cleaning&location=Mumbai")
    assert res.status_code == 200
    print("  [OK] GET /search (200 OK)")

    res = client.get("/category/home-cleaning")
    assert res.status_code == 200
    print("  [OK] GET /category/home-cleaning (200 OK)")

    res = client.get("/book/electrician")
    assert res.status_code == 200
    print("  [OK] GET /book/electrician (200 OK)")

    # 2. Test Swagger / REST API Endpoints
    print("\n2. Testing REST API & Swagger Docs...")
    res = client.get("/docs")
    assert res.status_code == 200
    print("  [OK] GET /docs (Swagger UI 200 OK)")

    res = client.get("/redoc")
    assert res.status_code == 200
    print("  [OK] GET /redoc (ReDoc UI 200 OK)")

    res = client.get("/api/v1/categories")
    assert res.status_code == 200
    cats = res.json()
    assert len(cats) >= 8
    print(f"  [OK] GET /api/v1/categories (Found {len(cats)} categories)")

    res = client.get("/api/v1/stats")
    assert res.status_code == 200
    stats = res.json()
    assert "total_users" in stats
    print(f"  [OK] GET /api/v1/stats ({stats})")

    # 3. Test Customer Portal Flow
    print("\n3. Testing Customer Portal Flow...")
    db = SessionLocal()
    customer = db.query(User).filter(User.email == "test@example.com").first()
    provider = db.query(User).filter(User.email == "providerdemo@123gmail.com").first()
    admin = db.query(User).filter(User.email == "admin@anysolution.com").first()
    db.close()

    assert customer is not None, "Customer user not found"
    assert provider is not None, "Provider user not found"
    assert admin is not None, "Admin user not found"

    cust_token = create_session_token(customer.id)
    client.cookies.set(SESSION_COOKIE_NAME, cust_token)

    res = client.get("/customer/dashboard")
    assert res.status_code == 200
    print("  [OK] GET /customer/dashboard (200 OK)")

    res = client.get("/customer/services")
    assert res.status_code == 200
    print("  [OK] GET /customer/services (200 OK)")

    res = client.get("/customer/bookings")
    assert res.status_code == 200
    print("  [OK] GET /customer/bookings (200 OK)")

    res = client.get("/customer/payments")
    assert res.status_code == 200
    print("  [OK] GET /customer/payments (200 OK)")

    # Test PDF Receipt Generation
    res = client.get("/customer/payments/1/download")
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert len(res.content) > 1000
    print(f"  [OK] GET /customer/payments/1/download (Valid PDF generated: {len(res.content)} bytes)")

    # 4. Test Provider Portal Flow
    print("\n4. Testing Provider Portal Flow...")
    prov_token = create_session_token(provider.id)
    client.cookies.set(SESSION_COOKIE_NAME, prov_token)

    res = client.get("/provider/dashboard")
    assert res.status_code == 200
    print("  [OK] GET /provider/dashboard (200 OK)")

    res = client.get("/provider/services")
    assert res.status_code == 200
    print("  [OK] GET /provider/services (200 OK)")

    res = client.get("/provider/earnings")
    assert res.status_code == 200
    print("  [OK] GET /provider/earnings (200 OK)")

    res = client.get("/provider/availability")
    assert res.status_code == 200
    print("  [OK] GET /provider/availability (200 OK)")

    # 5. Test Admin Portal Flow
    print("\n5. Testing Admin Portal Flow...")
    admin_token = create_session_token(admin.id)
    client.cookies.set(SESSION_COOKIE_NAME, admin_token)

    res = client.get("/admin/dashboard")
    assert res.status_code == 200
    print("  [OK] GET /admin/dashboard (200 OK)")

    res = client.get("/admin/users")
    assert res.status_code == 200
    print("  [OK] GET /admin/users (200 OK)")

    res = client.get("/admin/providers/pending")
    assert res.status_code == 200
    print("  [OK] GET /admin/providers/pending (200 OK)")

    res = client.get("/admin/payments")
    assert res.status_code == 200
    print("  [OK] GET /admin/payments (200 OK)")

    res = client.get("/admin/payments/export/csv")
    assert res.status_code == 200
    assert "ID,TransactionID" in res.text
    print("  [OK] GET /admin/payments/export/csv (CSV generated)")

    print("\n=======================================================")
    print("[SUCCESS] ALL 20+ ENDPOINTS & TESTS PASSED WITH 100% SUCCESS!")
    print("=======================================================\n")

if __name__ == "__main__":
    run_tests()
