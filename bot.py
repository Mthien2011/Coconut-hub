import os
import time
import telebot
from dotenv import load_dotenv
from api import LocketAPI
from auth import Auth

# Load environment variables
load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
if not BOT_TOKEN:
    print("Error: TELEGRAM_BOT_TOKEN not found in .env")
    exit(1)

bot = telebot.TeleBot(BOT_TOKEN)

# Initialize API Global Variables
api = None
auth = None
subscription_ids = [
    "locket_1600_1y",
    "locket_199_1m",
    "locket_199_1m_only",
    "locket_3600_1y",
    "locket_399_1m_only",
]

def init_api():
    global api, auth
    try:
        auth = Auth(os.getenv("EMAIL"), os.getenv("PASSWORD"))
        token = auth.get_token()
        api = LocketAPI(token)
        print("API Initialized successfully")
        return True
    except Exception as e:
        print(f"Error initializing API: {e}")
        return False

def refresh_api_token():
    global api, auth
    try:
        print("Refreshing API token...")
        new_token = auth.create_token()
        api = LocketAPI(new_token)
        print("API token refreshed successfully.")
        return True
    except Exception as e:
        print(f"Failed to refresh API token: {e}")
        return False

# Initialize on start
init_api()

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    welcome_text = (
        "🌸 **Chào mừng bạn đến với Locket Gold Bot!** 🧧\n\n"
        "Gửi cho tôi **Username Locket** của bạn để kích hoạt Gold ngay lập tức.\n"
        "Không cần truy cập web, không cần chờ đợi lâu.\n\n"
        "👇 Nhập username Locket vào đây:"
    )
    bot.reply_to(message, welcome_text, parse_mode="Markdown")

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    username = message.text.strip()
    if not username:
        return

    # Notify processing
    processing_msg = bot.reply_to(message, f"⏳ Đang kiểm tra người dùng **{username}**...", parse_mode="Markdown")

    try:
        # Check user
        user_info = None
        try:
            if not api:
                if not init_api():
                    raise Exception("API Init Failed")
            
            user_info = api.getUserByUsername(username)
        except Exception as e:
            if "401" in str(e) or "Unauthenticated" in str(e):
                if refresh_api_token():
                    user_info = api.getUserByUsername(username)
                else:
                    raise e
            else:
                raise e

        # Validate User
        if not user_info or "result" not in user_info:
             bot.edit_message_text(f"❌ Không tìm thấy người dùng **{username}**.", chat_id=message.chat.id, message_id=processing_msg.message_id, parse_mode="Markdown")
             return

        user_data = user_info.get("result", {}).get("data")
        if not user_data:
             bot.edit_message_text(f"❌ Không lấy được dữ liệu người dùng.", chat_id=message.chat.id, message_id=processing_msg.message_id)
             return
             
        uid = user_data.get("uid")
        full_name = f"{user_data.get('first_name', '')} {user_data.get('last_name', '')}".strip()
        
        # Confirm found & Restoring
        bot.edit_message_text(f"✅ Đã tìm thấy: **{full_name}**\n🚀 Đang kích hoạt Gold...", chat_id=message.chat.id, message_id=processing_msg.message_id, parse_mode="Markdown")
        
        # Restore Purchase
        restore_result = None
        try:
            restore_result = api.restorePurchase(uid)
        except Exception as e:
             if "401" in str(e) or "Unauthenticated" in str(e):
                if refresh_api_token():
                    restore_result = api.restorePurchase(uid)
                else:
                    raise e
             else:
                raise e
        
        # Check Result
        entitlements = restore_result.get("subscriber", {}).get("entitlements", {})
        gold_entitlement = entitlements.get("Gold", {})

        if gold_entitlement.get("product_identifier") in subscription_ids:
             success_text = (
                 f"🎉 **Đã kích hoạt thành công Locket Gold từ máy chủ!**\n\n"
                 f"👤 **User:** {username}\n"
                 f"🆔 **UID:** `{uid}`\n"
                 f"📦 **Gói:** {gold_entitlement.get('product_identifier')}\n"
                 f"📅 **Hết hạn:** {gold_entitlement.get('expires_date')}\n\n"
                 f"🧧 Chúc bạn năm mới an khang thịnh vượng!"
             )
             bot.edit_message_text(success_text, chat_id=message.chat.id, message_id=processing_msg.message_id, parse_mode="Markdown")
        else:
             bot.edit_message_text("⚠️ Kích hoạt không thành công. Không tìm thấy gói Gold hợp lệ.", chat_id=message.chat.id, message_id=processing_msg.message_id)

    except Exception as e:
        error_msg = f"❌ Có lỗi xảy ra: {str(e)}"
        bot.edit_message_text(error_msg, chat_id=message.chat.id, message_id=processing_msg.message_id)
        print(error_msg)

if __name__ == "__main__":
    print("🤖 Bot đang chạy... Nhấn Ctrl+C để dừng.")
    try:
        bot.infinity_polling()
    except Exception as e:
        print(f"Bot stopped: {e}")
