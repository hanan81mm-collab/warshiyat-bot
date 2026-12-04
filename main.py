import os, json, threading, traceback
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = "9144412949:AAEGjyg0Fvu9F6EyHJ8KEe9wm-SxMZUp1Gc"
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DATA_FILE = "warshiyat.json"

app_flask = Flask(__name__)
@app_flask.route("/")
def home():
    return "Warshiyat bot is running!"
def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app_flask.run(host="0.0.0.0", port=port)

def load_data():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_data(d):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

data = load_data()

def get_chat(chat_id):
    key = str(chat_id)
    if key not in data:
        data[key] = {"current": [], "previous": [], "listeners": []}
    return data[key]

async def is_admin(context, chat_id, user_id, chat_type):
    if chat_type == "private":
        return user_id == ADMIN_ID
    try:
        mem = await context.bot.get_chat_member(chat_id, user_id)
        return mem.status in ("administrator", "creator")
    except:
        return False

def list_text(chat_data, title="القائمة الحالية"):
    lst = chat_data["current"]
    if not lst:
        return f"📋 {title}\n\nالقائمة فارغة"
    txt = f"📋 {title}\n\n"
    for i, name in enumerate(lst, 1):
        if i == 1:
            txt += f"▶️ {i}. {name} ← الدور عليها\n"
        else:
            txt += f"{i}. {name}\n"
    return txt

def keyboard_for_list(is_admin_user=False):
    # أزرار الطالبات - 4 أزرار فقط
    kb = [
        [InlineKeyboardButton("📝 سجل اسمي", callback_data="reg"),
         InlineKeyboardButton("👂 مستمعة", callback_data="listener")],
        [InlineKeyboardButton("❌ احذف اسمي", callback_data="del"),
         InlineKeyboardButton("📖 قرأت", callback_data="read")],
    ]
    if is_admin_user:
        kb.append([InlineKeyboardButton("✅ الطالبة قرأت", callback_data="admin_read")])
        kb.append([InlineKeyboardButton("⏭ تأخير الدور للطالبة الحالية", callback_data="delay")])
        kb.append([InlineKeyboardButton("📋 القائمة الحالية", callback_data="show_now"),
                   InlineKeyboardButton("📜 القائمة السابقة", callback_data="show_prev")])
    else:
        kb.append([InlineKeyboardButton("📋 القائمة الحالية", callback_data="show_now"),
                   InlineKeyboardButton("📜 القائمة السابقة", callback_data="show_prev")])
    return InlineKeyboardMarkup(kb)

async def post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    # يفتح قائمة جديدة - يحفظ القديمة في السابقة
    chat_data = get_chat(chat_id)
    if chat_data["current"]:
        chat_data["previous"] = chat_data["current"].copy()
        chat_data["current"] = []
        chat_data["listeners"] = []
        save_data(data)
    admin = await is_admin(context, chat_id, update.effective_user.id, update.effective_chat.type)
    await update.message.reply_text(
        "📋 قائمة جديدة\n\nالطالبات يسجلو أسمائهم 👇",
        reply_markup=keyboard_for_list(admin)
    )

async def list_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    chat_data = get_chat(chat_id)
    admin = await is_admin(context, chat_id, update.effective_user.id, update.effective_chat.type)
    await update.message.reply_text(list_text(chat_data, "القائمة الحالية"), reply_markup=keyboard_for_list(admin))

async def list_first(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    chat_data = get_chat(chat_id)
    admin = await is_admin(context, chat_id, update.effective_user.id, update.effective_chat.type)
    await update.message.reply_text(list_text({"current": chat_data["previous"]}, "القائمة السابقة"), reply_markup=keyboard_for_list(admin))

# أوامر عربية
async def list_now_ar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await list_now(update, context)
async def list_prev_ar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await list_first(update, context)

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat.id
    user = query.from_user
    name = user.first_name
    if user.username:
        name = f"{name} (@{user.username})"
    chat_data = get_chat(chat_id)
    admin = await is_admin(context, chat_id, user.id, query.message.chat.type)
    action = query.data

    if action == "reg":
        if name not in chat_data["current"] and name not in chat_data["listeners"]:
            chat_data["current"].append(name)
            save_data(data)
            await query.message.reply_text(f"تم تسجيل {name} ✅")
        else:
            await query.message.reply_text("راكي مسجلة من قبل")
    elif action == "listener":
        if name not in chat_data["listeners"] and name not in chat_data["current"]:
            chat_data["listeners"].append(name)
            save_data(data)
            await query.message.reply_text(f"تم تسجيلك مستمعة 👂 {name}")
        else:
            await query.message.reply_text("راكي مسجلة من قبل")
    elif action == "del":
        if name in chat_data["current"]:
            chat_data["current"].remove(name)
            save_data(data)
            await query.message.reply_text(f"تم حذف {name} ❌")
        elif name in chat_data["listeners"]:
            chat_data["listeners"].remove(name)
            save_data(data)
            await query.message.reply_text(f"تم حذفك من المستمعات ❌")
        else:
            await query.message.reply_text("اسمك ماشي مسجل")
    elif action == "read":
        if name in chat_data["current"]:
            chat_data["current"].remove(name)
            save_data(data)
            await query.message.reply_text(f"بارك الله فيك و طيب الله انفاسك يا {name} 🌸")
        else:
            await query.message.reply_text("سجلي اسمك أولا")
    elif action == "admin_read":
        if not admin:
            await query.message.reply_text("هذا الزر للمشرفات فقط")
            return
        if chat_data["current"]:
            name_done = chat_data["current"].pop(0)
            save_data(data)
            await query.message.reply_text(f"بارك الله فيك و طيب الله انفاسك يا {name_done} 🌸")
        else:
            await query.message.reply_text("القائمة فارغة")
    elif action == "delay":
        if not admin:
            await query.message.reply_text("هذا الزر للمشرفات فقط")
            return
        if chat_data["current"]:
            first = chat_data["current"].pop(0)
            chat_data["current"].append(first)
            save_data(data)
            await query.message.reply_text(f"تم تأخير الدور لـ {first} ⏭")
        else:
            await query.message.reply_text("القائمة فارغة")
    elif action == "show_now":
        await query.message.reply_text(list_text(chat_data, "القائمة الحالية"), reply_markup=keyboard_for_list(admin))
    elif action == "show_prev":
        await query.message.reply_text(list_text({"current": chat_data["previous"]}, "القائمة السابقة"), reply_markup=keyboard_for_list(admin))

    # تحديث الرسالة الأصلية
    try:
        await query.edit_message_text(list_text(chat_data, "القائمة الحالية"), reply_markup=keyboard_for_list(admin))
    except:
        pass

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"ID تاعك: {update.effective_user.id}\nChat ID: {update.effective_chat.id}")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📋 أوامر ورشيات:\n/post - قائمة جديدة\n/list_now - القائمة الحالية\n/list_first - القائمة السابقة\n/القائمة_الحالية - القائمة الحالية\n/القائمة_السابقة - القائمة السابقة\n/myid - ID تاعك")

if __name__ == "__main__":
    print("Starting Warshiyat bot...", flush=True)
    try:
        threading.Thread(target=run_flask, daemon=True).start()
        app = ApplicationBuilder().token(TOKEN).build()
        app.add_handler(CommandHandler("post", post))
        app.add_handler(CommandHandler("list_now", list_now))
        app.add_handler(CommandHandler("list_first", list_first))
        app.add_handler(CommandHandler("myid", myid))
        app.add_handler(CommandHandler("help", help_cmd))
        # أوامر عربية
        app.add_handler(MessageHandler(filters.Regex(r"^/القائمة_الحالية$"), list_now_ar))
        app.add_handler(MessageHandler(filters.Regex(r"^/القائمة_السابقة$"), list_prev_ar))
        app.add_handler(CallbackQueryHandler(button))
        print("Handlers added", flush=True)
        app.run_polling()
    except Exception as e:
        print(f"ERROR: {e}", flush=True)
        traceback.print_exc()
