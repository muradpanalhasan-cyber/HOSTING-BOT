import telebot
import subprocess
import os

TOKEN = '9113990463:AAG2vVrjKEGo9sXQHi0gQf_7hSdbXjKthu0'
bot = telebot.TeleBot(TOKEN)

UPLOAD_DIR = 'uploaded_bots'
LOG_DIR = 'bot_logs'
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

USER_DATABASE = {}
REDEEM_CODES = {'FREECOIN': 10}
ADMIN_ID = 8738770777
ADMIN_USERNAME = 'muradffhh'

REFERRAL_REWARD = 50

PLANS = {
    'free': {'name': 'Free Tier', 'bots': 1, 'cost': 0},
    'pro': {'name': 'Pro Tier', 'bots': 2, 'cost': 550},
    'mega': {'name': 'Mega Tier', 'bots': 7, 'cost': 15000},
    'vip': {'name': 'VIP Tier', 'bots': 16, 'cost': 20000}
}

ACTIVE_BOT_PROCESSES = {}

def update_bot_processes():
    for bot_id, proc in list(ACTIVE_BOT_PROCESSES.items()):
        if proc.poll() is not None:
            del ACTIVE_BOT_PROCESSES[bot_id]

def get_server_stats():
    update_bot_processes()
    all_files = [f for f in os.listdir(UPLOAD_DIR) if os.path.isfile(os.path.join(UPLOAD_DIR, f))]
    total_bots = len(all_files)
    running_bots = len(ACTIVE_BOT_PROCESSES)
    offline_bots = total_bots - running_bots
    return total_bots, running_bots, offline_bots

def init_user(chat_id, user):
    if chat_id not in USER_DATABASE:
        USER_DATABASE[chat_id] = {
            'coins': 0,
            'referrals': 0,
            'username': user.username or "None",
            'name': user.first_name or "Unknown",
            'plan': 'free',
            'uploaded_files': [],
            'referred_by': None
        }

def get_main_menu_markup(chat_id):
    user = USER_DATABASE[chat_id]
    current_plan = user['plan']
    bot_count = len(user['uploaded_files'])
    max_bots = PLANS[current_plan]['bots']
    try:
        bot_username = (bot.get_me()).username
    except:
        bot_username = "bot"
    ref_link = f"https://t.me/{bot_username}?start={chat_id}"
    
    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(telebot.types.InlineKeyboardButton(f"📤 Upload Bot ({bot_count}/{max_bots})", callback_data="upload"))
    markup.add(telebot.types.InlineKeyboardButton("🤖 Manage My Bots", callback_data="manage_bots"))
    markup.add(telebot.types.InlineKeyboardButton("🪙 Update bot folder", callback_data="buy_coins"))
    markup.add(telebot.types.InlineKeyboardButton("👤 Profile & Wallet", callback_data="profile"))
    markup.add(telebot.types.InlineKeyboardButton("🎟️ Redeem Code", callback_data="redeem"))
    markup.add(telebot.types.InlineKeyboardButton(f"🎁 Refer & Earn ({REFERRAL_REWARD} Coins)", callback_data="refer"))
    markup.add(telebot.types.InlineKeyboardButton("📞 Contact Admin", url=f"https://t.me/{ADMIN_USERNAME}"))
    return markup

@bot.message_handler(commands=['start'])
def send_welcome(message):
    global REFERRAL_REWARD
    args = message.text.split()
    referrer_id = int(args[1]) if len(args) > 1 and args[1].isdigit() else None
    
    init_user(message.chat.id, message.from_user)
    user = USER_DATABASE[message.chat.id]
    
    if referrer_id and referrer_id in USER_DATABASE and referrer_id != message.chat.id and not user['referred_by']:
        user['referred_by'] = referrer_id
        USER_DATABASE[referrer_id]['coins'] += REFERRAL_REWARD
        try:
            bot.send_message(referrer_id, f"🎉 Someone joined via your link! You earned {REFERRAL_REWARD} coins.")
        except:
            pass

    total, running, offline = get_server_stats()
    server_info_text = (
        f"📊 **Server Status:**\n"
        f"📁 Total Bot Folders: `{total}`\n"
        f"🟢 Running Bots: `{running}`\n"
        f"⚪ Offline Bots: `{offline}`\n"
    )

    markup = get_main_menu_markup(message.chat.id)
    if message.chat.id == ADMIN_ID:
        markup.add(telebot.types.InlineKeyboardButton("👑 Admin Panel", callback_data="admin"))
    
    welcome_msg = f"👋 Welcome!\n\n{server_info_text}\nMain Menu:"
    bot.reply_to(message, welcome_msg, reply_markup=markup, parse_mode="Markdown")

@bot.callback_query_handler(func=lambda call: True)
def callback_query(call):
    global REFERRAL_REWARD
    chat_id = call.message.chat.id
    init_user(chat_id, call.from_user)
    user = USER_DATABASE[chat_id]
    
    if call.data == "main_menu":
        total, running, offline = get_server_stats()
        server_info_text = (
            f"📊 **Server Status:**\n"
            f"📁 Total Bot Folders: `{total}`\n"
            f"🟢 Running Bots: `{running}`\n"
            f"⚪ Offline Bots: `{offline}`\n"
        )
        markup = get_main_menu_markup(chat_id)
        if chat_id == ADMIN_ID:
            markup.add(telebot.types.InlineKeyboardButton("👑 Admin Panel", callback_data="admin"))
        
        main_text = f"👋 Welcome!\n\n{server_info_text}\nMain Menu:"
        bot.edit_message_text(main_text, chat_id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        
    elif call.data == "manage_bots":
        update_bot_processes()
        markup = telebot.types.InlineKeyboardMarkup()
        user_files = user.get('uploaded_files', [])
        
        if not user_files:
            bot.answer_callback_query(call.id, "No bots uploaded yet!", show_alert=True)
            return

        for file_name in user_files:
            file_path = os.path.join(UPLOAD_DIR, file_name)
            if not os.path.exists(file_path):
                continue
            is_running = file_name in ACTIVE_BOT_PROCESSES
            status_emoji = "🟢" if is_running else "⚪"
            
            btn_text = f"{status_emoji} {file_name}"
            markup.add(telebot.types.InlineKeyboardButton(btn_text, callback_data=f"bot_menu_{file_name}"))
            
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back", callback_data="main_menu"))
        bot.edit_message_text("🤖 **Manage Your Uploaded Bots:**", chat_id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")

    elif call.data.startswith("bot_menu_"):
        file_name = call.data.replace("bot_menu_", "")
        update_bot_processes()
        is_running = file_name in ACTIVE_BOT_PROCESSES
        
        markup = telebot.types.InlineKeyboardMarkup()
        if is_running:
            markup.add(telebot.types.InlineKeyboardButton("🔄 Restart Bot", callback_data=f"restart_{file_name}"))
            markup.add(telebot.types.InlineKeyboardButton("⏹️ Stop Bot", callback_data=f"stop_{file_name}"))
        else:
            markup.add(telebot.types.InlineKeyboardButton("▶️ Start Bot", callback_data=f"start_{file_name}"))
            
        markup.add(telebot.types.InlineKeyboardButton("📜 View Logs", callback_data=f"logs_{file_name}"))
        markup.add(telebot.types.InlineKeyboardButton("🗑️ Delete Bot", callback_data=f"delete_{file_name}"))
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back to List", callback_data="manage_bots"))
        
        status_str = "Running 🟢" if is_running else "Offline ⚪"
        bot.edit_message_text(f"⚙️ **Control Panel for:** `{file_name}`\nStatus: {status_str}", chat_id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")

    elif call.data.startswith("start_") or call.data.startswith("restart_"):
        file_name = call.data.split("_", 1)[1]
        if call.data.startswith("restart_") and file_name in ACTIVE_BOT_PROCESSES:
            ACTIVE_BOT_PROCESSES[file_name].terminate()
            
        path = os.path.join(UPLOAD_DIR, file_name)
        log_path = os.path.join(LOG_DIR, f"{file_name}.log")
        
        if not os.path.exists(path):
            bot.answer_callback_query(call.id, "File not found!", show_alert=True)
            return

        with open(log_path, "w") as log_file:
            if file_name.endswith('.py'):
                proc = subprocess.Popen(["python", path], stdout=log_file, stderr=subprocess.STDOUT)
            elif file_name.endswith('.js'):
                proc = subprocess.Popen(["node", path], stdout=log_file, stderr=subprocess.STDOUT)
            else:
                bot.answer_callback_query(call.id, "Unsupported format!", show_alert=True)
                return
                
        ACTIVE_BOT_PROCESSES[file_name] = proc
        bot.answer_callback_query(call.id, f"Bot {file_name} started!")
        callback_query(telebot.types.CallbackQuery(id=call.id, from_user=call.from_user, message=call.message, chat_instance=call.chat_instance, data=f"bot_menu_{file_name}"))

    elif call.data.startswith("stop_"):
        file_name = call.data.replace("stop_", "")
        if file_name in ACTIVE_BOT_PROCESSES:
            ACTIVE_BOT_PROCESSES[file_name].terminate()
            del ACTIVE_BOT_PROCESSES[file_name]
            bot.answer_callback_query(call.id, f"Bot {file_name} stopped.")
        else:
            bot.answer_callback_query(call.id, "Bot was not running.")
        callback_query(telebot.types.CallbackQuery(id=call.id, from_user=call.from_user, message=call.message, chat_instance=call.chat_instance, data=f"bot_menu_{file_name}"))

    elif call.data.startswith("delete_"):
        file_name = call.data.replace("delete_", "")
        if file_name in ACTIVE_BOT_PROCESSES:
            ACTIVE_BOT_PROCESSES[file_name].terminate()
            del ACTIVE_BOT_PROCESSES[file_name]
            
        path = os.path.join(UPLOAD_DIR, file_name)
        log_path = os.path.join(LOG_DIR, f"{file_name}.log")
        if os.path.exists(path):
            os.remove(path)
        if os.path.exists(log_path):
            os.remove(log_path)
            
        if file_name in user.get('uploaded_files', []):
            user['uploaded_files'].remove(file_name)
            
        bot.answer_callback_query(call.id, f"Bot {file_name} deleted.", show_alert=True)
        callback_query(telebot.types.CallbackQuery(id=call.id, from_user=call.from_user, message=call.message, chat_instance=call.chat_instance, data="manage_bots"))

    elif call.data.startswith("logs_"):
        file_name = call.data.replace("logs_", "")
        log_path = os.path.join(LOG_DIR, f"{file_name}.log")
        log_text = "No logs found."
        if os.path.exists(log_path):
            with open(log_path, "r") as f:
                content = f.read()
                if content:
                    log_text = content[-2000:]
                    
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(telebot.types.InlineKeyboardButton("🔄 Refresh Logs", callback_data=f"logs_{file_name}"))
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back to Bot Menu", callback_data=f"bot_menu_{file_name}"))
        
        log_msg = f"📜 **Logs for:** `{file_name}`\n\n```\n{log_text}\n```"
        try:
            bot.edit_message_text(log_msg, chat_id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")
        except Exception:
            bot.answer_callback_query(call.id, "Logs unchanged or empty.")

    elif call.data == "refer":
        try:
            bot_username = (bot.get_me()).username
        except:
            bot_username = "bot"
        ref_link = f"https://t.me/{bot_username}?start={chat_id}"
        ref_text = f"Share this link to earn coins! You will get {REFERRAL_REWARD} coins for each referral.\n\n{ref_link}"
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back", callback_data="main_menu"))
        bot.edit_message_text(ref_text, chat_id, call.message.message_id, reply_markup=markup)

    elif call.data == "upload":
        current_plan = user['plan']
        if len(user.get('uploaded_files', [])) >= PLANS[current_plan]['bots']:
            bot.answer_callback_query(call.id, f"Bot limit reached for {PLANS[current_plan]['name']}!", show_alert=True)
            return
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back", callback_data="main_menu"))
        bot.answer_callback_query(call.id, "Send your file")
        bot.edit_message_text(
            f"Please send your bot file (.py, .js, .zip) as a document.\nPlan: {PLANS[current_plan]['name']}",
            chat_id, call.message.message_id, reply_markup=markup
        )
        
    elif call.data == "buy_coins":
        markup = telebot.types.InlineKeyboardMarkup()
        for pid, pdata in PLANS.items():
            if pid != 'free':
                markup.add(telebot.types.InlineKeyboardButton(f"Upgrade to {pdata['name']} ({pdata['cost']} Coins)", callback_data=f"upgrade_{pid}"))
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back", callback_data="main_menu"))
        bot.edit_message_text("Upgrade your plan to host more bots:", chat_id, call.message.message_id, reply_markup=markup)
        
    elif call.data.startswith("upgrade_"):
        plan_id = call.data.split("_")[1]
        cost = PLANS[plan_id]['cost']
        if user['coins'] >= cost:
            user['coins'] -= cost
            user['plan'] = plan_id
            bot.answer_callback_query(call.id, f"Successfully upgraded to {PLANS[plan_id]['name']}!", show_alert=True)
            markup = get_main_menu_markup(chat_id)
            if chat_id == ADMIN_ID:
                markup.add(telebot.types.InlineKeyboardButton("👑 Admin Panel", callback_data="admin"))
            bot.edit_message_text("Welcome! Main Menu:", chat_id, call.message.message_id, reply_markup=markup)
        else:
            bot.answer_callback_query(call.id, "Not enough coins!", show_alert=True)
            
    elif call.data == "profile":
        data = USER_DATABASE[chat_id]
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back", callback_data="main_menu"))
        bot.answer_callback_query(call.id, "Loading profile")
        profile_text = (
            f"👤 User Profile\n\n"
            f"🆔 Chat ID: <code>{chat_id}</code>\n"
            f"🏷️ Username: @{data['username']}\n"
            f"💰 Coin Balance: {data['coins']}\n"
            f"📦 Current Plan: {PLANS[data['plan']]['name']}\n"
            f"🤖 Bots Hosted: {len(user['uploaded_files'])}/{PLANS[data['plan']]['bots']}"
        )
        bot.edit_message_text(profile_text, chat_id, call.message.message_id, parse_mode="HTML", reply_markup=markup)
        
    elif call.data == "redeem":
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back", callback_data="main_menu"))
        bot.edit_message_text("To redeem, send: /redeem CODE_NAME", chat_id, call.message.message_id, reply_markup=markup)
        
    elif call.data == "admin":
        if chat_id != ADMIN_ID:
            bot.answer_callback_query(call.id, "Access Denied!", show_alert=True)
            return
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(telebot.types.InlineKeyboardButton("➕ Add Coins to User", callback_data="admin_add_coins"))
        markup.add(telebot.types.InlineKeyboardButton("📋 User List", callback_data="admin_user_list"))
        markup.add(telebot.types.InlineKeyboardButton("🎁 Set Referral Reward", callback_data="admin_set_referral"))
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back", callback_data="main_menu"))
        bot.edit_message_text("👑 Admin Control Panel:", chat_id, call.message.message_id, reply_markup=markup)

    elif call.data == "admin_add_coins":
        if chat_id != ADMIN_ID:
            return
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back", callback_data="admin"))
        bot.edit_message_text("Send in format: /addcoins CHAT_ID AMOUNT", chat_id, call.message.message_id, reply_markup=markup)

    elif call.data == "admin_user_list":
        if chat_id != ADMIN_ID:
            return
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back", callback_data="admin"))
        
        user_count = len(USER_DATABASE)
        list_text = f"👥 Total Users: {user_count}\n\nList of Users:\n"
        for uid, udata in USER_DATABASE.items():
            list_text += f"👤 {udata['name']} | @{udata['username']} | ID: <code>{uid}</code>\n"
            
        if len(list_text) > 4096:
            list_text = list_text[:4093] + "..."
            
        bot.edit_message_text(list_text, chat_id, call.message.message_id, parse_mode="HTML", reply_markup=markup)

    elif call.data == "admin_set_referral":
        if chat_id != ADMIN_ID:
            return
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back", callback_data="admin"))
        bot.edit_message_text("Send in format: /setref AMOUNT", chat_id, call.message.message_id, reply_markup=markup)

@bot.message_handler(commands=['setref'])
def handle_set_referral(message):
    global REFERRAL_REWARD
    if message.chat.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) < 2 or not parts[1].isdigit():
        bot.reply_to(message, "Format: /setref AMOUNT")
        return
    REFERRAL_REWARD = int(parts[1])
    bot.reply_to(message, f"Referral reward successfully set to {REFERRAL_REWARD} coins.")

@bot.message_handler(commands=['redeem'])
def handle_redeem(message):
    parts = message.text.split()
    if len(parts) < 2:
        bot.reply_to(message, "Correct format: /redeem CODE_NAME")
        return
    code = parts[1].upper()
    if code in REDEEM_CODES:
        amt = REDEEM_CODES.pop(code)
        init_user(message.chat.id, message.from_user)
        USER_DATABASE[message.chat.id]['coins'] += amt
        bot.reply_to(message, f"Success! {amt} coins added to your wallet.")
    else:
        bot.reply_to(message, "Invalid or expired code.")

@bot.message_handler(commands=['addcoins'])
def handle_add_coins(message):
    if message.chat.id != ADMIN_ID:
        return
    parts = message.text.split()
    if len(parts) < 3:
        bot.reply_to(message, "Format: /addcoins CHAT_ID AMOUNT")
        return
    target_id = int(parts[1])
    amount = int(parts[2])
    init_user(target_id, message.from_user)
    USER_DATABASE[target_id]['coins'] += amount
    bot.reply_to(message, f"Added {amount} coins to user {target_id}.")
    try:
        bot.send_message(target_id, f"🎉 Admin sent you {amount} coins!")
    except:
        pass

@bot.message_handler(content_types=['document'])
def handle_docs(message):
    chat_id = message.chat.id
    init_user(chat_id, message.from_user)
    user = USER_DATABASE[chat_id]
    current_plan = user['plan']
    if len(user.get('uploaded_files', [])) >= PLANS[current_plan]['bots']:
        bot.reply_to(message, f"Bot limit reached! Upgrade your plan to host more bots.")
        return

    try:
        file_name = message.document.file_name
        file_info = bot.get_file(message.document.file_id)
        download_file = bot.download_file(file_info.file_path)
        path = os.path.join(UPLOAD_DIR, file_name)
        with open(path, 'wb') as f:
            f.write(download_file)
            
        if 'uploaded_files' not in user:
            user['uploaded_files'] = []
            
        if file_name not in user['uploaded_files']:
            user['uploaded_files'].append(file_name)
            
        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(telebot.types.InlineKeyboardButton("🔙 Back to Menu", callback_data="main_menu"))
            
        bot.reply_to(message, f"File {file_name} uploaded successfully! Use 'Manage My Bots' to run it.", reply_markup=markup)

    except Exception as e:
        bot.reply_to(message, f"Error: {e}")

print("Hosting bot is running")
bot.infinity_polling(none_stop=True)
