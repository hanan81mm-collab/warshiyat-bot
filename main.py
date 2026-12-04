import json, os
import threading
import traceback
from flask import Flask, jsonify, request
from flask_cors import CORS
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

TOKEN = "9275444696:AAE4uXvcQNfhj5IhO18Qc3PAqwlsM-_PeVM"
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
DATA_FILE = "books.json"
# حطي هنا رابط Netlify الجديد تاعك (بعد ما تحطي index.html)
WEBAPP_URL = "https://starlit-puppy-52959e.netlify.app"

MATERIALS = [
    "أحكام التجويد",
    "أصول ورش",
    "أحكام و أصول حفص",
    "العقيدة",
    "الفقه",
    "متون طالب العلم",
    "السيرة",
    "التفسير",
    "الحديث",
    "اللغة العربية",
    "الأدعية والأذكار",
    "أقوال العلماء",
    "كتب دينية",
    "غيرها"
]

HELP_TEXT = """🌸 كيف تستعمليني أختي الغالية 🌸

🎨 تفتحيه من البوت بـ 🎨 افتحي المكتبة الملونة

🌸 الملونة:
- كل مجموعة / قناة تشوف الملونة تاعها
- كتبي (للجميع) + كتب الرمادية تاع مجموعتها لي تندمج تلقائيا
- برك الملونة لي نحط فيها انا هم يشوفوها

⬛ الرمادية:
- غير في تيليغرام بالأزرار
- كل مجموعة تتحكم فيها وحدها
- كتبها يبانو تلقائيا في الملونة تاعها برك
- كتب المجموعة ما يشوفوهمش بعضهم بعض

📚 للطالبات:
- اكتبي /maktaba
- اختاري المادة
- اضغطي على اسم الكتاب باش يخرجلك

➕ للمشرفات:
- اكتبي /maktaba
- اختاري المكتبة العادية
- اختاري المادة
- اضغطي ➕ إضافة كتاب (PDF) ولا 🖼 إضافة بطاقة
- ابعتي الـ PDF وفي التعليق اكتبي عنوان الكتاب فقط

⚠ ملاحظات:
- كل مجموعة / قناة عندها مكتبتها وحدها
- الكتب اللي تنحط في الرمادية، تبان تلقائيا في الملونة تاع نفس المجموعة
- الإضافة غير للمشرفات، الطالبات يشوفو برك
- الملونة للعرض، والإضافة الأصلية في الرمادية
"""

app_flask = Flask(__name__)
CORS(app_flask)

@app_flask.route("/")
def home():
    return "Library bot is running!"

@app_flask.route("/api/books")
def api_books():
    chat_id = request.args.get("chat_id", "global")
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            all_data = json.load(f)
        global_books = all_data.get("global", {m: {} for m in MATERIALS})
        group_books = all_data.get(str(chat_id), {m: {} for m in MATERIALS})
        merged = {}
        for m in MATERIALS:
            merged[m] = {}
            for title, fid in global_books.get(m, {}).items():
                merged[m][title] = fid
            for title, fid in group_books.get(m, {}).items():
                merged[m][title] = fid
        return jsonify(merged)
    except:
        return jsonify({m: {} for m in MATERIALS})

def run_flask():
    port = int(os.environ.get("PORT", 10000))
    app_flask.run(host="0.0.0.0", port=port)

def load_all():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def save_all(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

all_books = load_all()

def get_books(chat_id):
    key = str(chat_id)
    if key not in all_books:
        all_books[key] = {m: {} for m in MATERIALS}
    for m in MATERIALS:
        if m not in all_books[key]:
            all_books[key][m] = {}
    return all_books[key]

async def is_admin(context, chat_id, user_id, chat_type):
    if chat_type == "private":
        return user_id == ADMIN_ID
    try:
        mem = await context.bot.get_chat_member(chat_id, user_id)
        return mem.status in ("administrator", "creator")
    except:
        return False

async def maktaba(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    keyboard = [
        [InlineKeyboardButton("🎨 افتحي المكتبة الملونة", url=f"{WEBAPP_URL}?chat_id={chat_id}")],
        [InlineKeyboardButton("📚 المكتبة العادية (أزرار)", callback_data="show_normal")],
        [InlineKeyboardButton("🌸 كيف تستعمليني أختي الغالية", callback_data="help")],
    ]
    await update.message.reply_text("📚 المكتبة العلمية 🌸\n\nاختاري:", reply_markup=InlineKeyboardMarkup(keyboard))

async def show_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [[InlineKeyboardButton("🔙 رجوع", callback_data="back_main")]]
    await query.edit_message_text(HELP_TEXT, reply_markup=InlineKeyboardMarkup(keyboard))

async def back_main(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [
        [InlineKeyboardButton("🎨 افتحي المكتبة الملونة", url=f"{WEBAPP_URL}?chat_id={query.message.chat.id}")],
        [InlineKeyboardButton("📚 المكتبة العادية (أزرار)", callback_data="show_normal")],
        [InlineKeyboardButton("🌸 كيف تستعمليني أختي الغالية", callback_data="help")],
    ]
    await query.edit_message_text("📚 المكتبة العلمية 🌸\n\nاختاري:", reply_markup=InlineKeyboardMarkup(keyboard))

async def show_normal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat.id
    books = get_books(chat_id)
    keyboard = []
    for i, mat in enumerate(MATERIALS):
        count = len(books.get(mat, {}))
        keyboard.append([InlineKeyboardButton(f"📚 {mat} ({count})", callback_data=f"m:{i}")])
    keyboard.append([InlineKeyboardButton("🌸 كيف تستعمليني", callback_data="help")])
    await query.edit_message_text("📚 المكتبة العلمية 🌸\n\nاختاري المادة:", reply_markup=InlineKeyboardMarkup(keyboard))

async def show_mat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat.id
    books = get_books(chat_id)
    i = int(query.data.split(":", 1)[1])
    mat = MATERIALS[i]
    keyboard = []
    titles = list(books.get(mat, {}).keys())
    for j, title in enumerate(titles):
        keyboard.append([InlineKeyboardButton(f"📖 {title}", callback_data=f"b:{i}:{j}")])
    keyboard.append([InlineKeyboardButton("➕ إضافة كتاب (PDF)", callback_data=f"ab:{i}")])
    keyboard.append([InlineKeyboardButton("🖼 إضافة بطاقة / صورة", callback_data=f"ai:{i}")])
    keyboard.append([InlineKeyboardButton("🔙 رجوع للمكتبة", callback_data="home")])
    await query.edit_message_text(f"📚 {mat}\n\nاضغطي على اسم الكتاب باش يخرجلك:", reply_markup=InlineKeyboardMarkup(keyboard))

async def back_home(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat.id
    books = get_books(chat_id)
    keyboard = []
    for i, mat in enumerate(MATERIALS):
        count = len(books.get(mat, {}))
        keyboard.append([InlineKeyboardButton(f"📚 {mat} ({count})", callback_data=f"m:{i}")])
    await query.edit_message_text("📚 المكتبة العلمية 🌸\n\nاختاري المادة:", reply_markup=InlineKeyboardMarkup(keyboard))

async def send_book(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat.id
    books = get_books(chat_id)
    _, i, j = query.data.split(":")
    i = int(i); j = int(j)
    mat = MATERIALS[i]
    titles = list(books.get(mat, {}).keys())
    title = titles[j]
    file_id = books[mat][title]
    try:
        await query.message.reply_document(document=file_id, caption=f"📖 {title}\n📚 {mat}")
    except:
        await query.message.reply_photo(photo=file_id, caption=f"📖 {title}\n📚 {mat}")

async def ask_add_book(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    i = int(query.data.split(":", 1)[1])
    mat = MATERIALS[i]
    if not await is_admin(context, query.message.chat.id, query.from_user.id, query.message.chat.type):
        await query.message.reply_text("هذا الأمر للمشرفات فقط.")
        return
    context.user_data["waiting_mat"] = mat
    context.user_data["waiting_type"] = "book"
    context.user_data["waiting_chat"] = query.message.chat.id
    await query.message.reply_text(f"ابعتي الـ PDF الآن لمادة: {mat}\nوفي التعليق اكتبي عنوان الكتاب فقط")

async def ask_add_img(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    i = int(query.data.split(":", 1)[1])
    mat = MATERIALS[i]
    if not await is_admin(context, query.message.chat.id, query.from_user.id, query.message.chat.type):
        await query.message.reply_text("هذا الأمر للمشرفات فقط.")
        return
    context.user_data["waiting_mat"] = mat
    context.user_data["waiting_type"] = "img"
    context.user_data["waiting_chat"] = query.message.chat.id
    await query.message.reply_text(f"ابعتي الصورة الآن لمادة: {mat}\nوفي التعليق اكتبي عنوان البطاقة فقط")

async def receive_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(context, update.effective_chat.id, update.effective_user.id, update.effective_chat.type):
        return
    mat = context.user_data.get("waiting_mat")
    typ = context.user_data.get("waiting_type")
    chat_id = context.user_data.get("waiting_chat", update.effective_chat.id)
    if not mat:
        return
    books = get_books(chat_id)
    if update.message.document and typ == "book":
        title = (update.message.caption or "").strip()
        if not title:
            await update.message.reply_text("اكتبي في التعليق عنوان الكتاب")
            return
        books.setdefault(mat, {})[title] = update.message.document.file_id
        save_all(all_books)
        context.user_data["waiting_mat"] = None
        await update.message.reply_text(f"تمت الإضافة ✅\n📚 {mat}\n📖 {title}\n\nاكتبي /maktaba باش تشوفيها - راح تبان في الرمادية والملونة تاع نفس المجموعة")
    elif update.message.photo and typ == "img":
        title = (update.message.caption or "").strip()
        if not title:
            await update.message.reply_text("اكتبي في التعليق عنوان البطاقة")
            return
        file_id = update.message.photo[-1].file_id
        books.setdefault(mat, {})[title] = file_id
        save_all(all_books)
        context.user_data["waiting_mat"] = None
        await update.message.reply_text(f"تمت إضافة البطاقة ✅\n📚 {mat}\n🖼 {title}\n\nاكتبي /maktaba باش تشوفيها")

if __name__ == "__main__":
    print("Starting bot...", flush=True)
    try:
        threading.Thread(target=run_flask, daemon=True).start()
        app = ApplicationBuilder().token(TOKEN).build()
        app.add_handler(CommandHandler("maktaba", maktaba))
        app.add_handler(CallbackQueryHandler(show_help, pattern="^help$"))
        app.add_handler(CallbackQueryHandler(back_main, pattern="^back_main$"))
        app.add_handler(CallbackQueryHandler(show_normal, pattern="^show_normal$"))
        app.add_handler(CallbackQueryHandler(show_mat, pattern="^m:"))
        app.add_handler(CallbackQueryHandler(back_home, pattern="^home$"))
        app.add_handler(CallbackQueryHandler(send_book, pattern="^b:"))
        app.add_handler(CallbackQueryHandler(ask_add_book, pattern="^ab:"))
        app.add_handler(CallbackQueryHandler(ask_add_img, pattern="^ai:"))
        app.add_handler(MessageHandler(filters.Document.ALL | filters.PHOTO, receive_file))
        print("Handlers added", flush=True)
        app.run_polling()
    except Exception as e:
        print(f"ERROR: {e}", flush=True)
        traceback.print_exc()
