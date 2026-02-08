"""
AutoSaleBot — Telegram бот для продажу авто.
Головне меню: Авто в наявності, Авто на аукціоні, Контакти, Наші переваги, Локація.
Після вибору "Авто в наявності" або "Авто на аукціоні" — фільтри: рік, тип палива, пробіг, клас авто.
"""

import os
import logging
from telegram import ReplyKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# Логування
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Головне меню
MENU_AUTO_STOCK = "Авто в наявності"
MENU_AUTO_AUCTION = "Авто на аукціоні"
MENU_CONTACTS = "Контакти"
MENU_ADVANTAGES = "Наші переваги"
MENU_LOCATION = "Локація"

# Фільтри — пункти меню
FILTER_YEAR = "Рік"
FILTER_FUEL = "Тип палива"
FILTER_MILEAGE = "Пробіг"
FILTER_CLASS = "Клас авто"
FILTER_SHOW_RESULTS = "Показати результат"
BTN_BACK = "◀️ Назад"
BTN_CUSTOM = "Ввести своє"

# Варіанти фільтрів (значення для збереження)
YEAR_OPTIONS = ["2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025"]
FUEL_OPTIONS = ["Бензин", "Дизель", "Газ", "Електро", "Гібрид"]
MILEAGE_OPTIONS = [
    "до 50 000 км",
    "до 100 000 км",
    "до 150 000 км",
    "до 200 000 км",
    "200 000+ км",
]
CLASS_OPTIONS = [
    "Седан",
    "Кросовер",
    "Позашляховик",
    "Хетчбек",
    "Універсал",
    "Мінівен",
]

# Ключі в user_data
LISTING_TYPE = "listing_type"
FILTERS = "filters"
FILTER_STATE = "filter_state"
AWAITING_FILTER = "awaiting_filter"


def get_main_keyboard():
    """Головна клавіатура."""
    keyboard = [
        [MENU_AUTO_STOCK, MENU_AUTO_AUCTION],
        [MENU_CONTACTS, MENU_ADVANTAGES],
        [MENU_LOCATION],
    ]
    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Оберіть пункт меню...",
    )


def get_filter_menu_keyboard():
    """Клавіатура меню фільтрів."""
    keyboard = [
        [FILTER_YEAR, FILTER_FUEL],
        [FILTER_MILEAGE, FILTER_CLASS],
        [FILTER_SHOW_RESULTS],
        [BTN_BACK],
    ]
    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder="Оберіть фільтр або покажіть результат...",
    )


def _option_keyboard(options, back=True):
    row_size = 2
    rows = []
    for i in range(0, len(options), row_size):
        rows.append(options[i : i + row_size])
    if back:
        rows.append([BTN_CUSTOM, BTN_BACK])
    return ReplyKeyboardMarkup(
        rows,
        resize_keyboard=True,
        is_persistent=True,
    )


def get_year_keyboard():
    return _option_keyboard(YEAR_OPTIONS)


def get_fuel_keyboard():
    return _option_keyboard(FUEL_OPTIONS)


def get_mileage_keyboard():
    return _option_keyboard(MILEAGE_OPTIONS)


def get_class_keyboard():
    return _option_keyboard(CLASS_OPTIONS)


def ensure_filters(context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get(FILTERS) is None:
        context.user_data[FILTERS] = {
            "year": None,
            "fuel": None,
            "mileage": None,
            "class": None,
        }


def format_filters_summary(filters_dict):
    parts = []
    if filters_dict.get("year"):
        parts.append(f"Рік: {filters_dict['year']}")
    if filters_dict.get("fuel"):
        parts.append(f"Паливо: {filters_dict['fuel']}")
    if filters_dict.get("mileage"):
        parts.append(f"Пробіг: {filters_dict['mileage']}")
    if filters_dict.get("class"):
        parts.append(f"Клас: {filters_dict['class']}")
    return ", ".join(parts) if parts else "не задано"


async def start(update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /start — вітання та головне меню."""
    context.user_data.pop(LISTING_TYPE, None)
    context.user_data.pop(FILTERS, None)
    context.user_data.pop(FILTER_STATE, None)
    context.user_data.pop(AWAITING_FILTER, None)
    user = update.effective_user
    welcome = (
        f"Вітаємо, {user.first_name}!\n\n"
        "🚗 Це бот для покупки авто. Оберіть потрібний пункт меню нижче."
    )
    await update.message.reply_text(
        welcome,
        reply_markup=get_main_keyboard(),
    )


async def enter_filter_flow(
    update: "telegram.Update",
    context: ContextTypes.DEFAULT_TYPE,
    listing_type: str,
) -> None:
    """Перехід у режим фільтрів (після вибору Авто в наявності / на аукціоні)."""
    ensure_filters(context)
    context.user_data[LISTING_TYPE] = listing_type
    context.user_data[FILTER_STATE] = "menu"
    context.user_data[FILTERS] = {"year": None, "fuel": None, "mileage": None, "class": None}
    title = "Авто в наявності" if listing_type == "stock" else "Авто на аукціоні"
    text = (
        f"🔍 <b>{title}</b>\n\n"
        "Оберіть фільтри по черзі або натисніть «Показати результат».\n"
        "Можна обрати значення з списку або «Ввести своє» для кожного фільтра."
    )
    await update.message.reply_text(
        text,
        reply_markup=get_filter_menu_keyboard(),
        parse_mode=ParseMode.HTML,
    )


async def handle_auto_stock(update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE) -> None:
    await enter_filter_flow(update, context, "stock")


async def handle_auto_auction(update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE) -> None:
    await enter_filter_flow(update, context, "auction")


async def handle_custom_filter_input(
    update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Обробка введеного вручну значення фільтра."""
    key = context.user_data.get(AWAITING_FILTER)
    if not key:
        return False
    value = (update.message.text or "").strip()
    if not value:
        await update.message.reply_text("Введіть значення текстом.")
        return
    context.user_data[FILTERS][key] = value
    context.user_data.pop(AWAITING_FILTER, None)
    context.user_data[FILTER_STATE] = "menu"
    summary = format_filters_summary(context.user_data[FILTERS])
    await update.message.reply_text(
        f"✅ Збережено. Поточні фільтри: {summary}\n\nОберіть наступний фільтр або «Показати результат».",
        reply_markup=get_filter_menu_keyboard(),
    )


async def handle_filter_back(
    update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Кнопка Назад — повернення до меню фільтрів або в головне меню."""
    state = context.user_data.get(FILTER_STATE)
    if state and state != "menu":
        context.user_data[FILTER_STATE] = "menu"
        summary = format_filters_summary(context.user_data.get(FILTERS, {}))
        await update.message.reply_text(
            f"Поточні фільтри: {summary}\n\nОберіть фільтр або «Показати результат».",
            reply_markup=get_filter_menu_keyboard(),
        )
        return
    if state == "menu":
        context.user_data.pop(LISTING_TYPE, None)
        context.user_data.pop(FILTERS, None)
        context.user_data.pop(FILTER_STATE, None)
        context.user_data.pop(AWAITING_FILTER, None)
        await update.message.reply_text(
            "Повернулись до головного меню.",
            reply_markup=get_main_keyboard(),
        )


async def handle_show_results(
    update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Показати результат по обраних фільтрах."""
    if context.user_data.get(FILTER_STATE) != "menu":
        return
    ensure_filters(context)
    f = context.user_data[FILTERS]
    listing_type = context.user_data.get(LISTING_TYPE, "stock")
    title = "Авто в наявності" if listing_type == "stock" else "Авто на аукціоні"
    summary = format_filters_summary(f)
    # Заглушка результатів — потім можна підключити БД або API
    text = (
        f"📋 <b>{title}</b>\n\n"
        f"<b>Ваші фільтри:</b> {summary}\n\n"
        "Тут буде список авто за обраними критеріями. "
        "Можна підключити базу даних або зовнішній каталог."
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)
    # Повертаємо в головне меню
    context.user_data.pop(LISTING_TYPE, None)
    context.user_data.pop(FILTERS, None)
    context.user_data.pop(FILTER_STATE, None)
    await update.message.reply_text(
        "Оберіть пункт меню.",
        reply_markup=get_main_keyboard(),
    )


async def handle_filter_menu_choice(
    update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Обробка вибору одного з фільтрів (Рік, Тип палива, Пробіг, Клас авто)."""
    if context.user_data.get(FILTER_STATE) != "menu":
        return
    text = update.message.text
    if text == FILTER_YEAR:
        context.user_data[FILTER_STATE] = "year"
        await update.message.reply_text(
            "Оберіть рік або введіть свій варіант:",
            reply_markup=get_year_keyboard(),
        )
    elif text == FILTER_FUEL:
        context.user_data[FILTER_STATE] = "fuel"
        await update.message.reply_text(
            "Оберіть тип палива або введіть свій варіант:",
            reply_markup=get_fuel_keyboard(),
        )
    elif text == FILTER_MILEAGE:
        context.user_data[FILTER_STATE] = "mileage"
        await update.message.reply_text(
            "Оберіть пробіг або введіть свій варіант (наприклад 75000 км):",
            reply_markup=get_mileage_keyboard(),
        )
    elif text == FILTER_CLASS:
        context.user_data[FILTER_STATE] = "class"
        await update.message.reply_text(
            "Оберіть клас авто або введіть свій варіант:",
            reply_markup=get_class_keyboard(),
        )


async def handle_year_option(
    update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE
) -> None:
    if context.user_data.get(FILTER_STATE) != "year":
        return
    text = update.message.text
    if text == BTN_BACK:
        context.user_data[FILTER_STATE] = "menu"
        await update.message.reply_text(
            "Оберіть фільтр або «Показати результат».",
            reply_markup=get_filter_menu_keyboard(),
        )
        return
    if text == BTN_CUSTOM:
        context.user_data[AWAITING_FILTER] = "year"
        await update.message.reply_text(
            "Введіть рік текстом (наприклад 2019 або 2017):",
            reply_markup=get_filter_menu_keyboard(),
        )
        context.user_data[FILTER_STATE] = "menu"
        return
    if text in YEAR_OPTIONS:
        ensure_filters(context)
        context.user_data[FILTERS]["year"] = text
        context.user_data[FILTER_STATE] = "menu"
        summary = format_filters_summary(context.user_data[FILTERS])
        await update.message.reply_text(
            f"✅ Рік: {text}. Поточні фільтри: {summary}",
            reply_markup=get_filter_menu_keyboard(),
        )


async def handle_fuel_option(
    update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE
) -> None:
    if context.user_data.get(FILTER_STATE) != "fuel":
        return
    text = update.message.text
    if text == BTN_BACK:
        context.user_data[FILTER_STATE] = "menu"
        await update.message.reply_text(
            "Оберіть фільтр або «Показати результат».",
            reply_markup=get_filter_menu_keyboard(),
        )
        return
    if text == BTN_CUSTOM:
        context.user_data[AWAITING_FILTER] = "fuel"
        await update.message.reply_text(
            "Введіть тип палива текстом (наприклад Газ бензин):",
            reply_markup=get_filter_menu_keyboard(),
        )
        context.user_data[FILTER_STATE] = "menu"
        return
    if text in FUEL_OPTIONS:
        ensure_filters(context)
        context.user_data[FILTERS]["fuel"] = text
        context.user_data[FILTER_STATE] = "menu"
        summary = format_filters_summary(context.user_data[FILTERS])
        await update.message.reply_text(
            f"✅ Тип палива: {text}. Поточні фільтри: {summary}",
            reply_markup=get_filter_menu_keyboard(),
        )


async def handle_mileage_option(
    update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE
) -> None:
    if context.user_data.get(FILTER_STATE) != "mileage":
        return
    text = update.message.text
    if text == BTN_BACK:
        context.user_data[FILTER_STATE] = "menu"
        await update.message.reply_text(
            "Оберіть фільтр або «Показати результат».",
            reply_markup=get_filter_menu_keyboard(),
        )
        return
    if text == BTN_CUSTOM:
        context.user_data[AWAITING_FILTER] = "mileage"
        await update.message.reply_text(
            "Введіть пробіг текстом (наприклад 75000 км або до 80 000):",
            reply_markup=get_filter_menu_keyboard(),
        )
        context.user_data[FILTER_STATE] = "menu"
        return
    if text in MILEAGE_OPTIONS:
        ensure_filters(context)
        context.user_data[FILTERS]["mileage"] = text
        context.user_data[FILTER_STATE] = "menu"
        summary = format_filters_summary(context.user_data[FILTERS])
        await update.message.reply_text(
            f"✅ Пробіг: {text}. Поточні фільтри: {summary}",
            reply_markup=get_filter_menu_keyboard(),
        )


async def handle_class_option(
    update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE
) -> None:
    if context.user_data.get(FILTER_STATE) != "class":
        return
    text = update.message.text
    if text == BTN_BACK:
        context.user_data[FILTER_STATE] = "menu"
        await update.message.reply_text(
            "Оберіть фільтр або «Показати результат».",
            reply_markup=get_filter_menu_keyboard(),
        )
        return
    if text == BTN_CUSTOM:
        context.user_data[AWAITING_FILTER] = "class"
        await update.message.reply_text(
            "Введіть клас авто текстом (наприклад Купе):",
            reply_markup=get_filter_menu_keyboard(),
        )
        context.user_data[FILTER_STATE] = "menu"
        return
    if text in CLASS_OPTIONS:
        ensure_filters(context)
        context.user_data[FILTERS]["class"] = text
        context.user_data[FILTER_STATE] = "menu"
        summary = format_filters_summary(context.user_data[FILTERS])
        await update.message.reply_text(
            f"✅ Клас: {text}. Поточні фільтри: {summary}",
            reply_markup=get_filter_menu_keyboard(),
        )


# Головне меню (без фільтрів)
async def handle_contacts(update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "📞 <b>Контакти</b>\n\n"
        "Телефон: +380 XX XXX XX XX\n"
        "Telegram: @your_contact\n"
        "Email: info@example.com\n\n"
        "Зв'яжіться з нами для консультації."
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)


async def handle_advantages(update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "⭐ <b>Наші переваги</b>\n\n"
        "• Перевірені авто з історією\n"
        "• Допомога з оформленням\n"
        "• Гарантія якості\n"
        "• Прозорі умови угоди"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)


async def handle_location(update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "📍 <b>Локація</b>\n\n"
        "Наша адреса: м. Київ, вул. Прикладная, 1\n\n"
        "Години роботи: Пн–Пт 9:00–18:00"
    )
    await update.message.reply_text(text, parse_mode=ParseMode.HTML)


async def dispatch_text(
    update: "telegram.Update", context: ContextTypes.DEFAULT_TYPE
) -> None:
    """Один обробник усіх текстових повідомлень: спочатку custom input, потім фільтри, потім головне меню."""
    text = (update.message.text or "").strip()

    # 1. Користувач вводить своє значення фільтра
    if context.user_data.get(AWAITING_FILTER):
        await handle_custom_filter_input(update, context)
        return

    # 2. Режим фільтрів
    if context.user_data.get(LISTING_TYPE):
        if text == BTN_BACK:
            await handle_filter_back(update, context)
            return
        if context.user_data.get(FILTER_STATE) == "menu":
            if text == FILTER_SHOW_RESULTS:
                await handle_show_results(update, context)
                return
            if text in (FILTER_YEAR, FILTER_FUEL, FILTER_MILEAGE, FILTER_CLASS):
                await handle_filter_menu_choice(update, context)
                return
        if context.user_data.get(FILTER_STATE) == "year":
            await handle_year_option(update, context)
            return
        if context.user_data.get(FILTER_STATE) == "fuel":
            await handle_fuel_option(update, context)
            return
        if context.user_data.get(FILTER_STATE) == "mileage":
            await handle_mileage_option(update, context)
            return
        if context.user_data.get(FILTER_STATE) == "class":
            await handle_class_option(update, context)
            return

    # 3. Головне меню
    if text == MENU_AUTO_STOCK:
        await handle_auto_stock(update, context)
        return
    if text == MENU_AUTO_AUCTION:
        await handle_auto_auction(update, context)
        return
    if text == MENU_CONTACTS:
        await handle_contacts(update, context)
        return
    if text == MENU_ADVANTAGES:
        await handle_advantages(update, context)
        return
    if text == MENU_LOCATION:
        await handle_location(update, context)
        return

    # Невідома команда / текст
    if context.user_data.get(LISTING_TYPE):
        await update.message.reply_text(
            "Оберіть пункт з клавіатури або введіть своє значення, якщо бот очікує його.",
            reply_markup=get_filter_menu_keyboard(),
        )
    else:
        await update.message.reply_text(
            "Оберіть пункт з головного меню нижче.",
            reply_markup=get_main_keyboard(),
        )


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        logger.error("Встановіть змінну середовища TELEGRAM_BOT_TOKEN")
        return

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, dispatch_text))

    logger.info("Бот запущено.")
    app.run_polling(allowed_updates=["message"])


if __name__ == "__main__":
    main()
