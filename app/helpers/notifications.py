from sqlalchemy.orm import Session
from app.models.notification import Notification

def send_notification(db: Session, user_id: int, title: str, message: str, type_: str = "info", data: dict = None):
    """Create an in-app notification for a user."""
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        type=type_,
        data_json=data,
        is_read=False
    )
    db.add(notif)
    db.commit()
    db.refresh(notif)
    return notif
