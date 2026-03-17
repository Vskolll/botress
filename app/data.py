from __future__ import annotations

import json
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
CATALOG_PATH = BASE_DIR / "data" / "catalog.json"


def load_catalog() -> dict[str, Any]:
    with CATALOG_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def save_catalog(payload: dict[str, Any]) -> None:
    with CATALOG_PATH.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)


def get_account(slug: str) -> dict[str, Any] | None:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        if account["slug"] == slug:
            return account
    return None


def get_entry(account_slug: str, entry_id: str) -> tuple[dict[str, Any], dict[str, Any]] | tuple[None, None]:
    account = get_account(account_slug)
    if not account:
        return None, None

    for entry in account.get("entries", []):
        if entry["id"] == entry_id:
            return account, entry

    return account, None


def find_entry_by_id(entry_id: str) -> tuple[dict[str, Any], dict[str, Any]] | tuple[None, None]:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        for entry in account.get("entries", []):
            if entry["id"] == entry_id:
                return account, entry
    return None, None


def find_entry_for_telegram_user(entry_id: str, telegram_user_id: int) -> tuple[dict[str, Any], dict[str, Any]] | tuple[None, None]:
    account, entry = find_entry_by_id(entry_id)
    if not account or not entry:
        return None, None
    if entry.get("telegram_user_id") == telegram_user_id:
        return account, entry
    return None, None


def add_list_item(account_slug: str, entry_id: str, list_key: str, value: str) -> bool:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        if account["slug"] != account_slug:
            continue
        for entry in account.get("entries", []):
            if entry["id"] != entry_id:
                continue
            entry.setdefault("lists", {}).setdefault(list_key, []).append(value)
            save_catalog(catalog)
            return True
    return False


def set_list_item(account_slug: str, entry_id: str, list_key: str, value: Any) -> bool:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        if account["slug"] != account_slug:
            continue
        for entry in account.get("entries", []):
            if entry["id"] != entry_id:
                continue
            entry.setdefault("lists", {}).setdefault(list_key, []).append(value)
            save_catalog(catalog)
            return True
    return False


def remove_list_item(account_slug: str, entry_id: str, list_key: str, index: int) -> bool:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        if account["slug"] != account_slug:
            continue
        for entry in account.get("entries", []):
            if entry["id"] != entry_id:
                continue
            items = entry.setdefault("lists", {}).setdefault(list_key, [])
            if 0 <= index < len(items):
                items.pop(index)
                save_catalog(catalog)
                return True
    return False


def build_default_entry(entry_id: str, telegram_user_id: int | None = None) -> dict[str, Any]:
    return {
        "id": entry_id,
        "name": f"Аккаунт {entry_id}",
        "telegram_user_id": telegram_user_id,
        "pending_transfer_username": None,
        "questions": {
            "can_login_now": "✅",
            "last_used_at": "✅",
            "main_region": "✅",
            "device_brand_model": "✅",
            "linked_platforms": [],
            "linked_email": "✅",
            "linked_phone": "✅",
            "old_nicknames": "✅",
            "favorite_mode_map": "✅",
            "highest_rank": "✅",
            "ultimate_royale": "✅",
            "purchase_history": "✅",
            "registered_at": "✅",
            "registration_device": "✅",
            "registration_method": "",
            "first_linked_email": "✅",
            "first_linked_phone": "✅",
        },
        "lists": {
            "emails": [],
            "phones": [],
            "nicknames": [],
            "friends": [],
            "devices": [],
            "transactions": [],
        },
    }


def add_entry(account_slug: str, entry_id: str, telegram_user_id: int | None = None) -> bool:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        if account["slug"] != account_slug:
            continue
        entries = account.setdefault("entries", [])
        if any(entry["id"] == entry_id for entry in entries):
            return False
        entries.append(build_default_entry(entry_id, telegram_user_id))
        save_catalog(catalog)
        return True
    return False


def remove_entry(account_slug: str, entry_id: str) -> bool:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        if account["slug"] != account_slug:
            continue
        entries = account.setdefault("entries", [])
        for index, entry in enumerate(entries):
            if entry["id"] == entry_id:
                entries.pop(index)
                save_catalog(catalog)
                return True
    return False


def update_question(account_slug: str, entry_id: str, question_key: str, value: str) -> bool:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        if account["slug"] != account_slug:
            continue
        for entry in account.get("entries", []):
            if entry["id"] != entry_id:
                continue
            entry.setdefault("questions", {})[question_key] = value
            save_catalog(catalog)
            return True
    return False


def toggle_platform(account_slug: str, entry_id: str, question_key: str, option: str) -> bool:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        if account["slug"] != account_slug:
            continue
        for entry in account.get("entries", []):
            if entry["id"] != entry_id:
                continue
            questions = entry.setdefault("questions", {})
            selected = questions.get(question_key, [])
            if not isinstance(selected, list):
                selected = []
            if option in selected:
                selected.remove(option)
            else:
                selected.append(option)
            questions[question_key] = selected
            save_catalog(catalog)
            return True
    return False


def update_list_item(account_slug: str, entry_id: str, list_key: str, index: int, value: Any) -> bool:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        if account["slug"] != account_slug:
            continue
        for entry in account.get("entries", []):
            if entry["id"] != entry_id:
                continue
            items = entry.setdefault("lists", {}).setdefault(list_key, [])
            if 0 <= index < len(items):
                items[index] = value
                save_catalog(catalog)
                return True
    return False


def bind_entry_to_telegram_user(entry_id: str, telegram_user_id: int) -> tuple[dict[str, Any], dict[str, Any]] | tuple[None, None]:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        for entry in account.get("entries", []):
            if entry["id"] != entry_id:
                continue
            entry["telegram_user_id"] = telegram_user_id
            entry["pending_transfer_username"] = None
            save_catalog(catalog)
            return account, entry
    return None, None


def set_pending_transfer(entry_id: str, owner_telegram_user_id: int, username: str) -> bool:
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        for entry in account.get("entries", []):
            if entry["id"] != entry_id:
                continue
            if entry.get("telegram_user_id") != owner_telegram_user_id:
                return False
            entry["pending_transfer_username"] = username.lower().lstrip("@")
            save_catalog(catalog)
            return True
    return False


def claim_pending_transfer(telegram_user_id: int, username: str | None) -> tuple[dict[str, Any], dict[str, Any]] | tuple[None, None]:
    if not username:
        return None, None

    wanted = username.lower().lstrip("@")
    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        for entry in account.get("entries", []):
            if entry.get("pending_transfer_username") != wanted:
                continue
            entry["telegram_user_id"] = telegram_user_id
            entry["pending_transfer_username"] = None
            save_catalog(catalog)
            return account, entry
    return None, None
