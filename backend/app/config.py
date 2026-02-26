import os
from dotenv import load_dotenv

load_dotenv()

def env(name: str, default: str | None = None) -> str:
    v = os.getenv(name, default)
    if v is None:
        raise RuntimeError(f"Missing env var: {name}")
    return v

ENV = os.getenv("ENV", "dev")
APP_NAME = os.getenv("APP_NAME", "SignalSaaS")

JWT_SECRET = env("JWT_SECRET", "CHANGE_ME")
JWT_ALG = os.getenv("JWT_ALG", "HS256")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))

FERNET_KEY = env("FERNET_KEY", "")

DATABASE_URL = env("DATABASE_URL", "postgresql+psycopg2://signal:signal@localhost:5432/signal")
REDIS_URL = env("REDIS_URL", "redis://localhost:6379/0")

CELERY_BROKER_URL = env("CELERY_BROKER_URL", REDIS_URL)
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")

ALPHAVANTAGE_KEY = os.getenv("ALPHAVANTAGE_KEY", "")

SMTP_HOST = os.getenv("SMTP_HOST","")
SMTP_PORT = int(os.getenv("SMTP_PORT","587"))
SMTP_USER = os.getenv("SMTP_USER","")
SMTP_PASS = os.getenv("SMTP_PASS","")
SMTP_FROM = os.getenv("SMTP_FROM","")
