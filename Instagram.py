# -*- coding: utf-8 -*-
"""
𝐃𝐄𝐕 𝐏𝐎𝐖𝐄𝐑 𝐁𝐎𝐓 𝟐.𝟎 💎
Ultra-High Performance Instagram Telegram Bot
Features: Slide Reply, High-Speed Raid, ID Rotation, Dynamic Threads
"""

import os
import time
import json
import asyncio
import logging
import random
from pathlib import Path
from typing import Dict, Any
from itertools import count
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler, filters, 
    ContextTypes, ConversationHandler
)
from playwright.async_api import async_playwright

# --- LOGGING ---
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# ⚠️ APNA TELEGRAM BOT TOKEN YAHAN DAAL ⚠️
BOT_TOKEN = "8256576860:AAGz4v1NBlftdY5n-7s2wrlDhuPKvA1-J9g" 

USERS_DIR = Path("users")
USERS_DIR.mkdir(exist_ok=True)

# States for Conversations
LOGIN_SESSION_ID = 1
ATTACK_CHAT, ATTACK_MESSAGE = 2, 3
SLIDE_CHAT, SLIDE_MESSAGE = 4, 5

# Global Managers
active_tasks: Dict[int, Dict[str, Any]] = {}
stop_flags: Dict[int, asyncio.Event] = {}
pid_counter = count(1000)

MENU_TEXT = """
𝐃𝐄𝐕 𝐏𝐎𝐖𝐄𝐑 𝐁𝐎𝐓 𝟐.𝟎 💎
👤 (@𝐠𝐨𝐝_𝐨𝐥𝐝𝐬)

🔑 /login — 𝐀𝐝𝐝 𝐚 𝐧𝐞𝐰 𝐬𝐞𝐬𝐬𝐢𝐨𝐧 𝐝𝐢𝐫𝐞𝐜𝐭𝐥𝐲
🚀 /attack — 𝐒𝐭𝐚𝐫𝐭 𝐚 𝐡𝐢𝐠𝐡-𝐬𝐩𝐞𝐞𝐝 𝐦𝐞𝐬𝐬𝐚𝐠𝐞 𝐫𝐚𝐢𝐝
🛝 /slide — 𝐒𝐭𝐚𝐫𝐭 𝐚 𝐬𝐥𝐢𝐝𝐞 𝐫𝐞𝐩𝐥𝐲 𝐚𝐭𝐭𝐚𝐜𝐤
📊 /task — 𝐂𝐡𝐞𝐜𝐤 𝐚𝐜𝐭𝐢𝐯𝐞 𝐫𝐚𝐢𝐝 𝐩𝐫𝐨𝐠𝐫𝐞𝐬𝐬
👥 /viewmyac — 𝐌𝐚𝐧𝐚𝐠𝐞 𝐲𝐨𝐮𝐫 𝐥𝐨𝐠𝐠𝐞𝐝-𝐢𝐧 𝐚𝐜𝐜𝐨𝐮𝐧𝐭𝐬
⚙️ /viewpref — 𝐕𝐢𝐞𝐰 𝐲𝐨𝐮𝐫 𝐫𝐚𝐢𝐝 𝐩𝐫𝐞𝐟𝐞𝐫𝐞𝐧𝐜𝐞𝐬
⏱️ /switch <mins> — 𝐒𝐞𝐭 𝐬𝐰𝐢𝐭𝐜𝐡 𝐢𝐧𝐭𝐞𝐫𝐯𝐚𝐥
🔢 /threads <num> — 𝐒𝐞𝐭 𝐧𝐮𝐦𝐛𝐞𝐫 𝐨𝐟 𝐭𝐡𝐫𝐞𝐚𝐝𝐬
🚪 /logout <name> — 𝐋𝐨𝐠𝐨𝐮𝐭 𝐚𝐧𝐝 𝐫𝐞𝐦𝐨𝐯𝐞 𝐚𝐜𝐜𝐨𝐮𝐧𝐭
🛑 /stop <pid> — 𝐊𝐢𝐥𝐥 𝐚𝐜𝐭𝐢𝐯𝐞 𝐫𝐚𝐢𝐝 𝐢𝐧𝐬𝐭𝐚𝐧𝐭𝐥𝐲
🧹 /flush — 𝐒𝐭𝐨𝐩 𝐚𝐥𝐥 𝐭𝐚𝐬𝐤𝐬 𝐠𝐥𝐨𝐛𝐚𝐥𝐥𝐲
❓ /help — 𝐒𝐡𝐨𝐰 𝐭𝐡𝐢𝐬 𝐠𝐮𝐢𝐝𝐞
"""

# --- USER DATA MANAGER ---
class UserData:
    def __init__(self, user_id: int):
        self.user_id = user_id
        self.user_dir = USERS_DIR / str(user_id)
        self.user_dir.mkdir(exist_ok=True)
        self.accounts_file = self.user_dir / "accounts.json"
        self.prefs_file = self.user_dir / "preferences.json"
        
        self.accounts = self._load_json(self.accounts_file, {})
        self.prefs = self._load_json(self.prefs_file, {
            "switch_interval": 120, # Minutes for ID Rotation
            "threads": 5 # Parallel Browsers
        })

    def _load_json(self, path: Path, default: Any) -> Any:
        if path.exists():
            try:
                with open(path, 'r') as f: return json.load(f)
            except: pass
        return default

    def _save_json(self, path: Path, data: Any):
        with open(path, 'w') as f: json.dump(data, f, indent=4)

    def save_account(self, name: str, sessionid: str):
        self.accounts[name] = sessionid
        self._save_json(self.accounts_file, self.accounts)

    def remove_account(self, name: str) -> bool:
        if name in self.accounts:
            del self.accounts[name]
            self._save_json(self.accounts_file, self.accounts)
            return True
        return False

    def update_pref(self, key: str, value: Any):
        self.prefs[key] = value
        self._save_json(self.prefs_file, self.prefs)

# --- ENGINE (PLAYWRIGHT) ---
async def run_raid_engine(pid: int, session_list: list, thread_id: str, message: str, stop_event: asyncio.Event, mode: str, rotation_mins: int):
    idx = 0
    start_time = time.time()
    rotation_seconds = rotation_mins * 60
    
    while not stop_event.is_set():
        if not session_list:
            break
        current_session = session_list[idx % len(session_list)]
        logger.info(f"[PID {pid}] Starting {mode} with session idx {idx % len(session_list)}")
        
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True, args=['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage'])
                context = await browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0.0.0 Safari/537.36")
                await context.add_cookies([{"name": "sessionid", "value": current_session, "domain": ".instagram.com", "path": "/", "secure": True}])
                
                page = await context.new_page()
                await page.route("**/*.{png,jpg,jpeg,gif,webp,svg,mp4}", lambda route: route.abort()) 
                
                await page.goto(f"https://www.instagram.com/direct/t/{thread_id}/", wait_until="domcontentloaded", timeout=60000)
                msg_input = page.locator('div[contenteditable="true"][role="textbox"]').first
                await msg_input.wait_for(state="visible", timeout=30000)
                
                while not stop_event.is_set():
                    if (time.time() - start_time) > rotation_seconds:
                        idx += 1
                        start_time = time.time()
                        break # Break loop to rotate ID
                    
                    try:
                        if mode == "slide":
                            last_msg = page.locator('div[role="row"]').last
                            await last_msg.hover(timeout=3000)
                            await page.wait_for_timeout(300)
                            reply_btn = page.locator('svg[aria-label="Reply"], svg[aria-label="Svara"]').first
                            if await reply_btn.is_visible(): await reply_btn.click(timeout=3000)
                            
                            await msg_input.fill(message)
                            await page.keyboard.press("Enter")
                            await asyncio.sleep(random.uniform(3.5, 6.0)) 
                            
                        elif mode == "attack":
                            await msg_input.fill(message)
                            await page.keyboard.press("Enter")
                            await asyncio.sleep(random.uniform(1.5, 3.5)) 
                            
                    except Exception as e:
                        await page.reload()
                        await asyncio.sleep(5)
                        
                await browser.close()
        except Exception as e:
            logger.error(f"[PID {pid}] Crash: {e}")
            await asyncio.sleep(15)
            idx += 1 

    if pid in active_tasks: del active_tasks[pid]
    if pid in stop_flags: del stop_flags[pid]

# --- COMMAND HANDLERS ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(MENU_TEXT)

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(MENU_TEXT)

# --- LOGIN & ACCOUNTS ---
async def login_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔑 **SECURE LOGIN**\nSend your Instagram Session ID:", parse_mode="Markdown")
    return LOGIN_SESSION_ID

async def login_save(update: Update, context: ContextTypes.DEFAULT_TYPE):
    session_id = update.message.text.strip()
    ud = UserData(update.effective_user.id)
    acc_name = f"ID_{len(ud.accounts) + 1}_{random.randint(100,999)}"
    ud.save_account(acc_name, session_id)
    await update.message.reply_text(f"✅ Session saved as `{acc_name}`!\nUse /viewmyac to see all.", parse_mode="Markdown")
    return ConversationHandler.END

async def viewmyac(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ud = UserData(update.effective_user.id)
    if not ud.accounts: return await update.message.reply_text("❌ No accounts saved.")
    msg = "👥 **YOUR ACCOUNTS**\n\n"
    for k in ud.accounts.keys(): msg += f"• `{k}`\n"
    await update.message.reply_text(msg, parse_mode="Markdown")

async def logout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args: return await update.message.reply_text("Usage: `/logout <Account_Name>`", parse_mode="Markdown")
    ud = UserData(update.effective_user.id)
    if ud.remove_account(context.args[0]): await update.message.reply_text(f"✅ Removed `{context.args[0]}`", parse_mode="Markdown")
    else: await update.message.reply_text("❌ Account not found.")

# --- PREFERENCES (THREADS & SWITCH) ---
async def viewpref(update: Update, context: ContextTypes.DEFAULT_TYPE):
    ud = UserData(update.effective_user.id)
    msg = f"⚙️ **YOUR PREFERENCES**\n\n🔢 Threads: `{ud.prefs['threads']}`\n⏱️ Rotation: `{ud.prefs['switch_interval']}` mins"
    await update.message.reply_text(msg, parse_mode="Markdown")

async def set_threads(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args or not context.args[0].isdigit(): 
        return await update.message.reply_text("Usage: `/threads <number>`", parse_mode="Markdown")
    ud = UserData(update.effective_user.id)
    ud.update_pref("threads", int(context.args[0]))
    await update.message.reply_text(f"✅ Threads set to `{context.args[0]}` (Parallel Browsers)", parse_mode="Markdown")

async def set_switch(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args or not context.args[0].isdigit(): 
        return await update.message.reply_text("Usage: `/switch <minutes>`", parse_mode="Markdown")
    ud = UserData(update.effective_user.id)
    ud.update_pref("switch_interval", int(context.args[0]))
    await update.message.reply_text(f"✅ ID Rotation set to `{context.args[0]}` mins", parse_mode="Markdown")

# --- RAIDS (ATTACK & SLIDE) ---
async def launch_raid(update: Update, context: ContextTypes.DEFAULT_TYPE, mode: str):
    user_id = update.effective_user.id
    ud = UserData(user_id)
    msg_text = update.message.text
    thread_id = context.user_data['target_thread']
    
    sessions = list(ud.accounts.values())
    if not sessions:
        await update.message.reply_text("❌ No active sessions! Use /login.")
        return ConversationHandler.END

    # DYNAMIC THREAD CREATION (Based on user preference)
    threads_count = ud.prefs.get("threads", 5) 
    
    pids_launched = []
    for _ in range(threads_count):
        pid = next(pid_counter)
        stop_flags[pid] = asyncio.Event()
        active_tasks[pid] = {"user_id": user_id, "type": mode, "target": thread_id, "msg": msg_text[:15]+"..."}
        
        # Shuffle sessions so all threads don't start with the same ID
        thread_sessions = sessions.copy()
        random.shuffle(thread_sessions) 
        
        asyncio.create_task(run_raid_engine(pid, thread_sessions, thread_id, msg_text, stop_flags[pid], mode, ud.prefs["switch_interval"]))
        pids_launched.append(str(pid))

    await update.message.reply_text(
        f"🚀 **{mode.upper()} DEPLOYED!**\n\n"
        f"📋 PIDs: `{', '.join(pids_launched)}`\n"
        f"🎯 Target: `{thread_id}`\n"
        f"🔢 Threads: `{threads_count}` parallel browsers\n"
        f"⏱️ Rotation: Every `{ud.prefs['switch_interval']}` mins\n\n"
        f"Type `/stop <pid>` to stop a specific thread or `/flush` to kill all.", 
        parse_mode="Markdown"
    )
    return ConversationHandler.END

# Normal Attack Flow
async def attack_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🎯 **FAST RAiD SETUP**\nEnter Target Thread ID:")
    return ATTACK_CHAT

async def attack_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['target_thread'] = update.message.text.strip()
    await update.message.reply_text("📝 Enter your Spam Message:")
    return ATTACK_MESSAGE

async def attack_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await launch_raid(update, context, "attack")

# Slide Reply Flow
async def slide_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🛝 **SLIDE REPLY SETUP**\nEnter Target Thread ID:")
    return SLIDE_CHAT

async def slide_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['target_thread'] = update.message.text.strip()
    await update.message.reply_text("📝 Enter your Slide Message:")
    return SLIDE_MESSAGE

async def slide_execute(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await launch_raid(update, context, "slide")

# --- TASK MANAGEMENT ---
async def view_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    tasks = {p: t for p, t in active_tasks.items() if t["user_id"] == user_id}
    if not tasks: return await update.message.reply_text("📋 No active tasks.")
    msg = "📊 **ACTIVE RAIDS**\n\n"
    for p, t in tasks.items(): msg += f"• PID: `{p}` | Mode: `{t['type']}` | Target: `{t['target']}`\n"
    await update.message.reply_text(msg, parse_mode="Markdown")

async def stop_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args: return await update.message.reply_text("Usage: `/stop <pid>`", parse_mode="Markdown")
    try:
        pid = int(context.args[0])
        if pid in stop_flags and active_tasks.get(pid, {}).get("user_id") == update.effective_user.id:
            stop_flags[pid].set()
            await update.message.reply_text(f"🛑 Kill signal sent to PID `{pid}`", parse_mode="Markdown")
        else: await update.message.reply_text("❌ Task not found.")
    except: await update.message.reply_text("❌ Invalid PID.")

async def flush_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    stopped = 0
    for pid, task in list(active_tasks.items()):
        if task["user_id"] == user_id:
            stop_flags[pid].set()
            stopped += 1
    await update.message.reply_text(f"🧹 **FLUSHED**\nSent kill signal to `{stopped}` tasks.", parse_mode="Markdown")

def main():
    app = Application.builder().token(BOT_TOKEN).build()

    # Handlers
    app.add_handler(CommandHandler(["start", "help"], start))
    app.add_handler(CommandHandler("viewmyac", viewmyac))
    app.add_handler(CommandHandler("viewpref", viewpref))
    app.add_handler(CommandHandler("threads", set_threads))
    app.add_handler(CommandHandler("switch", set_switch))
    app.add_handler(CommandHandler("logout", logout))
    app.add_handler(CommandHandler("task", view_tasks))
    app.add_handler(CommandHandler("stop", stop_task))
    app.add_handler(CommandHandler("flush", flush_tasks))

    # Login Convo
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("login", login_start)],
        states={LOGIN_SESSION_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, login_save)]},
        fallbacks=[]
    ))

    # Attack Convo
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("attack", attack_start)],
        states={
            ATTACK_CHAT: [MessageHandler(filters.TEXT & ~filters.COMMAND, attack_chat)],
            ATTACK_MESSAGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, attack_execute)],
        },
        fallbacks=[CommandHandler("stop", stop_task)]
    ))

    # Slide Convo
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("slide", slide_start)],
        states={
            SLIDE_CHAT: [MessageHandler(filters.TEXT & ~filters.COMMAND, slide_chat)],
            SLIDE_MESSAGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, slide_execute)],
        },
        fallbacks=[CommandHandler("stop", stop_task)]
    ))

    print("🚀 DEV POWER BOT 2.0 is Live on Telegram!")
    app.run_polling()

if __name__ == "__main__":
    main()
