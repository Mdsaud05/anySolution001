import sys
import uvicorn
from app.seeders.seed_database import seed
from app.database import SessionLocal

if __name__ == "__main__":
    # Ensure database is seeded
    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()

    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    print("\n=======================================================")
    print("[*] AnySolution FastAPI Web Application Starting...")
    print(">> Main Website:       http://127.0.0.1:8000")
    print(">> Swagger API Docs:   http://127.0.0.1:8000/docs")
    print(">> ReDoc API Docs:     http://127.0.0.1:8000/redoc")
    print(">> Admin Login:        admin@anysolution.com / admin123")
    print(">> Provider Login:     providerdemo@123gmail.com / password")
    print(">> Customer Login:     test@example.com / password")
    print("=======================================================\n")

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
