from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User, Lead

router = APIRouter()

@router.get("/all-users")
def get_all(db: Session = Depends(get_db)):
    users = db.query(User).all()
    
    # Process Introducers
    introducers = []
    for u in users:
        if u.role == "introducer":
            introducers.append({
                "id": u.id,
                "identifier": u.identifier,
                "first_name": u.first_name,
                "last_name": u.last_name,
                "phone_number": u.phone_number,
                "code": u.referral_code,
                "rate": u.commission_rate
            })
            
    # Process Customers with their Conversion Status
    customers = []
    for u in users:
        if u.role == "customer":
            # Find the lead record for this customer to check status
            lead = db.query(Lead).filter(Lead.customer_id == u.id).first()
            status = lead.status if lead else "direct_signup" 
            
            customers.append({
                "id": u.id,
                "identifier": u.identifier,
                "first_name": u.first_name,
                "last_name": u.last_name,
                "phone_number": u.phone_number,
                "aum": u.aum,
                "status": status,
                "can_convert": True if status == "registered" else False
            })
            
    return {
        "introducers": introducers,
        "customers": customers
    }

@router.post("/set-user-commission/{uid}")
def set_commission(uid: int, rate: float, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == uid, User.role == "introducer").first()
    if not u: raise HTTPException(404, "Introducer not found")
    u.commission_rate = rate
    db.commit()
    return {"message": f"Commission rate for {u.identifier} set to {rate}%"}

@router.post("/update-customer-aum/{uid}")
def update_aum(uid: int, aum_value: float, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == uid, User.role == "customer").first()
    if not u: raise HTTPException(404, "Customer not found")
    u.aum = aum_value
    db.commit()
    return {"message": f"AUM updated for {u.identifier} to {aum_value}"}

@router.post("/convert-lead/{customer_id}")
def convert_lead(customer_id: int, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.customer_id == customer_id).first()
    if not lead: raise HTTPException(404, "Lead record not found")
    lead.status = "converted"
    db.commit()
    return {"message": f"User {customer_id} is now CONVERTED"}
