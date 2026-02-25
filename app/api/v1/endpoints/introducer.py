from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.user import User, Lead
from app.services.session_auth import SessionUser, get_current_session_user
from app.services.hubspot import HubSpotError, backout_lead_referral, create_or_update_lead_with_referrer_association

router = APIRouter()


def _can_access_introducer(user: User) -> bool:
    return user.role == "introducer" or bool(user.is_introducer)


class LeadCreateReq(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone_number: str
    remarks: str | None = None


class LeadRemarksUpdateReq(BaseModel):
    remarks: str | None = None

@router.get("/dashboard/{uid}")
def get_introducer_dashboard(
    uid: int,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    if current_user["user_id"] != uid:
        raise HTTPException(403, "Forbidden")

    u = db.query(User).filter(User.id == uid).first()
    if not u or not _can_access_introducer(u):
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
        "default_dashboard": u.default_dashboard or "customer",
        "stats": {
            "total_referred": len(leads),
            "total_converted": len(converted),
            "earnings": round(total_earnings, 2),
            "rate": f"{u.commission_rate}%"
        }
    }


@router.get("/dashboard/me")
def get_introducer_dashboard_me(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return get_introducer_dashboard(uid=current_user["user_id"], db=db, current_user=current_user)


@router.get("/me/dashboard")
def get_introducer_dashboard_me_v2(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return get_introducer_dashboard(uid=current_user["user_id"], db=db, current_user=current_user)

@router.get("/leads/{uid}")
def get_introducer_leads(
    uid: int,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    if current_user["user_id"] != uid:
        raise HTTPException(403, "Forbidden")

    u = db.query(User).filter(User.id == uid).first()
    if not u or not _can_access_introducer(u):
        raise HTTPException(404, "Introducer dashboard not found")

    # Non-converted manual leads only.
    leads = db.query(Lead).filter(Lead.introducer_id == uid, Lead.customer_id == None).all()
    if not leads:
        return [] # Return empty list instead of 404 if no leads exist yet
        
    return [
        {
            "id": f"LID-{str(l.id).zfill(3)}",
            "first_name": l.first_name or "",
            "last_name": l.last_name or "",
            "email": l.email or "",
            "phone_number": l.phone_number or "",
            "remarks": l.remarks or "",
            "status": l.status,
            "date": l.date.strftime("%Y-%m-%d")
        } for l in leads
    ]


@router.get("/leads/me")
def get_introducer_leads_me(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return get_introducer_leads(uid=current_user["user_id"], db=db, current_user=current_user)


@router.get("/me/leads")
def get_introducer_leads_me_v2(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return get_introducer_leads(uid=current_user["user_id"], db=db, current_user=current_user)


@router.post("/leads/{uid}")
def add_lead(
    uid: int,
    req: LeadCreateReq,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    if current_user["user_id"] != uid:
        raise HTTPException(403, "Forbidden")

    u = db.query(User).filter(User.id == uid).first()
    if not u or not _can_access_introducer(u):
        raise HTTPException(404, "Introducer dashboard not found")

    existing_customer = db.query(User).filter(User.identifier == req.email.strip().lower()).first()
    if existing_customer:
        raise HTTPException(409, "This email is already a signed-up user. It belongs in customers.")

    lead = (
        db.query(Lead)
        .filter(Lead.introducer_id == uid, Lead.customer_id == None, Lead.email == req.email.strip().lower())
        .first()
    )
    if not lead:
        lead = Lead(
            introducer_id=uid,
            first_name=req.first_name.strip(),
            last_name=req.last_name.strip(),
            email=req.email.strip().lower(),
            phone_number=req.phone_number.strip(),
            remarks=(req.remarks or "").strip(),
            status="registered",
        )
        db.add(lead)
    else:
        lead.first_name = req.first_name.strip()
        lead.last_name = req.last_name.strip()
        lead.phone_number = req.phone_number.strip()
        lead.remarks = (req.remarks or "").strip()

    db.commit()
    db.refresh(lead)

    try:
        hubspot_sync = create_or_update_lead_with_referrer_association(
            introducer_email=u.identifier,
            lead_email=lead.email or "",
            firstname=lead.first_name or "",
            lastname=lead.last_name or "",
            mobile=lead.phone_number or "",
            referral_code_used=u.referral_code,
            remarks=lead.remarks or "",
        )
    except HubSpotError as exc:
        return {
            "message": "Lead saved locally, HubSpot sync failed",
            "lead_id": lead.id,
            "hubspot_sync": f"failed: {exc}",
        }

    return {
        "message": "Lead added successfully",
        "lead_id": lead.id,
        "remarks": lead.remarks or "",
        "hubspot_sync": hubspot_sync.get("status", "unknown"),
        "hubspot_association": hubspot_sync.get("association", "unknown"),
    }


@router.post("/leads/me")
def add_lead_me(
    req: LeadCreateReq,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return add_lead(uid=current_user["user_id"], req=req, db=db, current_user=current_user)


@router.post("/me/leads")
def add_lead_me_v2(
    req: LeadCreateReq,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return add_lead(uid=current_user["user_id"], req=req, db=db, current_user=current_user)


@router.delete("/me/leads/{lead_id}")
def delete_lead_me(
    lead_id: int,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    u = db.query(User).filter(User.id == current_user["user_id"]).first()
    if not u or not _can_access_introducer(u):
        raise HTTPException(404, "Introducer dashboard not found")

    lead = (
        db.query(Lead)
        .filter(Lead.id == lead_id, Lead.introducer_id == u.id)
        .first()
    )
    if not lead:
        raise HTTPException(404, "Lead not found")
    if lead.customer_id is not None or lead.status == "converted":
        raise HTTPException(400, "Only non-converted leads can be deleted")

    hubspot_result = {"status": "skipped"}
    if lead.email:
        try:
            hubspot_result = backout_lead_referral(
                introducer_email=u.identifier,
                lead_email=lead.email,
            )
        except HubSpotError as exc:
            hubspot_result = {"status": f"failed: {exc}"}

    db.delete(lead)
    db.commit()

    return {
        "message": "Lead removed from introducer dashboard and marked BACKOUT in HubSpot",
        "lead_id": lead_id,
        "hubspot": hubspot_result,
    }


@router.patch("/me/leads/{lead_id}/remarks")
def update_lead_remarks_me(
    lead_id: int,
    req: LeadRemarksUpdateReq,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    u = db.query(User).filter(User.id == current_user["user_id"]).first()
    if not u or not _can_access_introducer(u):
        raise HTTPException(404, "Introducer dashboard not found")

    lead = (
        db.query(Lead)
        .filter(Lead.id == lead_id, Lead.introducer_id == u.id)
        .first()
    )
    if not lead:
        raise HTTPException(404, "Lead not found")
    if lead.customer_id is not None or lead.status == "converted":
        raise HTTPException(400, "Remarks can be updated only for non-converted leads")

    lead.remarks = (req.remarks or "").strip()
    db.commit()
    db.refresh(lead)

    try:
        hubspot_sync = create_or_update_lead_with_referrer_association(
            introducer_email=u.identifier,
            lead_email=lead.email or "",
            firstname=lead.first_name or "",
            lastname=lead.last_name or "",
            mobile=lead.phone_number or "",
            referral_code_used=u.referral_code,
            remarks=lead.remarks or "",
        )
    except HubSpotError as exc:
        return {
            "message": "Remarks updated locally, HubSpot sync failed",
            "lead_id": lead.id,
            "remarks": lead.remarks or "",
            "hubspot_sync": f"failed: {exc}",
        }

    return {
        "message": "Lead remarks updated",
        "lead_id": lead.id,
        "remarks": lead.remarks or "",
        "hubspot_sync": hubspot_sync.get("status", "unknown"),
    }


@router.get("/contacts/{uid}")
def get_introducer_contacts(
    uid: int,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    if current_user["user_id"] != uid:
        raise HTTPException(403, "Forbidden")

    u = db.query(User).filter(User.id == uid).first()
    if not u or not _can_access_introducer(u):
        raise HTTPException(404, "Introducer dashboard not found")

    lead_rows = db.query(Lead).filter(Lead.introducer_id == uid).all()
    customers = []
    non_converted_leads = []

    for lead in lead_rows:
        if lead.customer_id:
            customer = db.query(User).filter(User.id == lead.customer_id).first()
            if customer:
                customers.append(
                    {
                        "id": customer.id,
                        "first_name": customer.first_name or "",
                        "last_name": customer.last_name or "",
                        "email": customer.identifier or "",
                        "phone_number": customer.phone_number or "",
                        "status": lead.status,
                        "date": lead.date.strftime("%Y-%m-%d"),
                    }
                )
        else:
            non_converted_leads.append(
                {
                    "id": lead.id,
                    "first_name": lead.first_name or "",
                    "last_name": lead.last_name or "",
                    "email": lead.email or "",
                    "phone_number": lead.phone_number or "",
                    "remarks": lead.remarks or "",
                    "status": lead.status,
                    "date": lead.date.strftime("%Y-%m-%d"),
                }
            )

    return {
        "customers": customers,
        "leads": non_converted_leads,
        "counts": {
            "customers": len(customers),
            "leads": len(non_converted_leads),
        },
    }


@router.get("/contacts/me")
def get_introducer_contacts_me(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return get_introducer_contacts(uid=current_user["user_id"], db=db, current_user=current_user)


@router.get("/me/contacts")
def get_introducer_contacts_me_v2(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return get_introducer_contacts(uid=current_user["user_id"], db=db, current_user=current_user)
