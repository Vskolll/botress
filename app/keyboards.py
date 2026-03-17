from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.status import entry_is_complete, list_status, mark, scalar_status


PLATFORM_OPTIONS = [
    "Facebook",
    "Google",
    "Twitter/X",
    "VK",
    "Apple ID",
    "QQ",
    "WeChat",
    "Email/Phone Number",
    "Game Center",
    "Line",
    "Discord",
    "WhatsApp",
    "TikTok",
]

PLATFORM_CODES = {str(index): option for index, option in enumerate(PLATFORM_OPTIONS)}
PLATFORM_CODE_BY_OPTION = {option: code for code, option in PLATFORM_CODES.items()}


LIST_LABELS = {
    "emails": "Емейлы",
    "phones": "Телефоны",
    "nicknames": "Ники",
    "friends": "Друзья",
    "devices": "Девайсы",
    "transactions": "ЧЕКИ",
}

FIELD_LABELS = {
    "last_used_at": "Дата использования",
    "main_region": "Регион 6 мес.",
    "device_brand_model": "Устройство 6 мес.",
    "linked_platforms": "Соцплатформы",
    "linked_email": "Емейлы",
    "linked_phone": "Телефоны",
    "old_nicknames": "Ники",
    "friends_block": "Друзья",
    "purchase_history": "ЧЕКИ",
    "registration_device": "Устройство создания",
    "registration_method": "Метод регистрации",
    "first_linked_email": "Первый Емейл",
    "first_linked_phone": "Первый Номер",
}


def main_menu_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Доверка", callback_data="menu:trust")],
            [InlineKeyboardButton(text="Услуги", callback_data="menu:services")],
        ]
    )


def trust_accounts_keyboard(accounts: list[dict]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=account["title"], callback_data=f"trust_account:{account['slug']}")]
        for account in accounts
    ]
    rows.append([InlineKeyboardButton(text="Назад", callback_data="menu:root")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def trust_ids_keyboard(account_slug: str, entries: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for entry in entries:
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{mark(entry_is_complete(entry))} {entry['id']}",
                    callback_data=f"trust_entry:{account_slug}:{entry['id']}",
                ),
                InlineKeyboardButton(text="(-)", callback_data=f"delete_id:{account_slug}:{entry['id']}"),
            ]
        )
    rows.append([InlineKeyboardButton(text="(+ ID)", callback_data=f"add_id:{account_slug}")])
    rows.append([InlineKeyboardButton(text="Назад", callback_data="menu:trust")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def entry_keyboard(account_slug: str, entry_id: str) -> InlineKeyboardMarkup:
    from app.data import get_entry

    _, entry = get_entry(account_slug, entry_id)
    if not entry:
        return InlineKeyboardMarkup(inline_keyboard=[])

    rows = [
        [InlineKeyboardButton(text=f"{mark(scalar_status(entry, 'last_used_at'))} Дата использования", callback_data=f"field:{account_slug}:{entry_id}:last_used_at")],
        [InlineKeyboardButton(text=f"{mark(scalar_status(entry, 'main_region'))} Регион 6 мес.", callback_data=f"field:{account_slug}:{entry_id}:main_region")],
        [InlineKeyboardButton(text=f"{mark(scalar_status(entry, 'device_brand_model'))} Устройство 6 мес.", callback_data=f"field:{account_slug}:{entry_id}:device_brand_model")],
        [InlineKeyboardButton(text=f"{mark(scalar_status(entry, 'linked_platforms'))} Соцплатформы", callback_data=f"field:{account_slug}:{entry_id}:linked_platforms")],
        [InlineKeyboardButton(text=f"{mark(list_status(entry, 'emails'))} Емейлы", callback_data=f"list:{account_slug}:{entry_id}:emails")],
        [InlineKeyboardButton(text=f"{mark(list_status(entry, 'phones'))} Телефоны", callback_data=f"list:{account_slug}:{entry_id}:phones")],
        [InlineKeyboardButton(text=f"{mark(list_status(entry, 'nicknames'))} Ники", callback_data=f"list:{account_slug}:{entry_id}:nicknames")],
        [InlineKeyboardButton(text=f"{mark(list_status(entry, 'friends'))} Друзья", callback_data=f"list:{account_slug}:{entry_id}:friends")],
        [InlineKeyboardButton(text=f"{mark(list_status(entry, 'transactions'))} ЧЕКИ", callback_data=f"list:{account_slug}:{entry_id}:transactions")],
        [InlineKeyboardButton(text=f"{mark(scalar_status(entry, 'registration_device'))} Устройство создания", callback_data=f"field:{account_slug}:{entry_id}:registration_device")],
        [InlineKeyboardButton(text=f"{mark(scalar_status(entry, 'registration_method'))} Метод регистрации", callback_data=f"field:{account_slug}:{entry_id}:registration_method")],
        [InlineKeyboardButton(text=f"{mark(scalar_status(entry, 'first_linked_email'))} Первый Емейл", callback_data=f"field:{account_slug}:{entry_id}:first_linked_email")],
        [InlineKeyboardButton(text=f"{mark(scalar_status(entry, 'first_linked_phone'))} Первый Номер", callback_data=f"field:{account_slug}:{entry_id}:first_linked_phone")],
        [InlineKeyboardButton(text="Назад к ID", callback_data=f"trust_account:{account_slug}")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def list_keyboard(account_slug: str, entry_id: str, list_key: str, items: list[str]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for index, item in enumerate(items):
        if isinstance(item, dict) and item.get("type") == "photo":
            label = item.get("caption") or f"Фото {index + 1}"
            action = f"preview:{account_slug}:{entry_id}:{list_key}:{index}"
        elif isinstance(item, dict):
            label = str(item.get("value", ""))[:32]
            action = f"noop:{account_slug}:{entry_id}:{list_key}:{index}"
        else:
            label = str(item)[:32]
            action = f"noop:{account_slug}:{entry_id}:{list_key}:{index}"
        rows.append(
            [
                InlineKeyboardButton(
                    text=label,
                    callback_data=action,
                ),
                InlineKeyboardButton(
                    text="(-)",
                    callback_data=f"delete:{account_slug}:{entry_id}:{list_key}:{index}",
                ),
            ]
        )

    rows.append([InlineKeyboardButton(text="(+)", callback_data=f"add:{account_slug}:{entry_id}:{list_key}")])
    rows.append([InlineKeyboardButton(text="Назад к карточке", callback_data=f"trust_entry:{account_slug}:{entry_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def prompt_keyboard(callback_data: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Назад", callback_data=callback_data)]]
    )


def platform_keyboard(account_slug: str, entry_id: str, field_key: str, selected: list[str]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    current_row: list[InlineKeyboardButton] = []

    for option in PLATFORM_OPTIONS:
        marker = "☑" if option in selected else "☐"
        code = PLATFORM_CODE_BY_OPTION[option]
        current_row.append(
            InlineKeyboardButton(
                text=f"{marker} {option}",
                callback_data=f"toggle_platform:{account_slug}:{entry_id}:{field_key}:{code}",
            )
        )
        if len(current_row) == 2:
            rows.append(current_row)
            current_row = []

    if current_row:
        rows.append(current_row)

    rows.append([InlineKeyboardButton(text="Назад к карточке", callback_data=f"trust_entry:{account_slug}:{entry_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def method_keyboard(account_slug: str, entry_id: str, selected: str) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    current_row: list[InlineKeyboardButton] = []

    for option in PLATFORM_OPTIONS:
        marker = "☑" if option == selected else "☐"
        code = PLATFORM_CODE_BY_OPTION[option]
        current_row.append(
            InlineKeyboardButton(
                text=f"{marker} {option}",
                callback_data=f"set_method:{account_slug}:{entry_id}:{code}",
            )
        )
        if len(current_row) == 2:
            rows.append(current_row)
            current_row = []

    if current_row:
        rows.append(current_row)

    rows.append([InlineKeyboardButton(text="Сбросить", callback_data=f"clear_method:{account_slug}:{entry_id}")])
    rows.append([InlineKeyboardButton(text="Назад к карточке", callback_data=f"trust_entry:{account_slug}:{entry_id}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def photo_preview_keyboard(account_slug: str, entry_id: str, list_key: str, index: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Подписать", callback_data=f"caption:{account_slug}:{entry_id}:{list_key}:{index}")],
            [InlineKeyboardButton(text="Назад к списку", callback_data=f"list:{account_slug}:{entry_id}:{list_key}")],
            [InlineKeyboardButton(text="Назад к карточке", callback_data=f"trust_entry:{account_slug}:{entry_id}")],
        ]
    )
