from __future__ import annotations

from bot.keyboards import FIELD_LABELS, LIST_LABELS, PLATFORM_OPTIONS
from bot.status import LIST_RULES, list_status, mark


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
    minimum = rules.get("min", 0)
    maximum = rules.get("max")
    status = f"{mark(list_status(entry, list_key))} "
    status += f"{len(items)}/{maximum} (мин. {minimum})" if maximum is not None else f"{len(items)} шт."
    rendered = []
    for index, item in enumerate(items):
        if isinstance(item, dict) and item.get("type") == "photo":
            rendered.append(f"{index + 1}. [Фото] {item.get('caption') or 'без подписи'}")
        elif isinstance(item, dict):
            rendered.append(f"{index + 1}. {item.get('value', '')}")
        else:
            rendered.append(f"{index + 1}. {item}")
    body = "\n".join(rendered) or "Список пуст."
    return f"{LIST_LABELS[list_key]}\nID: {entry['id']}\nСтатус: {status}\n\n{body}\n\nНажмите (-) чтобы удалить строку, (+) чтобы добавить новую. Для фото чека нажмите на строку для предпросмотра."


def build_photo_caption(entry: dict, index: int, caption: str) -> str:
    suffix = caption.strip() if caption else "Без подписи"
    return f"ID: {entry['id']}\nЧЕКИ\nЭлемент: {index + 1}\n{suffix}"
