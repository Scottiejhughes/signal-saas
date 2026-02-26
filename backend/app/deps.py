from fastapi import Header, HTTPException, Depends
from sqlalchemy.orm import Session
from .db import get_db
from .security import decode_token
from .models import User

def get_current_user(authorization: str = Header(None), db: Session = Depends(get_db)) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Missing bearer token")
    token = authorization.split(" ",1)[1].strip()
    try:
        sub = decode_token(token)
    except Exception:
        raise HTTPException(401, "Invalid token")
    user = db.query(User).filter(User.email == sub).first()
    if not user or not user.is_active:
        raise HTTPException(401, "User not found/inactive")
    return user
