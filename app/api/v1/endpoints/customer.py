from fastapi import APIRouter, Depends, HTTPException
from app.db.session import get_db
from app.models.user import User
from sqlalchemy.orm import Session
from app.services.session_auth import SessionUser, create_session, get_current_session_user
from app.services.referral import generate_unique_code
from app.services.hubspot import HubSpotError, promote_customer_to_introducer, upsert_contact_for_role

router = APIRouter()


def _can_access_customer(user: User) -> bool:
    return user.role == "customer" or bool(user.is_customer)


def _can_access_introducer(user: User) -> bool:
    return user.role == "introducer" or bool(user.is_introducer)

@router.get("/dashboard/{uid}")
def get_customer_summary(
    uid: int,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    if current_user["user_id"] != uid:
        raise HTTPException(403, "Forbidden")

    u = db.query(User).filter(User.id == uid).first()
    if not u: raise HTTPException(404, "Customer not found")
    if not _can_access_customer(u):
        raise HTTPException(403, "Customer dashboard is available only for customer accounts")
    display_name = u.first_name or u.identifier
    
    return {
        "greeting": f"Welcome, {display_name}",
        "my_aum": u.aum,
        "market_update": {"nifty_50": "22,150.50", "status": "Bullish"},
        "can_become_introducer": True if not _can_access_introducer(u) else False,
        "can_become_customer": True if not _can_access_customer(u) else False,
        "can_access_customer": _can_access_customer(u),
        "can_access_introducer": _can_access_introducer(u),
        "default_dashboard": u.default_dashboard or "customer",
    }


@router.get("/dashboard/me")
def get_customer_summary_me(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return get_customer_summary(uid=current_user["user_id"], db=db, current_user=current_user)


@router.get("/me/dashboard")
def get_customer_summary_me_v2(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return get_customer_summary(uid=current_user["user_id"], db=db, current_user=current_user)


@router.post("/become-introducer/{uid}")
def become_introducer(
    uid: int,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    if current_user["user_id"] != uid:
        raise HTTPException(403, "Forbidden")

    u = db.query(User).filter(User.id == uid).first()
    if not u:
        raise HTTPException(404, "User not found")

    if _can_access_introducer(u):
        raise HTTPException(409, "Already an introducer")
    if not _can_access_customer(u):
        raise HTTPException(400, "Only customers can enable introducer capability")

    referral_code = u.referral_code or generate_unique_code(db, User)
    u.is_introducer = True
    u.referral_code = referral_code
    db.commit()
    db.refresh(u)

    try:
        promote_customer_to_introducer(u.identifier, referral_code)
    except HubSpotError as exc:
        # Keep local state consistent with intended business action, but surface sync issue.
        token = create_session(u.id, u.default_dashboard or "customer")
        return {
            "message": "Introducer capability enabled locally, but HubSpot sync failed",
            "role": u.role,
            "is_introducer": u.is_introducer,
            "default_dashboard": u.default_dashboard or "customer",
            "referral_code": u.referral_code,
            "token": token,
            "hubspot_sync": f"failed: {exc}",
        }

    token = create_session(u.id, u.default_dashboard or "customer")
    return {
        "message": "Introducer capability enabled. Customer role remains active.",
        "role": u.role,
        "is_introducer": u.is_introducer,
        "is_customer": u.is_customer,
        "default_dashboard": u.default_dashboard or "customer",
        "referral_code": u.referral_code,
        "token": token,
        "hubspot_sync": "updated",
    }


@router.post("/become-introducer/me")
def become_introducer_me(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return become_introducer(uid=current_user["user_id"], db=db, current_user=current_user)


@router.post("/me/become-introducer")
def become_introducer_me_v2(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return become_introducer(uid=current_user["user_id"], db=db, current_user=current_user)


@router.post("/become-customer/{uid}")
def become_customer(
    uid: int,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    if current_user["user_id"] != uid:
        raise HTTPException(403, "Forbidden")

    u = db.query(User).filter(User.id == uid).first()
    if not u:
        raise HTTPException(404, "User not found")

    if _can_access_customer(u):
        raise HTTPException(409, "Already has customer capability")

    u.is_customer = True
    if not u.default_dashboard:
        u.default_dashboard = "customer"
    db.commit()
    db.refresh(u)

    try:
        upsert_contact_for_role(
            email=u.identifier,
            firstname=u.first_name or "",
            lastname=u.last_name or "",
            mobile=u.phone_number or "",
            role="customer",
        )
    except HubSpotError as exc:
        token = create_session(u.id, u.default_dashboard or "customer")
        return {
            "message": "Customer capability enabled locally, but HubSpot sync failed",
            "is_customer": u.is_customer,
            "is_introducer": u.is_introducer,
            "default_dashboard": u.default_dashboard or "customer",
            "token": token,
            "hubspot_sync": f"failed: {exc}",
        }

    token = create_session(u.id, u.default_dashboard or "customer")
    return {
        "message": "Customer capability enabled",
        "is_customer": u.is_customer,
        "is_introducer": u.is_introducer,
        "default_dashboard": u.default_dashboard or "customer",
        "token": token,
        "hubspot_sync": "updated",
    }


@router.post("/become-customer/me")
def become_customer_me(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return become_customer(uid=current_user["user_id"], db=db, current_user=current_user)


@router.post("/me/become-customer")
def become_customer_me_v2(
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return become_customer(uid=current_user["user_id"], db=db, current_user=current_user)


@router.post("/profile/set-default-dashboard/{uid}")
def set_default_dashboard(
    uid: int,
    dashboard: str,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    if current_user["user_id"] != uid:
        raise HTTPException(403, "Forbidden")

    desired = (dashboard or "").strip().lower()
    if desired not in {"customer", "introducer"}:
        raise HTTPException(400, "Dashboard must be customer or introducer")

    u = db.query(User).filter(User.id == uid).first()
    if not u:
        raise HTTPException(404, "User not found")

    if desired == "introducer" and not _can_access_introducer(u):
        raise HTTPException(400, "Introducer dashboard is not enabled for this user")
    if desired == "customer" and not _can_access_customer(u):
        raise HTTPException(400, "Customer dashboard is not enabled for this user")

    u.default_dashboard = desired
    db.commit()
    db.refresh(u)

    token = create_session(u.id, desired)
    return {
        "message": f"Default dashboard set to {desired}",
        "default_dashboard": desired,
        "token": token,
    }


@router.post("/profile/set-default-dashboard/me")
def set_default_dashboard_me(
    dashboard: str,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return set_default_dashboard(
        uid=current_user["user_id"],
        dashboard=dashboard,
        db=db,
        current_user=current_user,
    )


@router.post("/me/profile/set-default-dashboard")
def set_default_dashboard_me_v2(
    dashboard: str,
    db: Session = Depends(get_db),
    current_user: SessionUser = Depends(get_current_session_user),
):
    return set_default_dashboard(
        uid=current_user["user_id"],
        dashboard=dashboard,
        db=db,
        current_user=current_user,
    )
