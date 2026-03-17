from __future__ import annotations

from app.keyboards import FIELD_LABELS, LIST_LABELS, PLATFORM_OPTIONS
from app.status import LIST_RULES, list_status, mark


QUESTION_LABELS = [
    ("1) Можете ли вы войти в свой аккаунт сейчас? ❗️*", "can_login_now"),
    ("2) Дата последнего использования", "last_used_at"),
    ("3) Регион(за 6 месяцев)", "main_region"),
    ("4) Устройство (за 6 месяцев)", "device_brand_model"),
    ("5) Какие соцплатформы привязаны к игровому аккаунту?", "linked_platforms"),
    ("6) Емейлы", "linked_email"),
    ("7) Телефоны", "linked_phone"),
    ("8) Ники", "old_nicknames"),
    ("9) В какой режим или карту вы чаще всего играли за последние 6 месяцев? ❗️*", "favorite_mode_map"),
    ("10) Наивысший ранг за последние 6 месяцев ❗️*", "highest_rank"),
    ("11) Друзья", "friends_block"),
    ("12) Ultimate Royale за последние 6 месяцев — регистрировались? Какой ранг?", "ultimate_royale"),
    ("13) ЧЕКИ", "purchase_history"),
    ("14) Когда вы зарегистрировали аккаунт? (месяц и год) ❗️*", "registered_at"),
    ("15) Устройство с которого создали аккаунт", "registration_device"),
    ("16) Метод регистрации аккаунта (один вариант) ❗️* ☐ Facebook ☐ Google ☐ Twitter/X ☐ VK ☐ Apple ID ☐ QQ ☐ WeChat ☐ Email/Phone Number ☐ Game Center ☐ Line ☐ Discord ☐ WhatsApp ☐ TikTok", "registration_method"),
    ("17) Первый Емейл", "first_linked_email"),
    ("18) Первый Номер", "first_linked_phone"),
]


MINIMUMS = {
    "emails": 2,
    "phones": 2,
    "nicknames": 3,
    "friends": 3,
    "devices": 1,
    "transactions": 3,
}


def build_entry_text(entry: dict) -> str:
    return (
        f"ID: {entry['id']}\n"
        f"Название: {entry.get('name', entry['id'])}\n\n"
        "Выберите плашку ниже."
    )


def render_question_value(entry: dict, field_key: str) -> str:
    questions = entry.get("questions", {})
    value = questions.get(field_key, "✅")
    if field_key == "linked_platforms":
        selected = value if isinstance(value, list) else []
        return "\n".join(f"{'☑' if option in selected else '☐'} {option}" for option in PLATFORM_OPTIONS)
    if field_key == "registration_method":
        selected = value if isinstance(value, str) else ""
        if not selected:
            return "❌ Не выбрано"
        return "\n".join(f"{'☑' if option == selected else '☐'} {option}" for option in PLATFORM_OPTIONS)
    return str(value)


def build_field_text(entry: dict, field_key: str) -> str:
    return (
        f"{FIELD_LABELS[field_key]}\n"
        f"ID: {entry['id']}\n\n"
        f"Сейчас:\n{render_question_value(entry, field_key)}"
    )


def build_list_text(entry: dict, list_key: str) -> str:
    items = entry.get("lists", {}).get(list_key, [])
    rules = LIST_RULES.get(list_key, {})
    minimum = rules.get("min", MINIMUMS.get(list_key, 0))
    maximum = rules.get("max")
    status = f"{mark(list_status(entry, list_key))} "
    if maximum is not None:
        status += f"{len(items)}/{maximum} (мин. {minimum})"
    else:
        status += f"{len(items)} шт."
    rendered_items: list[str] = []
    for index, item in enumerate(items):
        if isinstance(item, dict) and item.get("type") == "photo":
            caption = item.get("caption") or "без подписи"
            rendered_items.append(f"{index + 1}. [Фото] {caption}")
        elif isinstance(item, dict):
            rendered_items.append(f"{index + 1}. {item.get('value', '')}")
        else:
            rendered_items.append(f"{index + 1}. {item}")

    body = "\n".join(rendered_items) or "Список пуст."
    return (
        f"{LIST_LABELS[list_key]}\n"
        f"ID: {entry['id']}\n"
        f"Статус: {status}\n\n"
        f"{body}\n\n"
        "Нажмите (-) чтобы удалить строку, (+) чтобы добавить новую. Для фото чека нажмите на строку для предпросмотра."
    )


def build_photo_caption(entry: dict, index: int, caption: str) -> str:
    suffix = caption.strip() if caption else "Без подписи"
    return f"ID: {entry['id']}\nЧЕКИ\nЭлемент: {index + 1}\n{suffix}"
