from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User, Lead
from app.services.session_auth import SessionUser, get_current_session_user

router = APIRouter()

@router.get("/dashboard/{uid}")
def get_introducer_dashboard(
    uid: int,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    if current_user["role"] != "introducer" or current_user["user_id"] != uid:
        raise HTTPException(403, "Forbidden")

    u = db.query(User).filter(User.id == uid, User.role == "introducer").first()
    if not u:
        raise HTTPException(404, "Introducer dashboard not found")
    
    # Calculate stats from leads where this user is the introducer
    leads = db.query(Lead).filter(Lead.introducer_id == uid).all()
    converted = [l for l in leads if l.status == "converted"]
    
    total_earnings = 0.0
    for l in converted:
        cust = db.query(User).filter(User.id == l.customer_id).first()
        if cust:
            total_earnings += (cust.aum * (u.commission_rate / 100))
            
    return {
        "code": u.referral_code,
        "stats": {
            "total_referred": len(leads),
            "total_converted": len(converted),
            "earnings": round(total_earnings, 2),
            "rate": f"{u.commission_rate}%"
        }
    }

@router.get("/leads/{uid}")
def get_introducer_leads(
    uid: int,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    if current_user["role"] != "introducer" or current_user["user_id"] != uid:
        raise HTTPException(403, "Forbidden")

    """
    Returns the list of all users who signed up using this introducer's code.
    """
    leads = db.query(Lead).filter(Lead.introducer_id == uid).all()
    if not leads:
        return [] # Return empty list instead of 404 if no leads exist yet
        
    return [
        {
            "id": f"LID-{str(l.id).zfill(3)}",
            "status": l.status,
            "date": l.date.strftime("%Y-%m-%d")
        } for l in leads
    ]
