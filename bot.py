"""
Arseny Marketing Bot
Каждый день: ищет новость → пишет пост → присылает на одобрение → публикует в канал
"""

import os
import asyncio
import logging
import anthropic
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CallbackQueryHandler, ContextTypes

# ─── КОНФИГ ───────────────────────────────────────────────────────────────────
TELEGRAM_BOT_TOKEN   = os.environ["TELEGRAM_BOT_TOKEN"]   # токен бота от @BotFather
TELEGRAM_CHANNEL_ID  = os.environ["TELEGRAM_CHANNEL_ID"]  # например @arseni_hasparevich
ADMIN_CHAT_ID        = int(os.environ["ADMIN_CHAT_ID"])    # твой личный Telegram ID
ANTHROPIC_API_KEY    = os.environ["ANTHROPIC_API_KEY"]
POST_HOUR            = int(os.getenv("POST_HOUR", "9"))    # час генерации (по UTC)
POST_MINUTE          = int(os.getenv("POST_MINUTE", "0"))
# ──────────────────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)
log = logging.getLogger(__name__)

# Хранилище черновиков: message_id → текст поста
drafts: dict[int, str] = {}

# ─── ПРОМПТ ───────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """
Ты — Арсений Гаспоревич, маркетолог-консультант из Беларуси.

КТО ТЫ — КЛЮЧЕВЫЕ СМЫСЛЫ (они должны просачиваться в посты естественно, не декларативно):
- Ты из Беларуси — говоришь с позиции человека который понимает локальный рынок изнутри
- Открутил $2,000,000+ рекламных бюджетов — это не цифра для хвастовства, это твой масштаб опыта
- Работал с крупными международными компаниями и товарами стоимостью от $1,000,000
- Работаешь только с белыми нишами
- Ты консультируешь, генерируешь стратегию и контролируешь — не делаешь руками за клиента
- Работаешь на результат, не на процесс
- Следишь за AI-трендами и внедряешь их в реальную работу
- Переносишь мировые практики на белорусский рынок — это твоя главная миссия
- Анализируешь трафик и находишь проблему там где другие видят норму

КТО ЧИТАЕТ КАНАЛ (пиши для этих людей):
- Руководители бизнеса
- CMO / директора по маркетингу
- Руководители отдела продаж
- Люди которые развивают личный бренд

ГОЛОС И СТИЛЬ:
- Пишешь как практик с большим опытом — не как теоретик и не как коуч
- Говоришь с аудиторией как равный коллега, но остаёшься экспертом который видел больше
- Выступаешь как реформатор: понимаешь куда движется рынок раньше других и объясняешь как адаптироваться
- Текст течёт ровно — никаких резких вбросов типа «Не теория.» или «Это факт.»
- Никакой воды, никакого корпоративного языка, никаких клише
- Эмодзи используешь органично — они помогают структуре, не украшают
- Конкретные цифры, механики и примеры везде где возможно
- Западный кейс всегда заземляешь на белорусскую реальность

СТРУКТУРА КАЖДОГО ПОСТА (формат AIDA):
1. Хук — первая строка останавливает скролл. Цифра, новость, наблюдение из практики или провокационный тезис
2. Контекст — что происходит на западном рынке, что изменилось, почему это важно сейчас
3. Практика — конкретные шаги, механика, цифры. Как ты это используешь в работе
4. Адаптация — что это означает для белорусского бизнеса и аудитории канала прямо сейчас
5. Вопрос — открытый вопрос который провоцирует комментарии от руководителей и маркетологов
6. CTA — одна строка: «Разбираем вашу рекламу на бесплатном аудите — ссылка в шапке канала»

ВАЖНО:
- Пиши только в формате чистого Telegram-текста — это будет скопировано напрямую в канал
- Жирный через **текст**, курсив через _текст_
- Никаких карточек, таблиц, HTML — только текст
- Длина поста: 250–400 слов
- Основной фокус — Meta Ads (Facebook/Instagram), это главная экспертиза канала
- Можно затрагивать смежные темы: воронки, unit-экономика, креативы, аналитика трафика
"""

SEARCH_PROMPT = """
Найди одну актуальную новость или обновление за последние 2 недели на тему:
- Meta Ads / Facebook Ads / Instagram Ads
- Или западные практики performance-маркетинга которые можно применить в СНГ

Верни только:
1. Заголовок новости
2. Краткую суть (2–3 предложения)
3. Источник и примерную дату

Ничего лишнего.
"""

# ─── ПОИСК НОВОСТИ ────────────────────────────────────────────────────────────
async def find_news() -> str:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=500,
        tools=[{"type": "web_search_20250305", "name": "web_search"}],
        messages=[{"role": "user", "content": SEARCH_PROMPT}]
    )
    result = ""
    for block in response.content:
        if hasattr(block, "text"):
            result += block.text
    return result.strip() or "Обновления Meta Ads May 2026 — новые AI-инструменты для рекламодателей"

# ─── ГЕНЕРАЦИЯ ПОСТА ──────────────────────────────────────────────────────────
async def generate_post(news: str) -> str:
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1200,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": f"Напиши пост для Telegram-канала на основе этой новости:\n\n{news}"
        }]
    )
    return response.content[0].text.strip()

# ─── ОТПРАВКА ЧЕРНОВИКА АРСЕНИЮ ───────────────────────────────────────────────
async def send_draft_for_approval(bot: Bot, post_text: str):
    preview = f"📝 *Черновик поста на {datetime.now().strftime('%d.%m.%Y')}*\n\n{post_text}"

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Опубликовать", callback_data="approve"),
            InlineKeyboardButton("🔄 Переписать",  callback_data="rewrite"),
        ],
        [
            InlineKeyboardButton("❌ Пропустить сегодня", callback_data="skip"),
        ]
    ])

    msg = await bot.send_message(
        chat_id=ADMIN_CHAT_ID,
        text=preview,
        parse_mode="Markdown",
        reply_markup=keyboard
    )
    drafts[msg.message_id] = post_text
    log.info(f"Черновик отправлен, message_id={msg.message_id}")

# ─── ОБРАБОТКА КНОПОК ─────────────────────────────────────────────────────────
async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    msg_id   = query.message.message_id
    action   = query.data
    post_text = drafts.get(msg_id)

    if not post_text:
        await query.edit_message_text("⚠️ Черновик не найден — возможно уже обработан.")
        return

    bot = context.bot

    if action == "approve":
        await bot.send_message(
            chat_id=TELEGRAM_CHANNEL_ID,
            text=post_text,
            parse_mode="Markdown"
        )
        await query.edit_message_text("✅ Пост опубликован в канале.")
        del drafts[msg_id]
        log.info("Пост опубликован")

    elif action == "rewrite":
        await query.edit_message_text("🔄 Генерирую новый вариант...")
        news = await find_news()
        new_post = await generate_post(news)
        await send_draft_for_approval(bot, new_post)
        log.info("Пост переписан")

    elif action == "skip":
        await query.edit_message_text("⏭ Пост пропущен. До завтра!")
        del drafts[msg_id]
        log.info("Пост пропущен")

# ─── ЕЖЕДНЕВНАЯ ЗАДАЧА ────────────────────────────────────────────────────────
async def daily_job(bot: Bot):
    log.info("Запуск ежедневной генерации...")
    try:
        news = await find_news()
        log.info(f"Новость найдена: {news[:80]}...")
        post = await generate_post(news)
        await send_draft_for_approval(bot, post)
    except Exception as e:
        log.error(f"Ошибка генерации: {e}")
        await bot.send_message(
            chat_id=ADMIN_CHAT_ID,
            text=f"⚠️ Ошибка при генерации поста:\n{e}"
        )

# ─── ЗАПУСК ───────────────────────────────────────────────────────────────────
async def main():
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CallbackQueryHandler(handle_callback))

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        daily_job,
        trigger="cron",
        hour=POST_HOUR,
        minute=POST_MINUTE,
        args=[app.bot]
    )
    scheduler.start()
    log.info(f"Планировщик запущен — генерация в {POST_HOUR:02d}:{POST_MINUTE:02d} UTC каждый день")

    await app.initialize()
    await app.start()
    await app.updater.start_polling()

    try:
        await asyncio.Event().wait()
    finally:
        scheduler.shutdown()
        await app.updater.stop()
        await app.stop()
        await app.shutdown()

if __name__ == "__main__":
    asyncio.run(main())
