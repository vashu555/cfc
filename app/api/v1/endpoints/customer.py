from fastapi import APIRouter, Depends, HTTPException
from app.db.session import get_db
from app.models.user import User
from sqlalchemy.orm import Session
from app.services.session_auth import SessionUser, get_current_session_user

router = APIRouter()

@router.get("/dashboard/{uid}")
def get_customer_summary(
    uid: int,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    if current_user["role"] != "customer" or current_user["user_id"] != uid:
        raise HTTPException(403, "Forbidden")

    u = db.query(User).filter(User.id == uid, User.role == "customer").first()
    if not u: raise HTTPException(404, "Customer not found")
    display_name = u.first_name or u.identifier
    
    return {
        "greeting": f"Welcome, {display_name}",
        "my_aum": u.aum,
        "market_update": {"nifty_50": "22,150.50", "status": "Bullish"}
    }
