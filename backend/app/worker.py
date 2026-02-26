from celery import Celery
from celery.schedules import crontab
from sqlalchemy.orm import Session
from .config import CELERY_BROKER_URL, CELERY_RESULT_BACKEND
from .db import SessionLocal
from .models import User
import asyncio
from .engine import run_scan_for_user

celery_app = Celery("signal_saas", broker=CELERY_BROKER_URL, backend=CELERY_RESULT_BACKEND)

# Hourly at minute 5 (avoid the exact hour stamp for provider load)
celery_app.conf.beat_schedule = {
    "hourly-scan": {
        "task": "app.worker.scan_all_users",
        "schedule": crontab(minute=5),
    }
}
celery_app.conf.timezone = "UTC"

@celery_app.task(name="app.worker.scan_all_users")
def scan_all_users():
    db: Session = SessionLocal()
    try:
        users = db.query(User).filter(User.is_active == True).all()
        for u in users:
            # run async engine per user
            asyncio.run(run_scan_for_user(db, u))
    finally:
        db.close()

@celery_app.task(name="app.worker.scan_user_now")
def scan_user_now(user_id: int, watchlist_id: int | None = None):
    db: Session = SessionLocal()
    try:
        u = db.query(User).filter(User.id == user_id).first()
        if not u:
            return {"ok": False, "error": "user not found"}
        return asyncio.run(run_scan_for_user(db, u, watchlist_id=watchlist_id))
    finally:
        db.close()
