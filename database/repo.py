from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = Path(os.getenv("DATABASE_PATH", str(DATA_DIR / "bot.sqlite3")))
LEGACY_JSON_PATH = DATA_DIR / "catalog.json"


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with _connect() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                slug TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT ''
            );

            CREATE TABLE IF NOT EXISTS entries (
                id TEXT PRIMARY KEY,
                account_slug TEXT NOT NULL,
                name TEXT NOT NULL,
                telegram_user_id INTEGER,
                pending_transfer_username TEXT,
                questions_json TEXT NOT NULL,
                lists_json TEXT NOT NULL,
                FOREIGN KEY(account_slug) REFERENCES accounts(slug) ON DELETE CASCADE
            );
            """
        )


def bootstrap_database() -> None:
    init_db()
    with _connect() as connection:
        count = connection.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
    if count or not LEGACY_JSON_PATH.exists():
        return

    payload = json.loads(LEGACY_JSON_PATH.read_text(encoding="utf-8"))
    with _connect() as connection:
        for account in payload.get("accounts", []):
            connection.execute(
                "INSERT OR REPLACE INTO accounts (slug, title, description) VALUES (?, ?, ?)",
                (account["slug"], account["title"], account.get("description", "")),
            )
            for entry in account.get("entries", []):
                connection.execute(
                    """
                    INSERT OR REPLACE INTO entries
                    (id, account_slug, name, telegram_user_id, pending_transfer_username, questions_json, lists_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        entry["id"],
                        account["slug"],
                        entry.get("name", f"Аккаунт {entry['id']}"),
                        entry.get("telegram_user_id"),
                        entry.get("pending_transfer_username"),
                        json.dumps(entry.get("questions", {}), ensure_ascii=False),
                        json.dumps(entry.get("lists", {}), ensure_ascii=False),
                    ),
                )


def _row_to_entry(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "name": row["name"],
        "telegram_user_id": row["telegram_user_id"],
        "pending_transfer_username": row["pending_transfer_username"],
        "questions": json.loads(row["questions_json"]),
        "lists": json.loads(row["lists_json"]),
    }


def _entry_row_by_id(connection: sqlite3.Connection, entry_id: str) -> sqlite3.Row | None:
    return connection.execute("SELECT * FROM entries WHERE id = ?", (entry_id,)).fetchone()


def _default_entry(entry_id: str, telegram_user_id: int | None = None) -> dict[str, Any]:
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


def get_accounts() -> list[dict[str, Any]]:
    with _connect() as connection:
        accounts = connection.execute("SELECT slug, title, description FROM accounts ORDER BY rowid").fetchall()
        result = []
        for account in accounts:
            entry_rows = connection.execute(
                "SELECT * FROM entries WHERE account_slug = ? ORDER BY rowid",
                (account["slug"],),
            ).fetchall()
            result.append(
                {
                    "slug": account["slug"],
                    "title": account["title"],
                    "description": account["description"],
                    "entries": [_row_to_entry(row) for row in entry_rows],
                }
            )
        return result


def get_account(slug: str) -> dict[str, Any] | None:
    for account in get_accounts():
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
    with _connect() as connection:
        row = _entry_row_by_id(connection, entry_id)
        if not row:
            return None, None
        account = connection.execute(
            "SELECT slug, title, description FROM accounts WHERE slug = ?",
            (row["account_slug"],),
        ).fetchone()
        if not account:
            return None, None
        return {
            "slug": account["slug"],
            "title": account["title"],
            "description": account["description"],
        }, _row_to_entry(row)


def find_entry_for_telegram_user(entry_id: str, telegram_user_id: int) -> tuple[dict[str, Any], dict[str, Any]] | tuple[None, None]:
    account, entry = find_entry_by_id(entry_id)
    if not account or not entry or entry.get("telegram_user_id") != telegram_user_id:
        return None, None
    return account, entry


def add_entry(account_slug: str, entry_id: str, telegram_user_id: int | None = None) -> bool:
    entry = _default_entry(entry_id, telegram_user_id)
    with _connect() as connection:
        exists = _entry_row_by_id(connection, entry_id)
        if exists:
            return False
        connection.execute(
            """
            INSERT INTO entries
            (id, account_slug, name, telegram_user_id, pending_transfer_username, questions_json, lists_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry_id,
                account_slug,
                entry["name"],
                telegram_user_id,
                None,
                json.dumps(entry["questions"], ensure_ascii=False),
                json.dumps(entry["lists"], ensure_ascii=False),
            ),
        )
        return True


def remove_entry(account_slug: str, entry_id: str) -> bool:
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM entries WHERE account_slug = ? AND id = ?",
            (account_slug, entry_id),
        )
        return cursor.rowcount > 0


def _update_entry_payload(entry_id: str, *, questions: dict[str, Any] | None = None, lists: dict[str, Any] | None = None, telegram_user_id: int | None | object = ..., pending_transfer_username: str | None | object = ...) -> bool:
    with _connect() as connection:
        row = _entry_row_by_id(connection, entry_id)
        if not row:
            return False
        current_questions = questions if questions is not None else json.loads(row["questions_json"])
        current_lists = lists if lists is not None else json.loads(row["lists_json"])
        current_telegram_user_id = row["telegram_user_id"] if telegram_user_id is ... else telegram_user_id
        current_pending_username = row["pending_transfer_username"] if pending_transfer_username is ... else pending_transfer_username
        connection.execute(
            """
            UPDATE entries
            SET questions_json = ?, lists_json = ?, telegram_user_id = ?, pending_transfer_username = ?
            WHERE id = ?
            """,
            (
                json.dumps(current_questions, ensure_ascii=False),
                json.dumps(current_lists, ensure_ascii=False),
                current_telegram_user_id,
                current_pending_username,
                entry_id,
            ),
        )
        return True


def update_question(account_slug: str, entry_id: str, question_key: str, value: str | list[str]) -> bool:
    _, entry = get_entry(account_slug, entry_id)
    if not entry:
        return False
    questions = entry["questions"]
    questions[question_key] = value
    return _update_entry_payload(entry_id, questions=questions)


def toggle_platform(account_slug: str, entry_id: str, question_key: str, option: str) -> bool:
    _, entry = get_entry(account_slug, entry_id)
    if not entry:
        return False
    selected = entry["questions"].get(question_key, [])
    if not isinstance(selected, list):
        selected = []
    if option in selected:
        selected.remove(option)
    else:
        selected.append(option)
    entry["questions"][question_key] = selected
    return _update_entry_payload(entry_id, questions=entry["questions"])


def set_list_item(account_slug: str, entry_id: str, list_key: str, value: Any) -> bool:
    _, entry = get_entry(account_slug, entry_id)
    if not entry:
        return False
    lists = entry["lists"]
    lists.setdefault(list_key, []).append(value)
    return _update_entry_payload(entry_id, lists=lists)


def remove_list_item(account_slug: str, entry_id: str, list_key: str, index: int) -> bool:
    _, entry = get_entry(account_slug, entry_id)
    if not entry:
        return False
    items = entry["lists"].setdefault(list_key, [])
    if not (0 <= index < len(items)):
        return False
    items.pop(index)
    return _update_entry_payload(entry_id, lists=entry["lists"])


def update_list_item(account_slug: str, entry_id: str, list_key: str, index: int, value: Any) -> bool:
    _, entry = get_entry(account_slug, entry_id)
    if not entry:
        return False
    items = entry["lists"].setdefault(list_key, [])
    if not (0 <= index < len(items)):
        return False
    items[index] = value
    return _update_entry_payload(entry_id, lists=entry["lists"])


def bind_entry_to_telegram_user(entry_id: str, telegram_user_id: int) -> tuple[dict[str, Any], dict[str, Any]] | tuple[None, None]:
    account, entry = find_entry_by_id(entry_id)
    if not account or not entry:
        return None, None
    _update_entry_payload(entry_id, telegram_user_id=telegram_user_id, pending_transfer_username=None)
    return find_entry_by_id(entry_id)


def set_pending_transfer(entry_id: str, owner_telegram_user_id: int, username: str) -> bool:
    account, entry = find_entry_by_id(entry_id)
    if not account or not entry or entry.get("telegram_user_id") != owner_telegram_user_id:
        return False
    return _update_entry_payload(entry_id, pending_transfer_username=username.lower().lstrip("@"))


def claim_pending_transfer(telegram_user_id: int, username: str | None) -> tuple[dict[str, Any], dict[str, Any]] | tuple[None, None]:
    if not username:
        return None, None
    wanted = username.lower().lstrip("@")
    with _connect() as connection:
        row = connection.execute(
            "SELECT id FROM entries WHERE pending_transfer_username = ? LIMIT 1",
            (wanted,),
        ).fetchone()
    if not row:
        return None, None
    _update_entry_payload(row["id"], telegram_user_id=telegram_user_id, pending_transfer_username=None)
    return find_entry_by_id(row["id"])
