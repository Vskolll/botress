from __future__ import annotations

import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.filters.state import StateFilter
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import CallbackQuery, InputMediaPhoto, Message
from dotenv import load_dotenv

from app.data import add_entry, bind_entry_to_telegram_user, claim_pending_transfer, find_entry_by_id, find_entry_for_telegram_user, get_account, get_entry, load_catalog, remove_entry, remove_list_item, set_list_item, set_pending_transfer, toggle_platform, update_list_item, update_question
from app.keyboards import FIELD_LABELS, LIST_LABELS, PLATFORM_CODES, entry_keyboard, list_keyboard, main_menu_keyboard, method_keyboard, photo_preview_keyboard, platform_keyboard, prompt_keyboard, trust_accounts_keyboard, trust_ids_keyboard
from app.text import build_entry_text, build_field_text, build_list_text, build_photo_caption


router = Router()


class AddItemState(StatesGroup):
    waiting_for_value = State()


class AddIdState(StatesGroup):
    waiting_for_id = State()


class EditFieldState(StatesGroup):
    waiting_for_value = State()


class EditCaptionState(StatesGroup):
    waiting_for_value = State()


async def safe_delete_user_message(message: Message) -> None:
    try:
        await message.delete()
    except Exception:
        pass


async def replace_with_text(target_message: Message, text: str, reply_markup=None) -> Message:
    try:
        await target_message.edit_text(text, reply_markup=reply_markup)
        return target_message
    except Exception:
        await safe_delete_user_message(target_message)
        return await target_message.answer(text, reply_markup=reply_markup)


async def replace_with_photo(target_message: Message, file_id: str, caption: str, reply_markup=None) -> Message:
    try:
        await target_message.edit_media(
            media=InputMediaPhoto(media=file_id, caption=caption),
            reply_markup=reply_markup,
        )
        return target_message
    except Exception:
        await safe_delete_user_message(target_message)
        return await target_message.answer_photo(file_id, caption=caption, reply_markup=reply_markup)


async def show_entry_screen(target_message: Message, account_slug: str, entry_id: str) -> None:
    _, entry = get_entry(account_slug, entry_id)
    if not entry:
        await replace_with_text(target_message, "ID не найден")
        return
    await replace_with_text(
        target_message,
        build_entry_text(entry),
        reply_markup=entry_keyboard(account_slug, entry_id),
    )


@router.message(CommandStart())
async def start_handler(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = message.from_user
    if user:
        account, entry = claim_pending_transfer(user.id, user.username)
        if account and entry:
            await message.answer(
                f"Аккаунт {entry['id']} передан вам.",
                reply_markup=entry_keyboard(account["slug"], entry["id"]),
            )
            return
    await message.answer("Меню", reply_markup=main_menu_keyboard())


@router.message(Command("id"))
async def open_id_handler(message: Message, command: CommandObject, state: FSMContext) -> None:
    await state.clear()
    entry_id = (command.args or "").strip()
    if not entry_id:
        await message.answer("Использование: /id 14141414")
        return

    catalog = load_catalog()
    for account in catalog.get("accounts", []):
        for entry in account.get("entries", []):
            if entry["id"] == entry_id:
                await message.answer(
                    build_entry_text(entry),
                    reply_markup=entry_keyboard(account["slug"], entry_id),
                )
                return
    await message.answer("ID не найден")


@router.message(Command("give"))
async def give_handler(message: Message, command: CommandObject) -> None:
    args = (command.args or "").split()
    if len(args) != 2:
        await message.answer("Использование: /give 3131313 @username")
        return

    entry_id, username = args
    if not entry_id.isdigit() or not username.startswith("@"):
        await message.answer("Использование: /give 3131313 @username")
        return

    if not message.from_user:
        return

    ok = set_pending_transfer(entry_id, message.from_user.id, username)
    if not ok:
        await message.answer("Не удалось передать аккаунт. Проверьте ID и право владения.")
        return

    await message.answer(
        f"Передача {entry_id} для {username} сохранена. Как только этот пользователь напишет боту, аккаунт привяжется к нему."
    )


@router.message(StateFilter(None), F.text.regexp(r"^\d+$"))
async def open_bound_entry_handler(message: Message, state: FSMContext) -> None:
    entry_id = (message.text or "").strip()
    user = message.from_user
    if not user:
        return

    claimed_account, claimed_entry = claim_pending_transfer(user.id, user.username)
    if claimed_account and claimed_entry and claimed_entry["id"] == entry_id:
        await message.answer(
            build_entry_text(claimed_entry),
            reply_markup=entry_keyboard(claimed_account["slug"], entry_id),
        )
        return

    account, entry = find_entry_for_telegram_user(entry_id, user.id)
    if not account or not entry:
        raw_account, raw_entry = find_entry_by_id(entry_id)
        if raw_account and raw_entry and raw_entry.get("telegram_user_id") is None:
            account, entry = bind_entry_to_telegram_user(entry_id, user.id)
    if not account or not entry:
        await message.answer("Этот ID не привязан к вашему Telegram.")
        return

    await message.answer(
        build_entry_text(entry),
        reply_markup=entry_keyboard(account["slug"], entry_id),
    )


@router.callback_query(F.data == "menu:root")
async def menu_root(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await replace_with_text(callback.message, "Меню", reply_markup=main_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data == "menu:trust")
async def trust_menu(callback: CallbackQuery) -> None:
    catalog = load_catalog()
    await replace_with_text(
        callback.message,
        "Доверка\nВыберите каталог:",
        reply_markup=trust_accounts_keyboard(catalog.get("accounts", [])),
    )
    await callback.answer()


@router.callback_query(F.data == "menu:services")
async def services_menu(callback: CallbackQuery) -> None:
    await callback.answer("Раздел услуг пока пустой", show_alert=True)


@router.callback_query(F.data.startswith("trust_account:"))
async def trust_account(callback: CallbackQuery) -> None:
    _, slug = callback.data.split(":")
    account = get_account(slug)
    if not account:
        await callback.answer("Каталог не найден", show_alert=True)
        return

    text = f"{account['title']}\n{account.get('description', '')}".strip()
    await replace_with_text(callback.message, text, reply_markup=trust_ids_keyboard(slug, account.get("entries", [])))
    await callback.answer()


@router.callback_query(F.data.startswith("add_id:"))
async def add_id_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    _, account_slug = callback.data.split(":")
    await state.set_state(AddIdState.waiting_for_id)
    await state.update_data(
        account_slug=account_slug,
        chat_id=callback.message.chat.id,
        message_id=callback.message.message_id,
    )
    await replace_with_text(
        callback.message,
        "Отправьте новый ID цифрами.",
        reply_markup=prompt_keyboard(f"trust_account:{account_slug}"),
    )
    await callback.answer()


@router.message(AddIdState.waiting_for_id)
async def add_id_value(message: Message, state: FSMContext) -> None:
    entry_id = (message.text or "").strip()
    data = await state.get_data()
    if not entry_id.isdigit():
        await safe_delete_user_message(message)
        await message.bot.edit_message_text(
            text="ID должен быть только из цифр.",
            chat_id=data["chat_id"],
            message_id=data["message_id"],
            reply_markup=prompt_keyboard(f"trust_account:{data['account_slug']}"),
        )
        return

    created = add_entry(
        data["account_slug"],
        entry_id,
        message.from_user.id if message.from_user else None,
    )
    if not created:
        await safe_delete_user_message(message)
        await message.bot.edit_message_text(
            text="Не удалось добавить ID. Возможно, он уже существует.",
            chat_id=data["chat_id"],
            message_id=data["message_id"],
            reply_markup=prompt_keyboard(f"trust_account:{data['account_slug']}"),
        )
        return

    account = get_account(data["account_slug"])
    await state.clear()
    await safe_delete_user_message(message)
    await message.bot.edit_message_text(
        text=f"ID {entry_id} добавлен.",
        chat_id=data["chat_id"],
        message_id=data["message_id"],
        reply_markup=trust_ids_keyboard(data["account_slug"], account.get("entries", [])),
    )


@router.callback_query(F.data.startswith("delete_id:"))
async def delete_id(callback: CallbackQuery) -> None:
    _, account_slug, entry_id = callback.data.split(":")
    deleted = remove_entry(account_slug, entry_id)
    account = get_account(account_slug)
    if not deleted or not account:
        await callback.answer("Не удалось удалить ID", show_alert=True)
        return

    await callback.message.edit_text(
        f"{account['title']}\n{account.get('description', '')}".strip(),
        reply_markup=trust_ids_keyboard(account_slug, account.get("entries", [])),
    )
    await callback.answer("ID удален")


@router.callback_query(F.data.startswith("trust_entry:"))
async def trust_entry(callback: CallbackQuery) -> None:
    _, account_slug, entry_id = callback.data.split(":")
    await show_entry_screen(callback.message, account_slug, entry_id)
    await callback.answer()


@router.callback_query(F.data.startswith("field:"))
async def field_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    _, account_slug, entry_id, field_key = callback.data.split(":")
    _, entry = get_entry(account_slug, entry_id)
    if not entry or field_key not in FIELD_LABELS:
        await callback.answer("Поле не найдено", show_alert=True)
        return

    if field_key == "linked_platforms":
        selected = entry.get("questions", {}).get(field_key, [])
        if not isinstance(selected, list):
            selected = []
        await replace_with_text(
            callback.message,
            build_field_text(entry, field_key),
            reply_markup=platform_keyboard(account_slug, entry_id, field_key, selected),
        )
        await callback.answer()
        return

    if field_key == "registration_method":
        selected = entry.get("questions", {}).get(field_key, "")
        if not isinstance(selected, str):
            selected = ""
        await replace_with_text(
            callback.message,
            build_field_text(entry, field_key),
            reply_markup=method_keyboard(account_slug, entry_id, selected),
        )
        await callback.answer()
        return

    await state.set_state(EditFieldState.waiting_for_value)
    await state.update_data(
        account_slug=account_slug,
        entry_id=entry_id,
        field_key=field_key,
        chat_id=callback.message.chat.id,
        message_id=callback.message.message_id,
    )
    await replace_with_text(
        callback.message,
        f"{build_field_text(entry, field_key)}\n\nОтправьте новое значение.",
        reply_markup=prompt_keyboard(f"trust_entry:{account_slug}:{entry_id}"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("toggle_platform:"))
async def toggle_platform_handler(callback: CallbackQuery) -> None:
    _, account_slug, entry_id, field_key, code = callback.data.split(":", 4)
    option = PLATFORM_CODES.get(code)
    if not option:
        await callback.answer("Платформа не найдена", show_alert=True)
        return
    toggle_platform(account_slug, entry_id, field_key, option)
    _, entry = get_entry(account_slug, entry_id)
    selected = entry.get("questions", {}).get(field_key, []) if entry else []
    await replace_with_text(
        callback.message,
        build_field_text(entry, field_key),
        reply_markup=platform_keyboard(account_slug, entry_id, field_key, selected),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("set_method:"))
async def set_method_handler(callback: CallbackQuery) -> None:
    _, account_slug, entry_id, code = callback.data.split(":", 3)
    option = PLATFORM_CODES.get(code)
    if not option:
        await callback.answer("Метод не найден", show_alert=True)
        return
    update_question(account_slug, entry_id, "registration_method", option)
    _, entry = get_entry(account_slug, entry_id)
    await replace_with_text(
        callback.message,
        build_field_text(entry, "registration_method"),
        reply_markup=method_keyboard(account_slug, entry_id, option),
    )
    await callback.answer("Сохранено")


@router.callback_query(F.data.startswith("clear_method:"))
async def clear_method_handler(callback: CallbackQuery) -> None:
    _, account_slug, entry_id = callback.data.split(":", 2)
    update_question(account_slug, entry_id, "registration_method", "")
    _, entry = get_entry(account_slug, entry_id)
    await replace_with_text(
        callback.message,
        build_field_text(entry, "registration_method"),
        reply_markup=method_keyboard(account_slug, entry_id, ""),
    )
    await callback.answer("Сброшено")


@router.callback_query(F.data.startswith("list:"))
async def list_view(callback: CallbackQuery) -> None:
    _, account_slug, entry_id, list_key = callback.data.split(":")
    _, entry = get_entry(account_slug, entry_id)
    if not entry or list_key not in LIST_LABELS:
        await callback.answer("Список не найден", show_alert=True)
        return

    items = entry.get("lists", {}).get(list_key, [])
    await replace_with_text(
        callback.message,
        build_list_text(entry, list_key),
        reply_markup=list_keyboard(account_slug, entry_id, list_key, items),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("delete:"))
async def delete_item(callback: CallbackQuery) -> None:
    _, account_slug, entry_id, list_key, index_text = callback.data.split(":")
    index = int(index_text)
    deleted = remove_list_item(account_slug, entry_id, list_key, index)
    _, entry = get_entry(account_slug, entry_id)
    if not deleted or not entry:
        await callback.answer("Не удалось удалить", show_alert=True)
        return

    items = entry.get("lists", {}).get(list_key, [])
    await replace_with_text(
        callback.message,
        build_list_text(entry, list_key),
        reply_markup=list_keyboard(account_slug, entry_id, list_key, items),
    )
    await callback.answer("Удалено")


@router.callback_query(F.data.startswith("add:"))
async def add_item_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    _, account_slug, entry_id, list_key = callback.data.split(":")
    if list_key not in LIST_LABELS:
        await callback.answer("Список не найден", show_alert=True)
        return

    await state.set_state(AddItemState.waiting_for_value)
    await state.update_data(
        account_slug=account_slug,
        entry_id=entry_id,
        list_key=list_key,
        chat_id=callback.message.chat.id,
        message_id=callback.message.message_id,
    )
    if list_key == "transactions":
        prompt = "Отправьте текст или фото чека. Для фото можно добавить подпись."
    else:
        prompt = f"Отправьте новое значение для списка: {LIST_LABELS[list_key]}"
    await replace_with_text(
        callback.message,
        prompt,
        reply_markup=prompt_keyboard(f"list:{account_slug}:{entry_id}:{list_key}"),
    )
    await callback.answer()


@router.message(AddItemState.waiting_for_value)
async def add_item_value(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    list_key = data["list_key"]
    payload = None

    if message.photo and list_key == "transactions":
        payload = {
            "type": "photo",
            "file_id": message.photo[-1].file_id,
            "caption": (message.caption or "").strip(),
        }
    else:
        value = (message.text or "").strip()
        if not value:
            if list_key == "transactions":
                await message.bot.edit_message_text(
                    text="Для чеков отправьте текст или фото.",
                    chat_id=data["chat_id"],
                    message_id=data["message_id"],
                    reply_markup=prompt_keyboard(f"list:{data['account_slug']}:{data['entry_id']}:{list_key}"),
                )
            else:
                await message.bot.edit_message_text(
                    text="Пустое значение не подходит. Отправьте текст.",
                    chat_id=data["chat_id"],
                    message_id=data["message_id"],
                    reply_markup=prompt_keyboard(f"list:{data['account_slug']}:{data['entry_id']}:{list_key}"),
                )
            return
        payload = value if list_key != "transactions" else {"type": "text", "value": value}

    saved = set_list_item(data["account_slug"], data["entry_id"], list_key, payload)
    if not saved:
        await message.bot.edit_message_text(
            text="Не удалось сохранить значение.",
            chat_id=data["chat_id"],
            message_id=data["message_id"],
            reply_markup=prompt_keyboard(f"list:{data['account_slug']}:{data['entry_id']}:{list_key}"),
        )
        return

    await state.clear()
    await safe_delete_user_message(message)
    _, entry = get_entry(data["account_slug"], data["entry_id"])
    items = entry.get("lists", {}).get(data["list_key"], []) if entry else []
    await message.bot.edit_message_text(
        text=build_list_text(entry, data["list_key"]),
        chat_id=data["chat_id"],
        message_id=data["message_id"],
        reply_markup=list_keyboard(data["account_slug"], data["entry_id"], data["list_key"], items),
    )


@router.message(EditFieldState.waiting_for_value)
async def edit_field_value(message: Message, state: FSMContext) -> None:
    value = (message.text or "").strip()
    if not value:
        data = await state.get_data()
        await message.bot.edit_message_text(
            text="Пустое значение не подходит. Отправьте текст.",
            chat_id=data["chat_id"],
            message_id=data["message_id"],
            reply_markup=prompt_keyboard(f"trust_entry:{data['account_slug']}:{data['entry_id']}"),
        )
        return

    data = await state.get_data()
    saved = update_question(data["account_slug"], data["entry_id"], data["field_key"], value)
    if not saved:
        await message.bot.edit_message_text(
            text="Не удалось сохранить поле.",
            chat_id=data["chat_id"],
            message_id=data["message_id"],
            reply_markup=prompt_keyboard(f"trust_entry:{data['account_slug']}:{data['entry_id']}"),
        )
        return

    await state.clear()
    await safe_delete_user_message(message)
    await message.bot.edit_message_text(
        text=build_entry_text(get_entry(data["account_slug"], data["entry_id"])[1]),
        chat_id=data["chat_id"],
        message_id=data["message_id"],
        reply_markup=entry_keyboard(data["account_slug"], data["entry_id"]),
    )


@router.callback_query(F.data.startswith("preview:"))
async def preview_item(callback: CallbackQuery) -> None:
    _, account_slug, entry_id, list_key, index_text = callback.data.split(":")
    _, entry = get_entry(account_slug, entry_id)
    if not entry:
        await callback.answer("ID не найден", show_alert=True)
        return

    items = entry.get("lists", {}).get(list_key, [])
    index = int(index_text)
    if not (0 <= index < len(items)):
        await callback.answer("Элемент не найден", show_alert=True)
        return

    item = items[index]
    if not isinstance(item, dict) or item.get("type") != "photo":
        await callback.answer("Предпросмотр доступен только для фото", show_alert=True)
        return

    await replace_with_photo(
        callback.message,
        item["file_id"],
        build_photo_caption(entry, index, item.get("caption", "")),
        reply_markup=photo_preview_keyboard(account_slug, entry_id, list_key, index),
    )
    await callback.answer("Открыл фото")


@router.callback_query(F.data.startswith("caption:"))
async def caption_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    _, account_slug, entry_id, list_key, index_text = callback.data.split(":")
    _, entry = get_entry(account_slug, entry_id)
    if not entry:
        await callback.answer("ID не найден", show_alert=True)
        return

    items = entry.get("lists", {}).get(list_key, [])
    photo_index = int(index_text)
    if not (0 <= photo_index < len(items)):
        await callback.answer("Фото не найдено", show_alert=True)
        return

    item = items[photo_index]
    if not isinstance(item, dict) or item.get("type") != "photo":
        await callback.answer("Фото не найдено", show_alert=True)
        return

    await state.set_state(EditCaptionState.waiting_for_value)
    await state.update_data(
        account_slug=account_slug,
        entry_id=entry_id,
        list_key=list_key,
        index=photo_index,
        chat_id=callback.message.chat.id,
        message_id=callback.message.message_id,
        file_id=item["file_id"],
    )
    caption_text = f"{build_photo_caption(entry, photo_index, item.get('caption', ''))}\n\nОтправьте новую подпись."
    try:
        await callback.message.edit_caption(
            caption=caption_text,
            reply_markup=photo_preview_keyboard(account_slug, entry_id, list_key, photo_index),
        )
    except Exception:
        pass
    await callback.answer()


@router.message(EditCaptionState.waiting_for_value)
async def caption_value(message: Message, state: FSMContext) -> None:
    value = (message.text or "").strip()
    data = await state.get_data()
    if not value:
        await safe_delete_user_message(message)
        await message.bot.edit_message_caption(
            chat_id=data["chat_id"],
            message_id=data["message_id"],
            caption="Подпись не должна быть пустой. Отправьте новый текст.",
            reply_markup=photo_preview_keyboard(data["account_slug"], data["entry_id"], data["list_key"], data["index"]),
        )
        return

    _, entry = get_entry(data["account_slug"], data["entry_id"])
    if not entry:
        await state.clear()
        return

    items = entry.get("lists", {}).get(data["list_key"], [])
    item = items[data["index"]]
    if not isinstance(item, dict) or item.get("type") != "photo":
        await state.clear()
        return

    item["caption"] = value
    saved = update_list_item(data["account_slug"], data["entry_id"], data["list_key"], data["index"], item)
    if not saved:
        await safe_delete_user_message(message)
        await message.bot.edit_message_caption(
            chat_id=data["chat_id"],
            message_id=data["message_id"],
            caption="Не удалось сохранить подпись.",
            reply_markup=photo_preview_keyboard(data["account_slug"], data["entry_id"], data["list_key"], data["index"]),
        )
        return

    await state.clear()
    await safe_delete_user_message(message)
    _, updated_entry = get_entry(data["account_slug"], data["entry_id"])
    updated_item = updated_entry.get("lists", {}).get(data["list_key"], [])[data["index"]]
    await message.bot.edit_message_media(
        media=InputMediaPhoto(
            media=updated_item["file_id"],
            caption=build_photo_caption(updated_entry, data["index"], updated_item.get("caption", "")),
        ),
        chat_id=data["chat_id"],
        message_id=data["message_id"],
        reply_markup=photo_preview_keyboard(data["account_slug"], data["entry_id"], data["list_key"], data["index"]),
    )


@router.callback_query(F.data.startswith("noop:"))
async def noop(callback: CallbackQuery) -> None:
    await callback.answer("Используйте (-) для удаления")


async def main() -> None:
    load_dotenv()
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError("Укажите BOT_TOKEN в окружении")

    logging.basicConfig(level=logging.INFO)
    bot = Bot(token=token)
    dispatcher = Dispatcher(storage=MemoryStorage())
    dispatcher.include_router(router)
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
