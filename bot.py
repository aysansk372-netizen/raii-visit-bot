import os
import telebot
import requests
import time
import threading
import logging
import json
from datetime import datetime
from telebot import types
import html
from flask import Flask

# ================== CONFIGURATION ==================
BOT_TOKEN = os.environ.get('BOT_TOKEN', '8133181144:AAEwZc7gbruykABPooNZCJY8pf5I_j7Q3ac')
OWNER_ID = 7498964324
OWNER_USERNAME = "@URxRAII"
ADMIN_IDS = [OWNER_ID, 7498964324]

# API Configuration
VISIT_API = "https://raii-visit.vercel.app/{region}/{uid}"

# Bot Configuration
BOT_VERSION = "2.1.0"
BOT_NAME = "🔥 RAII Visit Bot"

# Initialize bot
bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

# Initialize Flask app for Render
app = Flask(__name__)

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ================== DATABASE FILES ==================
STATS_FILE = "bot_stats.json"
PROMOTION_FILE = "promotion_text.txt"
USERS_FILE = "users_data.json"

# ================== DATABASE MANAGEMENT ==================
class Database:
    def __init__(self):
        self.stats = self.load_stats()
        self.promotion_text = self.load_promotion()
        self.users_data = self.load_users_data()
    
    def load_stats(self):
        """Load statistics from file"""
        default_stats = {
            "total_visits": 0,
            "successful_visits": 0,
            "failed_visits": 0,
            "users_served": set(),
            "groups_served": set(),
            "start_time": datetime.now().isoformat(),
            "last_broadcast": None,
            "broadcast_count": 0
        }
        try:
            with open(STATS_FILE, 'r') as f:
                stats = json.load(f)
                stats["users_served"] = set(stats.get("users_served", []))
                stats["groups_served"] = set(stats.get("groups_served", []))
                return stats
        except:
            return default_stats
    
    def save_stats(self):
        """Save statistics to file"""
        try:
            stats_to_save = self.stats.copy()
            stats_to_save["users_served"] = list(stats_to_save["users_served"])
            stats_to_save["groups_served"] = list(stats_to_save["groups_served"])
            with open(STATS_FILE, 'w') as f:
                json.dump(stats_to_save, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving stats: {e}")
    
    def load_promotion(self):
        """Load promotion text from file"""
        try:
            with open(PROMOTION_FILE, 'r', encoding='utf-8') as f:
                return f.read().strip()
        except:
            return "🎯 *Professional Free Fire Visit Service* 🎯\n\n⚡ Fast & Reliable Visits\n🌍 All Regions Supported\n🚀 24/7 Service Available\n\nUse /visit to get started! 🔥"
    
    def save_promotion(self, text):
        """Save promotion text to file"""
        try:
            with open(PROMOTION_FILE, 'w', encoding='utf-8') as f:
                f.write(text)
            self.promotion_text = text
            return True
        except Exception as e:
            logger.error(f"Error saving promotion: {e}")
            return False
    
    def load_users_data(self):
        """Load users data from file"""
        try:
            with open(USERS_FILE, 'r') as f:
                return json.load(f)
        except:
            return {"users": {}, "groups": {}}
    
    def save_users_data(self):
        """Save users data to file"""
        try:
            with open(USERS_FILE, 'w') as f:
                json.dump(self.users_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving users data: {e}")
    
    def add_user(self, user_id, user_info):
        """Add user to database"""
        self.stats["users_served"].add(user_id)
        self.users_data["users"][str(user_id)] = {
            "first_name": user_info.get('first_name', ''),
            "username": user_info.get('username', ''),
            "last_seen": datetime.now().isoformat(),
            "visit_count": self.users_data["users"].get(str(user_id), {}).get("visit_count", 0) + 1
        }
        self.save_stats()
        self.save_users_data()
    
    def add_group(self, group_id, group_info):
        """Add group to database"""
        self.stats["groups_served"].add(group_id)
        self.users_data["groups"][str(group_id)] = {
            "title": group_info.get('title', ''),
            "username": group_info.get('username', ''),
            "last_activity": datetime.now().isoformat()
        }
        self.save_stats()
        self.save_users_data()
    
    def add_visit(self, success=True):
        """Add visit to statistics"""
        self.stats["total_visits"] += 1
        if success:
            self.stats["successful_visits"] += 1
        else:
            self.stats["failed_visits"] += 1
        self.save_stats()
    
    def get_broadcast_targets(self):
        """Get all users and groups for broadcasting"""
        users = list(self.stats["users_served"])
        groups = list(self.stats["groups_served"])
        return users, groups
    
    def update_broadcast_stats(self, count):
        """Update broadcast statistics"""
        self.stats["last_broadcast"] = datetime.now().isoformat()
        self.stats["broadcast_count"] += count
        self.save_stats()

# Initialize database
db = Database()

# ================== UTILITY FUNCTIONS ==================
def is_admin(user_id):
    """Check if user is admin"""
    return user_id in ADMIN_IDS

def format_number(num):
    """Format numbers with commas"""
    try:
        return f"{int(num):,}"
    except:
        return str(num)

def get_user_info(user):
    """Get user information for logging"""
    return f"ID: {user.id}, Name: {user.first_name}, Username: {user.username}"

# ================== REGION MAPPING ==================
REGION_MAPPING = {
    'ind': 'IND', 'india': 'IND',
    'br': 'BR', 'brazil': 'BR',
    'na': 'NA', 'northamerica': 'NA',
    'us': 'US', 'usa': 'US',
    'sac': 'SAC', 'southamerica': 'SAC',
    'bd': 'BD', 'bangladesh': 'BD',
    'sg': 'SG', 'singapore': 'SG',
    'vn': 'VN', 'vietnam': 'VN',
    'eu': 'EU', 'europe': 'EU',
    'me': 'ME', 'middleeast': 'ME',
    'pak': 'PAK', 'pakistan': 'PAK'
}

VALID_REGIONS = list(REGION_MAPPING.keys())

# ================== KEYBOARDS ==================
def main_keyboard():
    """Main menu keyboard"""
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton("📊 Stats", callback_data="stats"),
        types.InlineKeyboardButton("🆘 Help", callback_data="help"),
        types.InlineKeyboardButton("👑 Owner", url=f"https://t.me/{OWNER_USERNAME[1:]}"),
        types.InlineKeyboardButton("➕ Add to Group", url=f"https://t.me/{bot.get_me().username}?startgroup=true")
    ]
    keyboard.add(*buttons[:2])
    keyboard.add(*buttons[2:])
    return keyboard

def admin_keyboard():
    """Admin panel keyboard"""
    keyboard = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton("📊 Statistics", callback_data="admin_stats"),
        types.InlineKeyboardButton("💬 Promotion", callback_data="promotion_menu"),
        types.InlineKeyboardButton("📢 Broadcast", callback_data="broadcast_menu"),
        types.InlineKeyboardButton("🧪 Test Broadcast", callback_data="test_broadcast"),
        types.InlineKeyboardButton("🔄 Refresh", callback_data="admin_refresh"),
        types.InlineKeyboardButton("❌ Close", callback_data="close_admin")
    ]
    keyboard.add(buttons[0], buttons[1])
    keyboard.add(buttons[2], buttons[3])
    keyboard.add(buttons[4], buttons[5])
    return keyboard

def broadcast_keyboard():
    """Broadcast confirmation keyboard"""
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("✅ Confirm Broadcast", callback_data="confirm_broadcast"))
    keyboard.add(types.InlineKeyboardButton("❌ Cancel", callback_data="cancel_broadcast"))
    return keyboard

# ================== FLASK ROUTES FOR RENDER ==================
@app.route('/')
def home():
    return f"""
    <html>
        <head>
            <title>{BOT_NAME}</title>
            <style>
                body {{ font-family: Arial, sans-serif; text-align: center; padding: 50px; }}
                .container {{ max-width: 800px; margin: 0 auto; }}
                .status {{ color: #4CAF50; font-size: 24px; }}
                .info {{ background: #f4f4f4; padding: 20px; border-radius: 10px; margin: 20px 0; }}
                .admin {{ background: #ffeb3b; padding: 10px; border-radius: 5px; margin: 10px 0; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🎯 {BOT_NAME}</h1>
                <div class="status">✅ Bot is Running</div>
                <div class="info">
                    <p><strong>Version:</strong> {BOT_VERSION}</p>
                    <p><strong>Owner:</strong> {OWNER_USERNAME}</p>
                    <p><strong>Total Visits:</strong> {format_number(db.stats['total_visits'])}</p>
                    <p><strong>Users Served:</strong> {format_number(len(db.stats['users_served']))}</p>
                    <p><strong>Groups Served:</strong> {format_number(len(db.stats['groups_served']))}</p>
                </div>
                <div class="admin">
                    <p><strong>👑 Admin Panel:</strong> Use /admin in Telegram</p>
                </div>
                <p><a href="https://t.me/{bot.get_me().username}">Start using the bot</a></p>
            </div>
        </body>
    </html>
    """

@app.route('/health')
def health():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.route('/stats')
def stats_api():
    stats = db.stats
    return {
        "status": "success",
        "data": {
            "total_visits": stats["total_visits"],
            "successful_visits": stats["successful_visits"],
            "failed_visits": stats["failed_visits"],
            "users_served": len(stats["users_served"]),
            "groups_served": len(stats["groups_served"]),
            "broadcast_count": stats["broadcast_count"],
            "uptime": str(datetime.now() - datetime.fromisoformat(stats["start_time"]))
        }
    }

# ================== BROADCAST SYSTEM ==================
def broadcast_message(text, admin_id, message_id=None):
    """Broadcast message to all users and groups"""
    users, groups = db.get_broadcast_targets()
    total_targets = len(users) + len(groups)
    success_count = 0
    fail_count = 0
    
    # Send initial progress
    progress_msg = bot.send_message(
        admin_id,
        f"📢 <b>Broadcast Started</b>\n\n"
        f"🎯 Targets: {total_targets}\n"
        f"✅ Sent: 0\n"
        f"❌ Failed: 0\n"
        f"📊 Progress: 0%"
    )
    
    # Broadcast to users
    for index, user_id in enumerate(users):
        try:
            bot.send_message(user_id, text, parse_mode="HTML")
            success_count += 1
        except:
            fail_count += 1
        
        # Update progress every 10 messages
        if index % 10 == 0:
            progress = ((index + 1) / total_targets) * 100
            try:
                bot.edit_message_text(
                    f"📢 <b>Broadcast in Progress</b>\n\n"
                    f"🎯 Targets: {total_targets}\n"
                    f"✅ Sent: {success_count}\n"
                    f"❌ Failed: {fail_count}\n"
                    f"📊 Progress: {progress:.1f}%",
                    admin_id,
                    progress_msg.message_id
                )
            except:
                pass
    
    # Broadcast to groups
    for index, group_id in enumerate(groups):
        try:
            bot.send_message(group_id, text, parse_mode="HTML")
            success_count += 1
        except:
            fail_count += 1
        
        # Update progress
        if index % 5 == 0:
            progress = ((len(users) + index + 1) / total_targets) * 100
            try:
                bot.edit_message_text(
                    f"📢 <b>Broadcast in Progress</b>\n\n"
                    f"🎯 Targets: {total_targets}\n"
                    f"✅ Sent: {success_count}\n"
                    f"❌ Failed: {fail_count}\n"
                    f"📊 Progress: {progress:.1f}%",
                    admin_id,
                    progress_msg.message_id
                )
            except:
                pass
    
    # Final update
    db.update_broadcast_stats(success_count)
    
    final_text = f"""
📢 <b>Broadcast Completed</b>

✅ <b>Successfully Sent:</b> {success_count}
❌ <b>Failed:</b> {fail_count}
🎯 <b>Total Targets:</b> {total_targets}
📈 <b>Success Rate:</b> {(success_count/total_targets*100) if total_targets > 0 else 0:.1f}%

⏰ <b>Completed at:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
    """
    
    try:
        bot.edit_message_text(
            final_text,
            admin_id,
            progress_msg.message_id
        )
    except:
        bot.send_message(admin_id, final_text)
    
    return success_count, fail_count

# ================== COMMAND HANDLERS ==================
@bot.message_handler(commands=['start'])
def start_command(msg):
    """Start command handler"""
    user = msg.from_user
    
    # Add to database
    if msg.chat.type == "private":
        db.add_user(user.id, {
            'first_name': user.first_name,
            'username': user.username
        })
    else:
        db.add_group(msg.chat.id, {
            'title': msg.chat.title,
            'username': msg.chat.username
        })
    
    welcome_text = f"""
<b>🎯 Welcome to {BOT_NAME}</b>

{db.promotion_text}

💫 <b>Version:</b> <code>{BOT_VERSION}</code>
👑 <b>Owner:</b> {OWNER_USERNAME}

Use <code>/visit region uid</code> to get started!
    """
    
    bot.send_message(
        msg.chat.id,
        welcome_text,
        reply_markup=main_keyboard()
    )
    
    logger.info(f"New user started: {get_user_info(user)}")

@bot.message_handler(commands=['promotion'])
def promotion_command(msg):
    """Set promotion text"""
    if not is_admin(msg.from_user.id):
        return bot.reply_to(msg, "❌ <b>Access Denied</b>\n\nThis command is only for administrators.")
    
    args = msg.text.split(maxsplit=1)
    if len(args) < 2:
        current_promo = db.promotion_text
        return bot.reply_to(
            msg,
            f"💬 <b>Current Promotion Text:</b>\n\n{current_promo}\n\n"
            f"Usage: <code>/promotion your text here</code>"
        )
    
    new_promotion = args[1]
    if db.save_promotion(new_promotion):
        bot.reply_to(msg, "✅ <b>Promotion text updated successfully!</b>")
        logger.info(f"Promotion text updated by {msg.from_user.id}")
    else:
        bot.reply_to(msg, "❌ <b>Failed to update promotion text!</b>")

@bot.message_handler(commands=['sendmsg'])
def sendmsg_command(msg):
    """Broadcast message to all users"""
    if not is_admin(msg.from_user.id):
        return bot.reply_to(msg, "❌ <b>Access Denied</b>\n\nThis command is only for administrators.")
    
    if not msg.reply_to_message:
        return bot.reply_to(
            msg,
            "📢 <b>Broadcast Message</b>\n\n"
            "Please reply to a message with <code>/sendmsg</code> to broadcast it."
        )
    
    # Get broadcast targets
    users, groups = db.get_broadcast_targets()
    total_targets = len(users) + len(groups)
    
    if total_targets == 0:
        return bot.reply_to(msg, "❌ <b>No users or groups found for broadcasting!</b>")
    
    confirmation_text = f"""
📢 <b>Broadcast Confirmation</b>

🎯 <b>Targets:</b>
• Users: {len(users)}
• Groups: {len(groups)}
• Total: {total_targets}

⚠️ <b>Are you sure you want to broadcast this message?</b>

<i>This action cannot be undone!</i>
    """
    
    bot.send_message(
        msg.chat.id,
        confirmation_text,
        reply_to_message_id=msg.reply_to_message.message_id,
        reply_markup=broadcast_keyboard()
    )

@bot.message_handler(commands=['broadcasttest'])
def broadcast_test_command(msg):
    """Test broadcast targets"""
    if not is_admin(msg.from_user.id):
        return bot.reply_to(msg, "❌ <b>Access Denied</b>\n\nThis command is only for administrators.")
    
    users, groups = db.get_broadcast_targets()
    
    test_text = f"""
🧪 <b>Broadcast Test Results</b>

📊 <b>Target Statistics:</b>
• 👥 Users: {len(users)}
• 👥 Groups: {len(groups)}
• 🎯 Total: {len(users) + len(groups)}

📈 <b>Bot Statistics:</b>
• 🚀 Total Visits: {format_number(db.stats['total_visits'])}
• ✅ Successful: {format_number(db.stats['successful_visits'])}
• ❌ Failed: {format_number(db.stats['failed_visits'])}
• 📢 Broadcasts: {format_number(db.stats['broadcast_count'])}

💡 <i>Use /sendmsg (reply to message) to broadcast</i>
    """
    
    bot.reply_to(msg, test_text)

@bot.message_handler(commands=['stats'])
def stats_command(msg):
    """Show bot statistics"""
    stats = db.stats
    uptime = datetime.now() - datetime.fromisoformat(stats["start_time"])
    
    stats_text = f"""
📊 <b>{BOT_NAME} - Statistics</b>

🚀 <b>Performance Metrics:</b>
• Total Visits: <b>{format_number(stats['total_visits'])}</b>
• Successful: <b>{format_number(stats['successful_visits'])}</b>
• Failed: <b>{format_number(stats['failed_visits'])}</b>
• Success Rate: <b>{(stats['successful_visits']/stats['total_visits']*100) if stats['total_visits'] > 0 else 0:.1f}%</b>

👥 <b>User Statistics:</b>
• Users Served: <b>{format_number(len(stats['users_served']))}</b>
• Groups Served: <b>{format_number(len(stats['groups_served']))}</b>
• Total Reach: <b>{format_number(len(stats['users_served']) + len(stats['groups_served']))}</b>

📢 <b>Broadcast Stats:</b>
• Total Broadcasts: <b>{format_number(stats['broadcast_count'])}</b>
• Last Broadcast: <b>{stats['last_broadcast'][:10] if stats['last_broadcast'] else 'Never'}</b>

⏰ <b>System Uptime:</b>
<code>{str(uptime).split('.')[0]}</code>

💫 <b>Version:</b> <code>{BOT_VERSION}</code>
👑 <b>Owner:</b> {OWNER_USERNAME}
    """
    
    bot.send_message(msg.chat.id, stats_text)

@bot.message_handler(commands=['admin'])
def admin_command(msg):
    """Admin panel"""
    if not is_admin(msg.from_user.id):
        return bot.reply_to(msg, "❌ <b>Access Denied</b>\n\nThis command is only for administrators.")
    
    stats = db.stats
    admin_text = f"""
👑 <b>Administrator Panel</b>

🤖 <b>Bot:</b> {BOT_NAME}
💫 <b>Version:</b> {BOT_VERSION}
👤 <b>Owner:</b> {OWNER_USERNAME}

📈 <b>Quick Stats:</b>
• Users: {format_number(len(stats['users_served']))}
• Groups: {format_number(len(stats['groups_served']))}
• Visits: {format_number(stats['total_visits'])}
• Broadcasts: {format_number(stats['broadcast_count'])}

💡 <i>Select an option below to manage the bot:</i>
    """
    
    bot.send_message(msg.chat.id, admin_text, reply_markup=admin_keyboard())

@bot.message_handler(commands=['visit'])
def visit_command(msg):
    """Visit command handler"""
    args = msg.text.split()
    
    if len(args) != 3:
        error_text = """
❌ <b>Invalid Command Format</b>

<b>📖 Usage:</b>
<code>/visit region uid</code>

<b>📝 Example:</b>
<code>/visit ind 1234567890</code>
        """
        return bot.reply_to(msg, error_text)

    region = args[1].lower()
    uid = args[2]

    if region not in VALID_REGIONS:
        regions_list = "\n".join([f"• <code>{r}</code>" for r in sorted(set(REGION_MAPPING.values()))])
        return bot.reply_to(
            msg, 
            f"❌ <b>Invalid Region</b>\n\n🌍 <b>Valid Regions:</b>\n{regions_list}"
        )

    if not uid.isdigit() or len(uid) < 6:
        return bot.reply_to(msg, "❌ <b>Invalid UID</b>\n\nUID must contain only numbers and be at least 6 digits long.")

    # Add to database
    if msg.chat.type == "private":
        db.add_user(msg.from_user.id, {
            'first_name': msg.from_user.first_name,
            'username': msg.from_user.username
        })
    else:
        db.add_group(msg.chat.id, {
            'title': msg.chat.title,
            'username': msg.chat.username
        })
    
    process_visit(msg, region, uid)

def process_visit(msg, region, uid):
    """Process visit request with progress updates"""
    user = msg.from_user
    result = {}
    formatted_region = REGION_MAPPING.get(region, region.upper())
    
    # Send processing message
    try:
        processing_msg = bot.send_message(
            msg.chat.id,
            f"""
🔄 <b>Initializing Visit System...</b>

🆔 <b>UID:</b> <code>{uid}</code>
🌍 <b>Region:</b> <code>{formatted_region}</code>
⚡ <b>Status:</b> Connecting to API...
⏰ <b>Timeout:</b> 30 seconds

<i>Please wait while we process your request...</i>
            """
        )
    except Exception as e:
        logger.error(f"Error sending processing message: {e}")
        return

    # API call in thread
    def call_api():
        try:
            api_url = VISIT_API.format(region=region, uid=uid)
            response = requests.get(api_url, timeout=30)
            result["data"] = response.json()
            result["status"] = "success"
        except requests.exceptions.Timeout:
            result["error"] = "⏰ Request timed out (30 seconds)"
            result["status"] = "timeout"
        except Exception as e:
            result["error"] = f"❌ API Connection Error"
            result["status"] = "error"
            logger.error(f"API Error: {e}")

    # Start API thread
    api_thread = threading.Thread(target=call_api)
    api_thread.start()

    # Progress animation
    progress_messages = [
        "🔄 Connecting to Free Fire servers...",
        "📡 Establishing secure connection...",
        "🎯 Sending visit request...",
        "⚡ Processing player data...",
        "✅ Finalizing visit delivery..."
    ]
    
    progress = 0
    start_time = time.time()
    
    while api_thread.is_alive():
        time.sleep(2)
        progress = min(progress + 20, 80)
        
        # Update progress message
        current_stage = progress_messages[min(progress // 20, len(progress_messages) - 1)]
        
        try:
            bot.edit_message_text(
                f"""
🔄 <b>Visit in Progress...</b>

🆔 <b>UID:</b> <code>{uid}</code>
🌍 <b>Region:</b> <code>{formatted_region}</code>
📊 <b>Progress:</b> {progress}%
⚡ <b>Status:</b> {current_stage}

⏰ <i>Elapsed: {int(time.time() - start_time)}s</i>
                """,
                msg.chat.id,
                processing_msg.message_id
            )
        except:
            pass
        
        if time.time() - start_time > 25:
            break

    api_thread.join(timeout=2)

    # Handle timeout
    if api_thread.is_alive():
        try:
            bot.edit_message_text(
                f"""
❌ <b>Visit Timeout</b>

🆔 <b>UID:</b> <code>{uid}</code>
🌍 <b>Region:</b> <code>{formatted_region}</code>

⏰ <b>Reason:</b> Request took too long to process
💡 <b>Solution:</b> Please try again in a few minutes

<i>If this persists, contact {OWNER_USERNAME}</i>
                """,
                msg.chat.id,
                processing_msg.message_id
            )
        except:
            pass
        db.add_visit(success=False)
        return

    # Handle API response
    if "error" in result:
        try:
            bot.edit_message_text(
                f"""
❌ <b>Visit Failed</b>

🆔 <b>UID:</b> <code>{uid}</code>
🌍 <b>Region:</b> <code>{formatted_region}</code>

⚡ <b>Error:</b> {result['error']}

💡 <i>Please check the UID and region, then try again.</i>
                """,
                msg.chat.id,
                processing_msg.message_id
            )
        except:
            pass
        db.add_visit(success=False)
        return

    data = result.get("data", {})
    
    # Handle successful response
    if isinstance(data, dict) and "uid" in data and "nickname" in data:
        # Format success message
        name = html.escape(str(data.get("nickname", "Unknown")))
        uid_from_api = data.get("uid", uid)
        success_visits = format_number(data.get("success", 0))
        fail_visits = format_number(data.get("fail", 0))
        level = format_number(data.get("level", "N/A"))
        likes = format_number(data.get("likes", "N/A"))
        region_from_api = data.get("region", formatted_region)
        
        success_text = f"""
✅ <b>Visit Delivered Successfully!</b>

👤 <b>Player:</b> <code>{name}</code>
🆔 <b>UID:</b> <code>{uid_from_api}</code>
🌍 <b>Region:</b> <code>{region_from_api}</code>

📊 <b>Player Stats:</b>
⭐ Level: <b>{level}</b>
❤️ Likes: <b>{likes}</b>
✅ Success: <b>{success_visits}</b>
❌ Failed: <b>{fail_visits}</b>

🙋 <b>Requested by:</b> {user.first_name}
⏰ <b>Processed in:</b> {int(time.time() - start_time)}s

💫 <i>Powered by {BOT_NAME}</i>
        """
        
        try:
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🔄 Send Another", callback_data="new_visit"))
            markup.add(types.InlineKeyboardButton("👑 Contact Owner", url=f"https://t.me/{OWNER_USERNAME[1:]}"))
            
            bot.edit_message_text(
                success_text,
                msg.chat.id,
                processing_msg.message_id,
                reply_markup=markup
            )
        except Exception as e:
            logger.error(f"Error editing success message: {e}")
        
        db.add_visit(success=True)
        logger.info(f"Successful visit: UID={uid}, Region={region}, User={get_user_info(user)}")
        
    else:
        # Handle error response
        error_msg = data.get("message", "Unable to fetch player information. Please check the UID and region.")
        
        try:
            bot.edit_message_text(
                f"""
❌ <b>Visit Failed</b>

🆔 <b>UID:</b> <code>{uid}</code>
🌍 <b>Region:</b> <code>{formatted_region}</code>

⚡ <b>Error:</b> {error_msg}

💡 <i>Please verify the UID and region, then try again.</i>
                """,
                msg.chat.id,
                processing_msg.message_id
            )
        except:
            pass
        
        db.add_visit(success=False)
        logger.warning(f"Failed visit: UID={uid}, Region={region}, Error={error_msg}")

# ================== CALLBACK QUERY HANDLER ==================
@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    """Handle inline keyboard callbacks"""
    user = call.from_user
    
    if not is_admin(user.id) and call.data.startswith(('admin_', 'promotion_', 'broadcast_', 'confirm_', 'test_')):
        bot.answer_callback_query(call.id, "❌ Access Denied!", show_alert=True)
        return

    if call.data == "help":
        bot.send_message(call.message.chat.id, 
                       "🆘 <b>Help Guide</b>\n\nUse /visit region uid to send visits!\nExample: /visit ind 1234567890")
    elif call.data == "stats":
        stats_command(call.message)
    elif call.data == "admin_stats":
        stats_command(call.message)
    elif call.data == "promotion_menu":
        current_promo = db.promotion_text
        bot.edit_message_text(
            f"💬 <b>Promotion Management</b>\n\n<b>Current Text:</b>\n{current_promo}\n\n"
            f"Use <code>/promotion your text</code> to update.",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=admin_keyboard()
        )
    elif call.data == "broadcast_menu":
        users, groups = db.get_broadcast_targets()
        bot.edit_message_text(
            f"📢 <b>Broadcast Management</b>\n\n"
            f"🎯 Targets: {len(users)} users, {len(groups)} groups\n\n"
            f"Use /sendmsg (reply to message) to broadcast.",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=admin_keyboard()
        )
    elif call.data == "test_broadcast":
        broadcast_test_command(call.message)
    elif call.data == "admin_refresh":
        bot.answer_callback_query(call.id, "🔄 Refreshed!")
        admin_command(call.message)
    elif call.data == "close_admin":
        try:
            bot.delete_message(call.message.chat.id, call.message.message_id)
        except:
            pass
    elif call.data == "confirm_broadcast":
        # Handle broadcast confirmation
        if call.message.reply_to_message:
            text = call.message.reply_to_message.text or call.message.reply_to_message.caption
            if text:
                success, fail = broadcast_message(text, call.message.chat.id)
                bot.answer_callback_query(call.id, f"📢 Broadcast completed!")
            else:
                bot.answer_callback_query(call.id, "❌ No text found in message!")
        else:
            bot.answer_callback_query(call.id, "❌ No message to broadcast!")
    elif call.data == "cancel_broadcast":
        bot.edit_message_text(
            "❌ <b>Broadcast Cancelled</b>",
            call.message.chat.id,
            call.message.message_id
        )
    
    bot.answer_callback_query(call.id)

# ================== KEEP-ALIVE & MAIN ==================
def keep_alive():
    """Keep the bot alive on Render"""
    while True:
        try:
            requests.get("https://{your-app-name}.onrender.com/health")
            time.sleep(300)
        except:
            time.sleep(60)

def main():
    """Main function"""
    print(f"""
🎯 {BOT_NAME}
💫 Version: {BOT_VERSION}
👑 Owner: {OWNER_USERNAME}
🚀 Starting bot...
    """)
    
    # Start keep-alive thread
    keep_alive_thread = threading.Thread(target=keep_alive)
    keep_alive_thread.daemon = True
    keep_alive_thread.start()
    
    # Start Flask server
    def run_flask():
        app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)
    
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()
    
    # Start bot
    while True:
        try:
            logger.info("Bot started successfully")
            bot.infinity_polling()
        except Exception as e:
            logger.error(f"Bot crashed: {e}")
            time.sleep(10)

if __name__ == "__main__":
    main()