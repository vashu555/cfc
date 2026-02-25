import requests

from app.core.config import settings


class HubSpotError(RuntimeError):
    pass


_cached_referrer_assoc_type_id: int | None = None


def _headers() -> dict:
    if not settings.HUBSPOT_ACCESS_TOKEN:
        raise HubSpotError("HUBSPOT_ACCESS_TOKEN is not configured.")
    return {
        "Authorization": f"Bearer {settings.HUBSPOT_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }


def _base_url() -> str:
    return settings.HUBSPOT_BASE_URL.rstrip("/")


def _request(method: str, path: str, json_payload: dict | list | None = None) -> dict:
    url = f"{_base_url()}{path}"
    try:
        response = requests.request(
            method=method,
            url=url,
            headers=_headers(),
            json=json_payload,
            timeout=settings.HUBSPOT_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise HubSpotError(f"HubSpot {method} {path} failed: {exc}")

    if not response.text:
        return {}
    return response.json()


def _parse_lifecycle(value: str | None) -> set[str]:
    if not value:
        return set()
    return {item.strip() for item in value.split(";") if item.strip()}


def _merge_lifecycle(existing: str | None, add_value: str) -> str:
    values = _parse_lifecycle(existing)
    values.add(add_value)
    return ";".join(sorted(values))


def search_contact_by_email(email: str) -> dict | None:
    payload = {
        "filterGroups": [
            {"filters": [{"propertyName": "email", "operator": "EQ", "value": email}]}
        ],
        "properties": [
            "email",
            "firstname",
            "lastname",
            "phone",
            settings.HUBSPOT_LIFECYCLE_PROPERTY,
            settings.HUBSPOT_REFERRAL_CODE_PROPERTY,
            settings.HUBSPOT_REFERRAL_CODE_USED_PROPERTY,
        ],
        "limit": 1,
    }
    data = _request("POST", "/crm/v3/objects/contacts/search", payload)
    results = data.get("results", [])
    return results[0] if results else None


def find_referrer_by_code(referral_code: str) -> dict | None:
    payload = {
        "filterGroups": [
            {
                "filters": [
                    {
                        "propertyName": settings.HUBSPOT_REFERRAL_CODE_PROPERTY,
                        "operator": "EQ",
                        "value": referral_code,
                    }
                ]
            }
        ],
        "properties": ["email", "firstname", "lastname", settings.HUBSPOT_REFERRAL_CODE_PROPERTY],
        "limit": 1,
    }
    data = _request("POST", "/crm/v3/objects/contacts/search", payload)
    results = data.get("results", [])
    return results[0] if results else None


def create_contact(
    *,
    email: str,
    firstname: str,
    lastname: str,
    mobile: str,
    lifecycle_stage: str,
    referral_code: str | None = None,
    referral_code_used: str | None = None,
) -> dict:
    properties = {
        "email": email,
        "firstname": firstname,
        "lastname": lastname,
        "phone": mobile,
        settings.HUBSPOT_LIFECYCLE_PROPERTY: lifecycle_stage,
    }
    if referral_code:
        properties[settings.HUBSPOT_REFERRAL_CODE_PROPERTY] = referral_code
    if referral_code_used:
        properties[settings.HUBSPOT_REFERRAL_CODE_USED_PROPERTY] = referral_code_used

    payload = {"properties": properties}
    return _request("POST", "/crm/v3/objects/contacts", payload)


def create_lead_contact(
    *,
    email: str,
    firstname: str,
    lastname: str,
    mobile: str,
    referral_code_used: str | None = None,
    remarks: str | None = None,
) -> dict:
    # Intentionally no lifecycle property set for non-converted lead contacts.
    properties = {
        "email": email,
        "firstname": firstname,
        "lastname": lastname,
        "phone": mobile,
    }
    if referral_code_used:
        properties[settings.HUBSPOT_REFERRAL_CODE_USED_PROPERTY] = referral_code_used
    if remarks is not None:
        properties[settings.HUBSPOT_LEAD_INFO_PROPERTY] = remarks
    return _request("POST", "/crm/v3/objects/contacts", {"properties": properties})


def update_contact_properties(contact_id: str, properties: dict) -> dict:
    return _request("PATCH", f"/crm/v3/objects/contacts/{contact_id}", {"properties": properties})


def update_contact_with_referral_code(contact_id: str, referral_code: str) -> dict:
    return update_contact_properties(contact_id, {settings.HUBSPOT_REFERRAL_CODE_PROPERTY: referral_code})


def _resolve_referrer_association_type_id() -> int:
    global _cached_referrer_assoc_type_id
    if _cached_referrer_assoc_type_id:
        return _cached_referrer_assoc_type_id

    if settings.HUBSPOT_REFERRER_ASSOCIATION_TYPE_ID:
        _cached_referrer_assoc_type_id = settings.HUBSPOT_REFERRER_ASSOCIATION_TYPE_ID
        return _cached_referrer_assoc_type_id

    data = _request("GET", "/crm/v4/associations/contacts/contacts/labels")
    for item in data.get("results", []):
        if (item.get("label") or "").strip().lower() == settings.HUBSPOT_REFERRER_LABEL.strip().lower():
            _cached_referrer_assoc_type_id = int(item["typeId"])
            return _cached_referrer_assoc_type_id

    raise HubSpotError(f"Could not find association label '{settings.HUBSPOT_REFERRER_LABEL}' in HubSpot.")


def link_contacts(customer_contact_id: str, referrer_contact_id: str, association_type_id: int | None = None) -> dict:
    assoc_type_id = association_type_id or _resolve_referrer_association_type_id()
    payload = [
        {
            "associationCategory": "USER_DEFINED",
            "associationTypeId": assoc_type_id,
        }
    ]
    return _request(
        "PUT",
        f"/crm/v4/objects/contacts/{customer_contact_id}/associations/contacts/{referrer_contact_id}",
        payload,
    )


def unlink_contacts_all(contact_id: str, related_contact_id: str) -> dict:
    return _request(
        "DELETE",
        f"/crm/v4/objects/contacts/{contact_id}/associations/contacts/{related_contact_id}",
    )


def backout_lead_referral(*, introducer_email: str, lead_email: str) -> dict:
    lead_contact = search_contact_by_email(lead_email)
    if not lead_contact:
        return {"status": "lead_not_found"}

    update_contact_properties(
        lead_contact["id"],
        {
            settings.HUBSPOT_REFERRAL_CODE_USED_PROPERTY: "BACKOUT",
        },
    )

    referrer = search_contact_by_email(introducer_email)
    if referrer:
        try:
            unlink_contacts_all(lead_contact["id"], referrer["id"])
            association = "removed"
        except HubSpotError:
            association = "remove_failed"
    else:
        association = "referrer_not_found"

    return {
        "status": "backout_marked",
        "association": association,
        "lead_contact_id": lead_contact["id"],
        "referrer_contact_id": referrer["id"] if referrer else None,
    }


def upsert_contact_for_role(
    *,
    email: str,
    firstname: str,
    lastname: str,
    mobile: str,
    role: str,
    referral_code: str | None = None,
    referral_code_used: str | None = None,
) -> dict:
    desired_stage = "introducer" if role == "introducer" else "customer"
    existing = search_contact_by_email(email)

    if not existing:
        created = create_contact(
            email=email,
            firstname=firstname,
            lastname=lastname,
            mobile=mobile,
            lifecycle_stage=desired_stage,
            referral_code=referral_code if role == "introducer" else None,
            referral_code_used=referral_code_used if role == "customer" else None,
        )
        return {"status": "created", "contact": created}

    props = existing.get("properties", {})
    lifecycle_value = _merge_lifecycle(props.get(settings.HUBSPOT_LIFECYCLE_PROPERTY), desired_stage)

    update_payload = {
        "firstname": firstname,
        "lastname": lastname,
        "phone": mobile,
        settings.HUBSPOT_LIFECYCLE_PROPERTY: lifecycle_value,
    }
    if role == "introducer" and referral_code:
        update_payload[settings.HUBSPOT_REFERRAL_CODE_PROPERTY] = referral_code
    if role == "customer" and referral_code_used:
        update_payload[settings.HUBSPOT_REFERRAL_CODE_USED_PROPERTY] = referral_code_used

    updated = update_contact_properties(existing["id"], update_payload)
    return {"status": "updated", "contact": updated}


def create_customer_with_referrer_association(
    *,
    customer_email: str,
    firstname: str,
    lastname: str,
    mobile: str,
    referral_code_used: str,
) -> dict:
    referrer = find_referrer_by_code(referral_code_used)
    customer_result = upsert_contact_for_role(
        email=customer_email,
        firstname=firstname,
        lastname=lastname,
        mobile=mobile,
        role="customer",
        referral_code_used=referral_code_used,
    )

    if not referrer:
        return {"status": customer_result["status"], "contact": customer_result["contact"], "association": "referrer_not_found"}

    customer_contact_id = customer_result["contact"]["id"]
    referrer_contact_id = referrer["id"]
    link_contacts(customer_contact_id, referrer_contact_id)

    return {
        "status": customer_result["status"],
        "contact": customer_result["contact"],
        "association": "linked",
        "referrer_contact_id": referrer_contact_id,
    }


def create_or_update_lead_with_referrer_association(
    *,
    introducer_email: str,
    lead_email: str,
    firstname: str,
    lastname: str,
    mobile: str,
    referral_code_used: str | None = None,
    remarks: str | None = None,
) -> dict:
    referrer = search_contact_by_email(introducer_email)
    existing_lead = search_contact_by_email(lead_email)

    properties = {
        "firstname": firstname,
        "lastname": lastname,
        "phone": mobile,
    }
    if referral_code_used:
        properties[settings.HUBSPOT_REFERRAL_CODE_USED_PROPERTY] = referral_code_used
    if remarks is not None:
        properties[settings.HUBSPOT_LEAD_INFO_PROPERTY] = remarks

    if existing_lead:
        lead_contact = update_contact_properties(existing_lead["id"], properties)
        status = "updated"
    else:
        lead_contact = create_lead_contact(
            email=lead_email,
            firstname=firstname,
            lastname=lastname,
            mobile=mobile,
            referral_code_used=referral_code_used,
            remarks=remarks,
        )
        status = "created"

    if referrer:
        link_contacts(lead_contact["id"], referrer["id"])
        association = "linked"
    else:
        association = "referrer_not_found"

    return {
        "status": status,
        "contact": lead_contact,
        "association": association,
        "referrer_contact_id": referrer["id"] if referrer else None,
    }


def promote_customer_to_introducer(email: str, referral_code: str) -> dict:
    existing = search_contact_by_email(email)
    if not existing:
        raise HubSpotError("Contact not found in HubSpot for promotion.")

    props = existing.get("properties", {})
    lifecycle_value = _merge_lifecycle(props.get(settings.HUBSPOT_LIFECYCLE_PROPERTY), "introducer")
    payload = {
        settings.HUBSPOT_LIFECYCLE_PROPERTY: lifecycle_value,
        settings.HUBSPOT_REFERRAL_CODE_PROPERTY: referral_code,
    }
    updated = update_contact_properties(existing["id"], payload)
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
        "referral_code_used": props.get(settings.HUBSPOT_REFERRAL_CODE_USED_PROPERTY) or "",
    }
