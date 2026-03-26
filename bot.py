import os, asyncio, time, psutil
from pyrogram import Client, filters, idle, raw
from pyrogram.types import BotCommand, InlineKeyboardMarkup, InlineKeyboardButton
from motor.motor_asyncio import AsyncIOMotorClient
from aiohttp import web

# --- CONFIG ---
API_ID = int(os.environ.get("API_ID", 0))
API_HASH = os.environ.get("API_HASH", "")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
MONGO_URL = os.environ.get("MONGO_URL", "")
ADMINS = [int(x) for x in os.environ.get("ADMINS", "").split()]
PORT = int(os.environ.get("PORT", "10000"))

app = Client("FlixoraStickerBot", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN)

# --- DB SETUP ---
db = AsyncIOMotorClient(MONGO_URL)["FlixoraStickers"]
users_col = db["users"]
packs_col = db["packs"]

# State Management
USER_STATE = {}

# --- RENDER WEB SERVER ---
async def handle(request): return web.Response(text="Flixora Sticker Engine is Online!")
async def start_web_server():
    server = web.Application(); server.add_routes([web.get('/', handle)])
    runner = web.AppRunner(server); await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", PORT).start()

# --- START COMMAND ---
@app.on_message(filters.command("start") & filters.private)
async def start(c, m):
    welcome = f"""✨ **Hello! I'm Flixora Sticker Master** ✨
    
I can create sticker sets and emoji packs from pictures.

🎨 **USE THESE COMMANDS:**

🔹 **Emoji**
/newemojipack — Create emoji set

🔹 **Stickers & Masks**
/newpack – Static PNG/WEBP set
/newvideo – WEBM video set
/newanimated – TGS animated set
/newmasks – Mask set

🔹 **Edit Packs**
/addsticker – Add to existing set
/delsticker – Remove from set
/setpackicon – Set pack icon
/delpack – Delete a set

🔹 **Stats**
/stats – Sticker usage details
/top – Trending stickers

/cancel – Stop current operation
━━━━━━━━━━━━━━━━━
Powered by **Flixora Ecosystem**"""
    await m.reply_text(welcome)

# --- CANCEL OPERATION ---
@app.on_message(filters.command("cancel") & filters.private)
async def cancel(c, m):
    USER_STATE.pop(m.from_user.id, None)
    await m.reply_text("❌ **Operation cancelled.**")

# --- NEW PACK LOGIC (Template) ---
@app.on_message(filters.command(["newpack", "newemojipack", "newvideo", "newanimated"]) & filters.private)
async def init_new_pack(c, m):
    cmd = m.command[0]
    USER_STATE[m.from_user.id] = {"cmd": cmd, "step": "TITLE"}
    await m.reply_text(f"🚀 **Starting {cmd}...**\n\n**Step 1:** Please send a **Title** for your pack.")

# --- INPUT HANDLER (Multi-Step Logic) ---
@app.on_message(filters.text & filters.private & ~filters.command(["start", "cancel"]))
async def handle_inputs(c, m):
    uid = m.from_user.id
    if uid not in USER_STATE: return

    state = USER_STATE[uid]
    
    if state["step"] == "TITLE":
        USER_STATE[uid]["title"] = m.text
        USER_STATE[uid]["step"] = "SHORTNAME"
        await m.reply_text("🔗 **Step 2:** Now send a **Short Name** for the pack URL (Letters only).")
    
    elif state["step"] == "SHORTNAME":
        USER_STATE[uid]["name"] = m.text
        USER_STATE[uid]["step"] = "STICKER"
        await m.reply_text("🖼 **Step 3:** Almost done! Send the **Sticker/Image/Emoji** you want to add first.")

# --- ID & SYSTEM (Extra Features) ---
@app.on_message(filters.command("id"))
async def get_id(c, m):
    target = m.reply_to_message if m.reply_to_message else m
    text = f"🔷 **ID DETAILS**\n"
    text += f"👤 User: `{target.from_user.id}`\n"
    text += f"📌 Chat: `{m.chat.id}`\n"
    if target.sticker:
        text += f"🆔 Unique ID: `{target.sticker.file_unique_id}`"
    await m.reply_text(text)

@app.on_message(filters.command("system"))
async def sys_stats(c, m):
    ram = psutil.virtual_memory().percent
    cpu = psutil.cpu_percent()
    await m.reply_text(f"🖥 **SERVER STATUS**\n\nCPU: `{cpu}%` \nRAM: `{ram}%` \nStatus: `Stable ✅`")

# --- STARTUP ---
async def main():
    await start_web_server()
    await app.start()
    await app.set_bot_commands([
        BotCommand("start", "Help & Menu"),
        BotCommand("newpack", "New Static Pack"),
        BotCommand("newemojipack", "New Emoji Pack"),
        BotCommand("newvideo", "New Video Pack"),
        BotCommand("addsticker", "Add Sticker to Pack"),
        BotCommand("id", "Get IDs"),
        BotCommand("system", "Server Stats"),
        BotCommand("cancel", "Cancel Operation")
    ])
    print("Flixora @Stickers Clone is Live!")
    await idle()

if __name__ == "__main__":
    app.run(main())