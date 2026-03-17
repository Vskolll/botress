from __future__ import annotations


SCALAR_FIELDS = [
    "last_used_at",
    "main_region",
    "device_brand_model",
    "linked_platforms",
    "registration_device",
    "registration_method",
    "first_linked_email",
    "first_linked_phone",
]

LIST_RULES = {
    "emails": {"min": 2, "max": 5},
    "phones": {"min": 2, "max": 5},
    "nicknames": {"min": 2, "max": 5},
    "friends": {"min": 2, "max": 5},
    "transactions": {"min": 2, "max": 10},
}


def is_filled(value: object) -> bool:
    if isinstance(value, list):
        return len(value) > 0
    if value is None:
        return False
    text = str(value).strip()
    return text not in {"", "✅", "❌"}


def scalar_status(entry: dict, field_key: str) -> bool:
    value = entry.get("questions", {}).get(field_key)
    if field_key == "linked_platforms":
        return isinstance(value, list) and len(value) > 0
    if field_key == "registration_method":
        return isinstance(value, str) and value.strip() not in {"", "✅", "❌"}
    return is_filled(value)


def list_status(entry: dict, list_key: str) -> bool:
    items = entry.get("lists", {}).get(list_key, [])
    rules = LIST_RULES.get(list_key)
    if not rules:
        return len(items) > 0
    return rules["min"] <= len(items) <= rules["max"]


def mark(ok: bool) -> str:
    return "✅" if ok else "❌"


def entry_is_complete(entry: dict) -> bool:
    scalar_ok = all(scalar_status(entry, field_key) for field_key in SCALAR_FIELDS)
    lists_ok = all(list_status(entry, list_key) for list_key in LIST_RULES)
    return scalar_ok and lists_ok
