
import telebot
from telebot import types
import json
import os

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = 8055937008

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN missing!")

bot = telebot.TeleBot(BOT_TOKEN)

DATA_FILE = "zmx_data.json"

DEFAULT_DATA = {
    "channels": ["@ZMX_1M_FF", "@azimhackeryt"],
    "links": {}
}

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {
        "channels": DEFAULT_DATA["channels"].copy(),
        "links": {}
    }

data = load_data()
pending = {}

def save_data():
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

def is_admin(uid):
    return uid == ADMIN_ID and ADMIN_ID != 0

def join_keyboard():
    kb = types.InlineKeyboardMarkup()
    for i, channel in enumerate(data["channels"], 1):
        kb.add(types.InlineKeyboardButton(
            f"JOIN CHANNEL {i}",
            url="https://t.me/" + channel.replace("@", "")
        ))
    kb.add(types.InlineKeyboardButton(
        "✅ VERIFY", callback_data="verify"
    ))
    return kb

@bot.message_handler(commands=["myid"])
def myid(message):
    bot.reply_to(message, f"Your Telegram ID: {message.from_user.id}")

@bot.message_handler(commands=["start"])
def start(message):
    args = message.text.split(maxsplit=1)
    code = args[1] if len(args) > 1 else ""

    if code not in data["links"]:
        bot.reply_to(message, "Welcome to ZMX Official Bot! ❤️\n\nPlease open a valid download link.")
        return

    pending[message.from_user.id] = code
    bot.send_message(
        message.chat.id,
        "❤️ Welcome!\n\nJoin both channels and press VERIFY.",
        reply_markup=join_keyboard()
    )

@bot.callback_query_handler(func=lambda call: call.data == "verify")
def verify(call):
    uid = call.from_user.id
    code = pending.get(uid)

    if not code or code not in data["links"]:
        bot.answer_callback_query(call.id, "Open your download link again!", show_alert=True)
        return

    try:
        for channel in data["channels"]:
            member = bot.get_chat_member(channel, uid)
            joined = (
                member.status in ["creator", "administrator", "member"]
                or (member.status == "restricted" and member.is_member)
            )
            if not joined:
                bot.answer_callback_query(call.id, "Join both channels first!", show_alert=True)
                return

        title, url = data["links"][code]
        bot.answer_callback_query(call.id, "Verification successful!")
        bot.send_message(
            call.message.chat.id,
            f"🎉 Verification Successful!\n\n📦 {title}\n\n⬇️ Download Link:\n{url}"
        )
        pending.pop(uid, None)

    except Exception:
        bot.answer_callback_query(call.id, "Could not verify. Try again.", show_alert=True)

@bot.message_handler(commands=["admin"])
def admin(message):
    if not is_admin(message.from_user.id):
        return
    bot.reply_to(
        message,
        "👑 ZMX ADMIN PANEL\n\n"
        "/listlinks - Show links\n"
        "/addlink code|Title|URL - Add link\n"
        "/editlink code|Title|URL - Edit link\n"
        "/dellink code - Delete link\n"
        "/setchannels @channel1 @channel2 - Change channels"
    )

@bot.message_handler(commands=["addlink", "editlink"])
def manage_link(message):
    if not is_admin(message.from_user.id):
        return
    try:
        _, content = message.text.split(maxsplit=1)
        code, title, url = content.split("|", 2)
        if not code.replace("_", "").isalnum():
            raise ValueError()
        if not url.startswith(("https://", "http://")):
            raise ValueError()
        data["links"][code] = [title, url]
        save_data()
        bot.reply_to(message, f"✅ Saved: {title}")
    except Exception:
        bot.reply_to(message, "Format:\n/addlink ffnormal|FF Normal|https://example.com")

@bot.message_handler(commands=["dellink"])
def delete_link(message):
    if not is_admin(message.from_user.id):
        return
    try:
        code = message.text.split(maxsplit=1)[1]
        if code in data["links"]:
            del data["links"][code]
            save_data()
            bot.reply_to(message, "✅ Link deleted!")
        else:
            bot.reply_to(message, "Link not found!")
    except Exception:
        bot.reply_to(message, "Use: /dellink ffnormal")

@bot.message_handler(commands=["setchannels"])
def set_channels(message):
    if not is_admin(message.from_user.id):
        return
    try:
        channels = message.text.split()[1:]
        if len(channels) != 2 or not all(c.startswith("@") for c in channels):
            raise ValueError()
        data["channels"] = channels
        save_data()
        bot.reply_to(message, "✅ Channels updated!")
    except Exception:
        bot.reply_to(message, "Use: /setchannels @channel1 @channel2")

@bot.message_handler(commands=["listlinks"])
def list_links(message):
    if not is_admin(message.from_user.id):
        return
    if not data["links"]:
        bot.reply_to(message, "No links added yet.")
        return
    username = bot.get_me().username
    result = "📦 YOUR DOWNLOAD LINKS\n\n"
    for code, item in data["links"].items():
        result += f"Name: {item[0]}\nCode: {code}\nBot Link: https://t.me/{username}?start={code}\n\n"
    bot.reply_to(message, result)

print("ZMX BOT IS RUNNING!")
bot.infinity_polling()

