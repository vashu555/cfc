import requests

from app.core.config import settings


class HubSpotError(RuntimeError):
    pass


def _headers() -> dict:
    if not settings.HUBSPOT_ACCESS_TOKEN:
        raise HubSpotError("HUBSPOT_ACCESS_TOKEN is not configured.")
    return {
        "Authorization": f"Bearer {settings.HUBSPOT_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }


def _base_url() -> str:
    return settings.HUBSPOT_BASE_URL.rstrip("/")


def search_contact_by_email(email: str) -> dict | None:
    url = f"{_base_url()}/crm/v3/objects/contacts/search"
    payload = {
        "filterGroups": [
            {"filters": [{"propertyName": "email", "operator": "EQ", "value": email}]}
        ],
        "properties": ["email", "firstname", "lastname", "phone"],
        "limit": 1,
    }

    try:
        response = requests.post(url, headers=_headers(), json=payload, timeout=settings.HUBSPOT_TIMEOUT_SECONDS)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise HubSpotError(f"HubSpot search failed: {exc}")

    data = response.json()
    results = data.get("results", [])
    if not results:
        return None
    return results[0]


def create_contact(email: str, firstname: str, lastname: str, mobile: str) -> dict:
    url = f"{_base_url()}/crm/v3/objects/contacts"
    payload = {
        "properties": {
            "email": email,
            "firstname": firstname,
            "lastname": lastname,
            "phone": mobile,
        }
    }
    try:
        response = requests.post(url, headers=_headers(), json=payload, timeout=settings.HUBSPOT_TIMEOUT_SECONDS)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise HubSpotError(f"HubSpot create failed: {exc}")
    return response.json()


def update_contact(contact_id: str, firstname: str, lastname: str, mobile: str) -> dict:
    url = f"{_base_url()}/crm/v3/objects/contacts/{contact_id}"
    payload = {
        "properties": {
            "firstname": firstname,
            "lastname": lastname,
            "phone": mobile,
        }
    }
    try:
        response = requests.patch(url, headers=_headers(), json=payload, timeout=settings.HUBSPOT_TIMEOUT_SECONDS)
        response.raise_for_status()
    except requests.RequestException as exc:
        raise HubSpotError(f"HubSpot update failed: {exc}")
    return response.json()


def upsert_contact(email: str, firstname: str, lastname: str, mobile: str) -> dict:
    existing = search_contact_by_email(email)
    if not existing:
        created = create_contact(email, firstname, lastname, mobile)
        return {"status": "created", "contact": created}

    updated = update_contact(existing["id"], firstname, lastname, mobile)
    return {"status": "updated", "contact": updated}


def prefill_from_contact(contact: dict | None) -> dict:
    if not contact:
        return {"found": False}

    props = contact.get("properties", {})
    return {
        "found": True,
        "first_name": props.get("firstname") or "",
        "last_name": props.get("lastname") or "",
        "phone_number": props.get("phone") or "",
    }
