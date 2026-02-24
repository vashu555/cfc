from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import Lead, User
from app.services.otp import (
    consume_signup_email_verified,
    is_email_identifier,
    mark_signup_email_verified,
    normalize_identifier,
    send_otp as dispatch_otp,
    verify_otp,
)
from app.services.referral import generate_unique_code
from app.services.hubspot import HubSpotError, prefill_from_contact, search_contact_by_email, upsert_contact
from app.services.session_auth import create_session

router = APIRouter()


class AuthReq(BaseModel):
    idnt: str
    role: str
    action: str
    otp: str | None = None
    ref_code: str | None = None


class CompleteSignupReq(BaseModel):
    email: str
    role: str
    first_name: str
    last_name: str
    phone_number: str
    ref_code: str | None = None


def _get_user_by_login_identifier(db: Session, identifier: str) -> User | None:
    return db.query(User).filter(or_(User.identifier == identifier, User.phone_number == identifier)).first()


def _serialize_user(user: User, token: str | None = None) -> dict:
    data = {c.name: getattr(user, c.name) for c in user.__table__.columns}
    if token:
        data["token"] = token
    return data


@router.post("/send-otp")
def send_otp(req: AuthReq, db: Session = Depends(get_db)):
    identifier = normalize_identifier(req.idnt)

    if req.action == "signup":
        if not is_email_identifier(identifier):
            raise HTTPException(400, "Signup requires a valid email.")
        user = db.query(User).filter(User.identifier == identifier).first()
        if user:
            raise HTTPException(409, "User exists")
    elif req.action == "login":
        user = _get_user_by_login_identifier(db, identifier)
        if not user:
            raise HTTPException(404, "Not registered")
    else:
        raise HTTPException(400, "Invalid action")

    try:
        channel = dispatch_otp(identifier)
    except RuntimeError as exc:
        raise HTTPException(500, str(exc))

    if channel == "email":
        return {"message": "OTP sent to email using SMTP", "channel": "email", "provider": "smtp"}
    return {"message": "OTP generated for phone and printed in backend console", "channel": "phone", "provider": "console"}


@router.post("/verify")
def verify(req: AuthReq, db: Session = Depends(get_db)):
    identifier = normalize_identifier(req.idnt)

    try:
        otp_ok = verify_otp(identifier, req.otp or "")
    except RuntimeError as exc:
        raise HTTPException(500, str(exc))

    if not otp_ok:
        raise HTTPException(401, "Invalid OTP")

    if req.action == "signup":
        if not is_email_identifier(identifier):
            raise HTTPException(400, "Signup requires a valid email.")
        existing = db.query(User).filter(User.identifier == identifier).first()
        if existing:
            raise HTTPException(409, "User exists")
        mark_signup_email_verified(identifier)
        try:
            contact = search_contact_by_email(identifier)
        except HubSpotError as exc:
            raise HTTPException(502, str(exc))

        return {
            "message": "Email verified. Complete your profile to finish signup.",
            "requires_profile": True,
            "verified_email": identifier,
            "role": req.role,
            "hubspot_prefill": prefill_from_contact(contact),
        }

    if req.action != "login":
        raise HTTPException(400, "Invalid action")

    user = _get_user_by_login_identifier(db, identifier)
    if not user:
        raise HTTPException(404, "User not found after OTP verification")
    token = create_session(user.id, user.role)
    return _serialize_user(user, token)


@router.post("/complete-signup")
def complete_signup(req: CompleteSignupReq, db: Session = Depends(get_db)):
    email = normalize_identifier(req.email)
    phone = req.phone_number.strip()
    first_name = req.first_name.strip()
    last_name = req.last_name.strip()

    if not is_email_identifier(email):
        raise HTTPException(400, "A valid email is required.")

    if not consume_signup_email_verified(email):
        raise HTTPException(401, "Email not verified or verification expired. Please verify OTP again.")

    existing_email = db.query(User).filter(User.identifier == email).first()
    if existing_email:
        raise HTTPException(409, "User exists")

    existing_phone = db.query(User).filter(User.phone_number == phone).first()
    if existing_phone:
        raise HTTPException(409, "Phone number already in use")

    new_code = generate_unique_code(db, User) if req.role == "introducer" else None
    user = User(
        identifier=email,
        role=req.role,
        referral_code=new_code,
        first_name=first_name,
        last_name=last_name,
        phone_number=phone,
    )
    db.add(user)
    db.flush()

    if req.role == "customer" and req.ref_code:
        intro = db.query(User).filter(User.referral_code == req.ref_code).first()
        if intro:
            new_lead = Lead(introducer_id=intro.id, customer_id=user.id)
            db.add(new_lead)

    try:
        hubspot_sync = upsert_contact(email, first_name, last_name, phone)
    except HubSpotError as exc:
        db.rollback()
        raise HTTPException(502, str(exc))

    db.commit()
    db.refresh(user)

    token = create_session(user.id, user.role)
    user_data = _serialize_user(user, token)
    user_data["hubspot_sync"] = hubspot_sync["status"]

    return user_data
