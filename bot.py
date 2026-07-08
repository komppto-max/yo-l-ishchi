import os
import logging
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes
)

# ─── SOZLAMALAR ───────────────────────────────────────────
8794076089:AAG0xqLYm7pEDevKb0dJAo8wPEMzski4q1A = os.environ.get("8794076089:AAG0xqLYm7pEDevKb0dJAo8wPEMzski4q1A", "8794076089:AAG0xqLYm7pEDevKb0dJAo8wPEMzski4q1A")
ADMIN_ID   = int(os.environ.get("298914417", "298914417"))
# ──────────────────────────────────────────────────────────

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Ishchilar ma'lumotlari (xotirada saqlanadi)
workers = {}   # {user_id: {"name": ..., "last_loc": ..., "last_time": ...}}
tracking = {}  # {user_id: bool} — tracking yoqilganmi

# ─── ISHCHI BUYRUQLARI ────────────────────────────────────

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Ishchi /start bosganida"""
    user = update.effective_user
    workers[user.id] = {
        "name": user.full_name,
        "username": user.username or "-",
        "last_loc": None,
        "last_time": None,
        "active": False
    }
    keyboard = ReplyKeyboardMarkup([
        [KeyboardButton("▶️ Ish boshladim", request_location=False)],
        [KeyboardButton("📍 Joylashuvimni yuborish", request_location=True)],
        [KeyboardButton("⏹ Ish tugatdim")],
    ], resize_keyboard=True)

    await update.message.reply_text(
        f"Salom, {user.full_name}! 👷\n\n"
        f"Yo'l ishchilari kuzatuv tizimiga xush kelibsiz.\n\n"
        f"Ish boshlaganingizda '▶️ Ish boshladim' tugmasini bosing,\n"
        f"keyin '📍 Joylashuvimni yuborish' tugmasi chiqadi.",
        reply_markup=keyboard
    )
    # Adminga xabar
    await ctx.bot.send_message(
        ADMIN_ID,
        f"🆕 Yangi ishchi qo'shildi:\n"
        f"👤 {user.full_name}\n"
        f"🆔 ID: {user.id}\n"
        f"📱 @{user.username or 'username yoq'}"
    )

async def ish_boshladi(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Ish boshlandi"""
    user = update.effective_user
    now = datetime.now().strftime("%H:%M")

    if user.id not in workers:
        workers[user.id] = {"name": user.full_name, "username": "-", "last_loc": None, "last_time": None}

    workers[user.id]["active"] = True
    tracking[user.id] = True

    keyboard = ReplyKeyboardMarkup([
        [KeyboardButton("📍 Joylashuvimni yuborish", request_location=True)],
        [KeyboardButton("⏹ Ish tugatdim")],
    ], resize_keyboard=True)

    await update.message.reply_text(
        f"✅ Ish boshlandi! Soat {now}\n\n"
        f"Endi '📍 Joylashuvimni yuborish' tugmasini bosing.",
        reply_markup=keyboard
    )
    await ctx.bot.send_message(
        ADMIN_ID,
        f"▶️ <b>{workers[user.id]['name']}</b> ish boshladi\n"
        f"🕐 Soat: {now}",
        parse_mode="HTML"
    )

async def ish_tugadi(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Ish tugadi"""
    user = update.effective_user
    now = datetime.now().strftime("%H:%M")

    if user.id in workers:
        workers[user.id]["active"] = False
    tracking[user.id] = False

    keyboard = ReplyKeyboardMarkup([
        [KeyboardButton("▶️ Ish boshladim")],
    ], resize_keyboard=True)

    await update.message.reply_text(
        f"⏹ Ish tugadi! Soat {now}\nYaxshi dam oling! 👋",
        reply_markup=keyboard
    )
    await ctx.bot.send_message(
        ADMIN_ID,
        f"⏹ <b>{workers.get(user.id, {}).get('name', str(user.id))}</b> ish tugatdi\n"
        f"🕐 Soat: {now}",
        parse_mode="HTML"
    )

async def location_received(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Ishchi lokatsiya yubordi"""
    user = update.effective_user
    loc = update.message.location
    now = datetime.now().strftime("%d.%m.%Y %H:%M")

    if user.id not in workers:
        workers[user.id] = {"name": user.full_name, "username": "-", "active": True}

    workers[user.id]["last_loc"] = (loc.latitude, loc.longitude)
    workers[user.id]["last_time"] = now

    await update.message.reply_text("📍 Joylashuv qabul qilindi! ✅")

    # Adminga lokatsiya yuborish
    name = workers[user.id].get("name", str(user.id))
    await ctx.bot.send_message(
        ADMIN_ID,
        f"📍 <b>{name}</b>\n🕐 {now}",
        parse_mode="HTML"
    )
    await ctx.bot.send_location(
        ADMIN_ID,
        latitude=loc.latitude,
        longitude=loc.longitude
    )

# ─── ADMIN BUYRUQLARI ─────────────────────────────────────

async def admin_check(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Faqat admin uchun autentifikatsiya tekshiruvi"""
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("❌ Bu buyruq faqat admin uchun!")
        return False
    return True

async def barchasi(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/barchasi — barcha ishchilar ro'yxati"""
    if not await admin_check(update, ctx):
        return

    if not workers:
        await update.message.reply_text("👷 Hozircha hech kim qo'shilmagan.")
        return

    now = datetime.now().strftime("%H:%M")
    text = f"👷 <b>Barcha ishchilar</b> ({now}):\n\n"

    for uid, w in workers.items():
        status = "🟢 Ish ustida" if w.get("active") else "🔴 Dam olmoqda"
        last_time = w.get("last_time", "—")
        text += (
            f"• <b>{w.get('name', uid)}</b>\n"
            f"  {status}\n"
            f"  Oxirgi joylashuv: {last_time}\n\n"
        )

    await update.message.reply_text(text, parse_mode="HTML")

async def harita(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/harita — barcha ishchilarning so'nggi lokatsiyasi"""
    if not await admin_check(update, ctx):
        return

    faol = {uid: w for uid, w in workers.items()
            if w.get("last_loc") and w.get("active")}

    if not faol:
        await update.message.reply_text(
            "📍 Hozircha joylashuv ma'lumoti yo'q.\n"
            "Ishchilar '📍 Joylashuvimni yuborish' tugmasini bosishi kerak."
        )
        return

    await update.message.reply_text(
        f"📍 <b>{len(faol)} ta ishchi</b>ning joylashuvi:",
        parse_mode="HTML"
    )
    for uid, w in faol.items():
        lat, lon = w["last_loc"]
        await ctx.bot.send_message(
            update.effective_chat.id,
            f"👷 <b>{w.get('name', uid)}</b>\n🕐 {w.get('last_time', '—')}",
            parse_mode="HTML"
        )
        await ctx.bot.send_location(
            update.effective_chat.id,
            latitude=lat,
            longitude=lon
        )

async def ping(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/ping — barcha faol ishchilarga lokatsiya so'rash"""
    if not await admin_check(update, ctx):
        return

    faol_count = 0
    for uid, w in workers.items():
        if w.get("active"):
            try:
                keyboard = ReplyKeyboardMarkup([
                    [KeyboardButton("📍 Joylashuvimni yuborish", request_location=True)],
                    [KeyboardButton("⏹ Ish tugatdim")],
                ], resize_keyboard=True)
                await ctx.bot.send_message(
                    uid,
                    "📍 Iltimos, joylashuvingizni yuboring!",
                    reply_markup=keyboard
                )
                faol_count += 1
            except Exception as e:
                logger.warning(f"Xabar yuborib bo'lmadi {uid}: {e}")

    await update.message.reply_text(
        f"✅ {faol_count} ta faol ishchiga so'rov yuborildi!"
    )

async def yordam(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/yordam — buyruqlar ro'yxati"""
    if update.effective_user.id == ADMIN_ID:
        text = (
            "👨‍💼 <b>Admin buyruqlari:</b>\n\n"
            "/barchasi — barcha ishchilar ro'yxati\n"
            "/harita — barcha so'nggi lokatsiyalar\n"
            "/ping — lokatsiya so'rash\n"
            "/yordam — bu yordam\n\n"
            "👷 <b>Ishchi buyruqlari:</b>\n\n"
            "/start — botni ishga tushirish\n"
            "▶️ Ish boshladim — ish boshlanishi\n"
            "📍 Joylashuvimni yuborish — lokatsiya\n"
            "⏹ Ish tugatdim — ish tugashi"
        )
    else:
        text = (
            "👷 <b>Buyruqlar:</b>\n\n"
            "/start — botni ishga tushirish\n"
            "▶️ Ish boshladim — ish boshlanishi\n"
            "📍 Joylashuvimni yuborish — lokatsiya\n"
            "⏹ Ish tugatdim — ish tugashi"
        )
    await update.message.reply_text(text, parse_mode="HTML")

async def my_id(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """/id — foydalanuvchi ID sini ko'rsatish"""
    uid = update.effective_user.id
    await update.message.reply_text(
        f"Sizning Telegram ID ingiz: <code>{uid}</code>",
        parse_mode="HTML"
    )

# ─── ASOSIY ISHGA TUSHIRISH ───────────────────────────────

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Ishchi buyruqlari
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("id", my_id))
    app.add_handler(CommandHandler("yordam", yordam))

    # Admin buyruqlari
    app.add_handler(CommandHandler("barchasi", barchasi))
    app.add_handler(CommandHandler("harita", harita))
    app.add_handler(CommandHandler("ping", ping))

    # Tugmalar
    app.add_handler(MessageHandler(
        filters.Regex("▶️ Ish boshladim"), ish_boshladi
    ))
    app.add_handler(MessageHandler(
        filters.Regex("⏹ Ish tugatdim"), ish_tugadi
    ))

    # Lokatsiya
    app.add_handler(MessageHandler(filters.LOCATION, location_received))

    logger.info("Bot ishga tushdi! ✅")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
