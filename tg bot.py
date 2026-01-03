import re
import logging
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

logging.basicConfig(format='%(asctime)s - %(levelname)s - %(message)s', level=logging.ERROR)

# --- SOZLAMALAR ---
TOKEN = "8298783007:AAHb8n_3soeCtsUUc2YFUR0HlAVrmtomqaI"
ADMIN_ID = 6146802555
SERVICE_PER_PERSON = 4000

FISH_KILO_PRICES = {
    "🐟 Sazan (1 kg = 110,000 so'm)": 110000,
    "🐟 Talstalob (1 kg = 80,000 so'm)": 80000
}
DRINKS_PRICES = {
    "🥤 Kola (15,000)": 15000, "🥤 Fanta (15,000)": 15000, "🥤 Pepsi (15,000)": 15000,
    "☕ Ko'k choy (3,000)": 3000, "☕ Qora choy (3,000)": 3000, "🍋 Limon choy (10,000)": 10000
}
SALADS_PRICES = {
    "🥒 Tuzlangan bodring (10,000)": 10000, "🍅 Tuzlangan pomidor (10,000)": 10000,
    "🥬 Tuzlangan karam (10,000)": 10000, "🐟 Xe (20,000)": 20000
}
ALL_OTHER_PRICES = {**DRINKS_PRICES, **SALADS_PRICES}

def main_menu_keyboard():
    return ReplyKeyboardMarkup([["🍽 Menyu"], ["🛒 Savat"], ["📍 Manzil", "📞 Aloqa"]], resize_keyboard=True)

def categories_keyboard():
    return ReplyKeyboardMarkup([["🐠 Baliqlar", "🥤 Ichimliklar"], ["🥗 Tuzlamalar/Salatlar"], ["🛒 Savat", "🔙 Bosh sahifa"]], resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    context.user_data['cart'] = {}
    await update.message.reply_text("✨ **Baliq Choyxona botiga xush kelibsiz!**", reply_markup=main_menu_keyboard())

async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id
    if 'cart' not in context.user_data: context.user_data['cart'] = {}

    # --- ADMIN JAVOBI ---
    if user_id == ADMIN_ID and update.message.reply_to_message:
        try:
            target_id = re.search(r"ID: (\d+)", update.message.reply_to_message.text).group(1)
            weight, price = text.split(":")
            context.bot_data[f"pending_{target_id}"] = {"weight": weight, "price": int(price)}
            await context.bot.send_message(chat_id=int(target_id), text=f"⚖️ **Baliq tortildi!**\n\n⚖️ Vazni: *{weight} kg*\n💰 Baliq narxi: *{int(price):,} so'm*\n\nRozimisiz? ✅",
                reply_markup=ReplyKeyboardMarkup([["✅ Roziman", "❌ Rad etish"]], resize_keyboard=True), parse_mode="Markdown")
            await update.message.reply_text("✅ Mijozga yuborildi.")
            return
        except: await update.message.reply_text("Xato! `kg:summa` yozing."); return

    # --- MIJOZ TASDIQLASHI ---
    if text == "✅ Roziman":
        data = context.bot_data.get(f"pending_{user_id}")
        if data:
            report = f"📋 **YAKUNIY HISOB-CHЕK**\n\n🐟 Baliq: {data['price']:,} so'm ({data['weight']} kg)\n"
            total = data['price']
            for item, count in context.user_data['cart'].items():
                if item in ALL_OTHER_PRICES:
                    cost = ALL_OTHER_PRICES[item] * count
                    total += cost
                    report += f"🔸 {item} x {count}: {cost:,} so'm\n"
            service = context.user_data.get('people_count', 0) * SERVICE_PER_PERSON
            total += service
            report += f"⚙️ Xizmat ({context.user_data['people_count']} kishi): {service:,} so'm\n──────────────────\n💰 **JAMI: {total:,} so'm**"
            await update.message.reply_text(report, reply_markup=main_menu_keyboard(), parse_mode="Markdown")
            await context.bot.send_message(ADMIN_ID, f"✅ TASDIQLANDI (ID: {user_id})")
            context.user_data['cart'] = {}
            return

    elif text == "❌ Rad etish":
        await update.message.reply_text("❌ Rad etildi. Baliq turini yoki miqdorini qaytadan tanlang:", reply_markup=ReplyKeyboardMarkup([["🐠 Baliqlar"]], resize_keyboard=True))
        # Savatdan eski baliq ma'lumotlarini o'chirish
        fish_keys = [k for k in context.user_data['cart'].keys() if "kg" in k or "Sazan" in k or "Talstalob" in k]
        for k in fish_keys: del context.user_data['cart'][k]
        return

    # --- KG QABUL QILISH ---
    if 'waiting_for_weight' in context.user_data:
        fish_name = context.user_data.pop('waiting_for_weight')
        context.user_data['cart'][f"{fish_name} (Mijoz so'radi: {text})"] = 1
        await update.message.reply_text(f"✅ Savatga qo'shildi. Yana biror narsa buyurtma qilasizmi?", reply_markup=categories_keyboard())
        return

    # --- MENYU BO'LIMLARI ---
    if text in ["🍽 Menyu", "🔙 Menyu"]:
        await update.message.reply_text("Toifani tanlang:", reply_markup=categories_keyboard())

    elif text == "🐠 Baliqlar":
        kb = [[k] for k in FISH_KILO_PRICES.keys()] + [["🛒 Savat", "🔙 Menyu"]]
        await update.message.reply_text("Baliq turini tanlang:", reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True))

    elif text in FISH_KILO_PRICES:
        context.user_data['waiting_for_weight'] = text
        await update.message.reply_text(f"⚖️ {text}\n\nQancha buyurtma qilmoqchisiz (masalan: 2.5 kg yoki 3 ta baliq)?")

    elif text == "🥤 Ichimliklar":
        kb = [list(DRINKS_PRICES.keys())[i:i+2] for i in range(0, len(DRINKS_PRICES), 2)] + [["🛒 Savat", "🔙 Menyu"]]
        await update.message.reply_text("Ichimliklar:", reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True))

    elif text == "🥗 Tuzlamalar/Salatlar":
        kb = [list(SALADS_PRICES.keys())[i:i+2] for i in range(0, len(SALADS_PRICES), 2)] + [["🛒 Savat", "🔙 Menyu"]]
        await update.message.reply_text("Salatlar:", reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True))

    elif text in ALL_OTHER_PRICES:
        context.user_data['cart'][text] = context.user_data['cart'].get(text, 0) + 1
        await update.message.reply_text(f"✅ {text} qo'shildi")

    # --- SAVAT VA JOY TANLASH ---
    elif text == "🛒 Savat":
        cart = context.user_data.get('cart', {})
        if not cart:
            await update.message.reply_text("Savat bo'sh!")
        else:
            res = "🛒 **Savatingizda:**\n\n" + "\n".join([f"🔸 {k} x {v}" for k, v in cart.items()])
            await update.message.reply_text(res, reply_markup=ReplyKeyboardMarkup([["🪑 Joyni tanlash"], ["🗑 Tozalash", "🍽 Menyu"]], resize_keyboard=True), parse_mode="Markdown")

    elif text == "🪑 Joyni tanlash":
        await update.message.reply_text("Qayerda o'tirmoqchisiz?", reply_markup=ReplyKeyboardMarkup([["1-xona", "2-xona", "3-xona"], ["🏠 Zal", "🥡 Olib ketish"]], resize_keyboard=True))

    elif text in ["1-xona", "2-xona", "3-xona", "🏠 Zal"]:
        context.user_data['location'] = text
        await update.message.reply_text("Necha kishi?", reply_markup=ReplyKeyboardMarkup([["1", "2", "3", "4", "5"], ["6", "10", "15", "20"]], resize_keyboard=True))

    elif text == "🥡 Olib ketish":
        context.user_data['location'] = text; context.user_data['people_count'] = 0
        await update.message.reply_text("Telefoningizni yuboring:", reply_markup=ReplyKeyboardMarkup([[KeyboardButton("📱 Ulashish", request_contact=True)]], resize_keyboard=True))

    elif text.isdigit():
        context.user_data['people_count'] = int(text)
        await update.message.reply_text("Telefoningizni yuboring:", reply_markup=ReplyKeyboardMarkup([[KeyboardButton("📱 Ulashish", request_contact=True)]], resize_keyboard=True))

    elif text == "📍 Manzil": await update.message.reply_text("📍 Sirdaryo, Sayxunobod.")
    elif text == "📞 Aloqa": await update.message.reply_text("📞 Tel: +998990090410")
    elif text in ["🔙 Bosh sahifa", "🗑 Tozalash"]: await start(update, context)

async def contact_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    cart_items = "\n".join([f"• {k} ({v} ta)" for k, v in context.user_data['cart'].items()])
    admin_msg = f"🔔 **BUYURTMA!**\nID: {user.id}\n👤: {user.full_name}\n📞: +{update.message.contact.phone_number}\n📍: {context.user_data.get('location')}\n👥: {context.user_data.get('people_count')}\n🍱 **BUYURTMA:**\n{cart_items}\n\n👆 REPLAY: `kg:summa` yozing."
    await context.bot.send_message(ADMIN_ID, admin_msg)
    await update.message.reply_text("✅ Buyurtma yuborildi. Baliq tortilgach narxi keladi.", reply_markup=main_menu_keyboard())

def main():
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.CONTACT, contact_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    app.run_polling()

if __name__ == "__main__": main()