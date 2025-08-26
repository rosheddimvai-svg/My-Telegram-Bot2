# --- প্রয়োজনীয় লাইব্রেরি ---
from flask import Flask
from threading import Thread
import logging
import asyncio

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, MenuButtonWebApp, WebAppInfo
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from telegram.error import Forbidden

# --- লগিং সেটআপ ---
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# --- আপনার দেওয়া তথ্য ---
BOT_TOKEN = "8465301969:AAEbRo0YQmjyiuqWNtdbq7tWgtoj-WSRAqc"
MINI_APP_URL = "https://your-mini-app-url.com"  # <--- এখানে আপনার মিনি অ্যাপের আসল URL দিন

CHANNEL_1_ID = -1002997475093
CHANNEL_1_LINK = "https://t.me/bot4564894854"
CHANNEL_2_ID = -1003012501049
CHANNEL_2_LINK = "https://t.me/jdjsjsjsjsjsjkkjk"
ADMIN_CHANNEL_ID = -1002323042564
ADMIN_USER_IDS = [12345678, 87654321] # <--- এখানে আপনার এবং অন্য অ্যাডমিনদের টেলিগ্রাম আইডি দিন

# --- ডাটাবেস (বাস্তবে ভালো ডাটাবেস ব্যবহার করতে হবে) ---
# key হলো user_id, value হলো তার স্ট্যাটাস ('pending', 'approved')
user_database = {}

# --- ওয়েব সার্ভার (বটকে জাগিয়ে রাখার জন্য) ---
app = Flask('')

@app.route('/')
def home():
    return "Bot is alive and running!"

def run_web_server():
    app.run(host='0.0.0.0', port=8080)

def start_web_server_thread():
    server_thread = Thread(target=run_web_server)
    server_thread.start()

# --- বটের মূল ফাংশনসমূহ ---

# /start কমান্ড
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    user_id = user.id

    # প্রত্যেক ব্যবহারকারীকে ডাটাবেসে যোগ করা হচ্ছে
    if user_id not in user_database:
        user_database[user_id] = "pending"

    # যদি ব্যবহারকারী আগে থেকেই অনুমোদিত থাকে
    if user_database.get(user_id) == "approved":
        await update.message.reply_text("🎉 অভিনন্দন! আপনার অ্যাকাউন্ট অনুমোদিত। আপনি এখন মিনি অ্যাপ ব্যবহার করতে পারবেন।")
        return

    # নতুন ব্যবহারকারীদের জন্য চ্যানেল জয়েন করার বার্তা
    keyboard = [
        [InlineKeyboardButton("🔗 Channel 1", url=CHANNEL_1_LINK)],
        [InlineKeyboardButton("🔗 Channel 2", url=CHANNEL_2_LINK)],
        [InlineKeyboardButton("✅ আমি জয়েন করেছি (Check)", callback_data="check_join")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "👋 স্বাগতম! আমাদের মিনি অ্যাপ ব্যবহার করতে নিচের চ্যানেলগুলোতে জয়েন করুন এবং 'আমি জয়েন করেছি' বাটনে ক্লিক করুন।",
        reply_markup=reply_markup
    )
    # মিনি অ্যাপ বাটন মুছে দেওয়া হচ্ছে
    await context.bot.set_chat_menu_button(chat_id=user_id, menu_button=None)

# চ্যানেল জয়েন চেক করার বাটন
async def check_join_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    try:
        member1 = await context.bot.get_chat_member(chat_id=CHANNEL_1_ID, user_id=user_id)
        member2 = await context.bot.get_chat_member(chat_id=CHANNEL_2_ID, user_id=user_id)
        if member1.status in ['member', 'administrator', 'creator'] and member2.status in ['member', 'administrator', 'creator']:
            await query.edit_message_text(text="ধন্যবাদ! ✅\n\nএখন আপনার ইউজার আইডি (UID) পাঠান। দয়া করে শুধুমাত্র সংখ্যা ব্যবহার করুন।")
        else:
            await query.edit_message_text(text="❌ দুঃখিত, আপনাকে অবশ্যই দুটি চ্যানেলেই জয়েন করতে হবে।")
    except Exception as e:
        await query.edit_message_text(text="কিছু একটা সমস্যা হয়েছে। অনুগ্রহ করে আবার চেষ্টা করুন।")

# UID গ্রহণ করার ফাংশন
async def receive_uid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    uid_text = update.message.text
    if not uid_text.isdigit():
        await update.message.reply_text("❌ ভুল ইনপুট। দয়া করে শুধুমাত্র সংখ্যা ব্যবহার করে আপনার UID পাঠান।")
        return

    keyboard = [[
        InlineKeyboardButton("✅ Approve", callback_data=f"approve_{user.id}"),
        InlineKeyboardButton("❌ Remove", callback_data=f"remove_{user.id}")
    ]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    admin_message = (f"🔥 নতুন আবেদন!\n\n"
                     f"👤 ব্যবহারকারী: {user.full_name}\n"
                     f"🆔 টেলিগ্রাম আইডি: `{user.id}`\n"
                     f"📝 পাঠানো UID: `{uid_text}`")
    try:
        await context.bot.send_message(chat_id=ADMIN_CHANNEL_ID, text=admin_message, parse_mode='Markdown', reply_markup=reply_markup)
        await update.message.reply_text("✅ আপনার আবেদনটি অ্যাডমিনের কাছে পাঠানো হয়েছে। অনুমোদনের জন্য অপেক্ষা করুন।")
    except Exception as e:
        await update.message.reply_text("দুঃখিত, অ্যাডমিনের কাছে আপনার আবেদন পাঠানো সম্ভব হয়নি।")

# অ্যাডমিন চ্যানেলের বাটন হ্যান্ডেল করার ফাংশন
async def admin_button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    action, user_id_str = query.data.split('_')
    user_id = int(user_id_str)
    original_message_text = query.message.text
    
    if action == "approve":
        user_database[user_id] = "approved"
        await query.edit_message_text(text=f"{original_message_text}\n\n--- [✅ অনুমোদিত] ---", parse_mode='Markdown')
        try:
            # ব্যবহারকারীর জন্য মিনি অ্যাপ বাটন সেট করা হচ্ছে
            menu_button = MenuButtonWebApp(text="Open Mini App", web_app=WebAppInfo(url=MINI_APP_URL))
            await context.bot.set_chat_menu_button(chat_id=user_id, menu_button=menu_button)
            await context.bot.send_message(chat_id=user_id, text="হ্যাঁ আপনি পারমিশন পেয়েছেন আপনি এবার এটি ব্যবহার করতে পারবেন")
        except Exception as e:
            logging.error(f"Failed to set menu button for {user_id}: {e}")
            
    elif action == "remove":
        user_database[user_id] = "pending"
        await query.edit_message_text(text=f"{original_message_text}\n\n--- [❌ বাতিল করা হয়েছে] ---", parse_mode='Markdown')
        try:
            # ব্যবহারকারীর মিনি অ্যাপ বাটন মুছে দেওয়া হচ্ছে
            await context.bot.set_chat_menu_button(chat_id=user_id, menu_button=None)
            await context.bot.send_message(chat_id=user_id, text="দুঃখিত, আপনার মিনি অ্যাপ ব্যবহারের অনুমতি বাতিল করা হয়েছে।")
        except Exception as e:
            logging.error(f"Failed to remove menu button for {user_id}: {e}")

# --- নতুন অ্যাডমিন কমান্ড ---

# ব্যবহারকারীর অনুমতি বাতিল করার কমান্ড
async def remove_access(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_USER_IDS:
        await update.message.reply_text("❌ এই কমান্ডটি শুধুমাত্র অ্যাডমিনদের জন্য।")
        return
    try:
        user_id_to_remove = int(context.args[0])
        user_database[user_id_to_remove] = "pending"
        await context.bot.set_chat_menu_button(chat_id=user_id_to_remove, menu_button=None)
        await update.message.reply_text(f"✅ ব্যবহারকারী `{user_id_to_remove}`-এর অনুমতি সফলভাবে বাতিল করা হয়েছে।")
        await context.bot.send_message(chat_id=user_id_to_remove, text="দুঃখিত, আপনার মিনি অ্যাপ ব্যবহারের অনুমতি বাতিল করা হয়েছে।")
    except (IndexError, ValueError):
        await update.message.reply_text("ব্যবহারের নিয়ম: /remove_access <user_id>")

# ব্রডকাস্ট মেসেজ পাঠানোর কমান্ড
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMIN_USER_IDS:
        await update.message.reply_text("❌ এই কমান্ডটি শুধুমাত্র অ্যাডমিনদের জন্য।")
        return
    
    message_to_broadcast = " ".join(context.args)
    if not message_to_broadcast:
        await update.message.reply_text("ব্যবহারের নিয়ম: /broadcast <আপনার মেসেজ>")
        return

    successful_sends = 0
    failed_sends = 0
    for user_id in user_database.keys():
        try:
            await context.bot.send_message(chat_id=user_id, text=message_to_broadcast)
            successful_sends += 1
            await asyncio.sleep(0.1) # টেলিগ্রামের লিমিট এড়ানোর জন্য
        except Forbidden:
            failed_sends += 1 # ব্যবহারকারী বট ব্লক করেছে
        except Exception as e:
            failed_sends += 1
            logging.error(f"Failed to send broadcast to {user_id}: {e}")
            
    await update.message.reply_text(f"📢 ব্রডকাস্ট সম্পন্ন!\n✅ সফলভাবে পাঠানো হয়েছে: {successful_sends} জনকে।\n❌ পাঠাতে ব্যর্থ: {failed_sends} জন।")

# --- মূল ফাংশন ---
if __name__ == '__main__':
    start_web_server_thread()
    application = Application.builder().token(BOT_TOKEN).build()
    
    # হ্যান্ডলার যোগ করা
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("remove_access", remove_access))
    application.add_handler(CommandHandler("broadcast", broadcast))
    application.add_handler(CallbackQueryHandler(check_join_callback, pattern="^check_join$"))
    application.add_handler(CallbackQueryHandler(admin_button_callback, pattern="^(approve_|remove_)"))
    application.add_handler(MessageHandler(filters.TEXT & filters.Regex(r'^\d+$') & ~filters.COMMAND, receive_uid))
    
    print("Bot is running with advanced features...")
    application.run_polling()