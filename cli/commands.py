import sys
from datetime import datetime, timezone
from app.database import SessionLocal
from app.models import ServiceRequest
from app.helpers.notifications import send_notification
from app.seeders.seed_database import seed

def check_expired_requests():
    """Port of HandleExpiredRequests console command in Laravel."""
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        expired = db.query(ServiceRequest).filter(
            ServiceRequest.status == "open",
            ServiceRequest.expires_at < now
        ).all()

        print(f"[CLI] Checking expired requests... found {len(expired)}")
        for req in expired:
            req.status = "cancelled"
            send_notification(
                db,
                user_id=req.customer_id,
                title="Service Request Expired",
                message=f"Your request '{req.title}' has expired without being assigned."
            )
            print(f"[CLI] Cancelled expired request #{req.id} and notified customer #{req.customer_id}")
        db.commit()
    finally:
        db.close()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check-expiry":
        check_expired_requests()
    elif len(sys.argv) > 1 and sys.argv[1] == "seed":
        db = SessionLocal()
        seed(db)
        db.close()
    else:
        print("Usage: python -m cli.commands [check-expiry|seed]")
