import os
import json
import logging
import requests
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Updater,
    CommandHandler,
    MessageHandler,
    Filters,
    CallbackContext,
    ConversationHandler,
    PicklePersistence,
)
from telegram.ext.filters import Regex

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Configuration
BOT_TOKEN = os.environ.get('8169397760:AAHDLPxP57DDR3kO_Wu8KMvOiXKj81YfOcY')
REQUIRED_CHANNEL = '@anonymoushackers01'  # Replace with your channel username
ADMIN_USERNAME = 'SystemAdmin'
ADMIN_PASSWORD = 'REACHER@@HARIS@@420'  # Change this in production
CREDITS_PER_SEARCH = 1
API_URL = 'http://141.98.154.37/backend/new.php'

# Database file paths
USERS_DB_PATH = 'users.json'
CREDITS_DB_PATH = 'credits.json'
TEMP_DIR = 'temp'

# Ensure temp directory exists
if not os.path.exists(TEMP_DIR):
    os.makedirs(TEMP_DIR)

# States for conversation handlers
LOGIN, PASSWORD, ADMIN_USERNAME_STATE, ADMIN_PASSWORD_STATE = range(4)
ADD_USER_USERNAME, ADD_USER_PASSWORD, MANAGE_CREDITS_USER, MANAGE_CREDITS_AMOUNT = range(4)

# Session storage
sessions = {}

# Helper functions
def load_users():
    try:
        with open(USERS_DB_PATH, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_users(users):
    try:
        with open(USERS_DB_PATH, 'w') as f:
            json.dump(users, f, indent=2)
        return True
    except Exception as e:
        logger.error(f"Error saving users: {e}")
        return False

def load_credits():
    try:
        with open(CREDITS_DB_PATH, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_credits(credits):
    try:
        with open(CREDITS_DB_PATH, 'w') as f:
            json.dump(credits, f, indent=2)
        return True
    except Exception as e:
        logger.error(f"Error saving credits: {e}")
        return False

def get_session(user_id):
    if user_id not in sessions:
        sessions[user_id] = {}
    return sessions[user_id]

def is_logged_in(user_id):
    users = load_users()
    return str(user_id) in users and users[str(user_id)].get('loggedIn', False)

def is_admin(user_id):
    users = load_users()
    return str(user_id) in users and users[str(user_id)].get('loggedIn', False) and users[str(user_id)].get('isAdmin', False)

async def check_channel_membership(update: Update, context: CallbackContext):
    try:
        chat_member = await context.bot.get_chat_member(REQUIRED_CHANNEL, update.effective_user.id)
        if chat_member.status in ['member', 'administrator', 'creator']:
            return True
        else:
            await update.message.reply_text(
                f'You need to join our channel {REQUIRED_CHANNEL} to use this bot.',
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton('Join Channel', url=f'https://t.me/{REQUIRED_CHANNEL[1:]}')]
                ])
            )
            return False
    except Exception as e:
        logger.error(f"Error checking channel membership: {e}")
        await update.message.reply_text('Unable to verify channel membership. Please try again later.')
        return False

# Command handlers
async def start(update: Update, context: CallbackContext):
    keyboard = [
        ['User Login', 'Admin Login'],
        ['Register', 'Buy Credits']
    ]
    reply_markup = {'keyboard': keyboard, 'resize_keyboard': True, 'one_time_keyboard': True}
    await update.message.reply_text(
        'Welcome to the Search Bot!\n\nPlease choose an option:',
        reply_markup=reply_markup
    )

async def login_command(update: Update, context: CallbackContext):
    keyboard = [
        ['User Login', 'Admin Login'],
        ['Back']
    ]
    reply_markup = {'keyboard': keyboard, 'resize_keyboard': True, 'one_time_keyboard': True}
    await update.message.reply_text(
        'Please select login type:',
        reply_markup=reply_markup
    )

async def user_login(update: Update, context: CallbackContext):
    if not await check_channel_membership(update, context):
        return
    
    session = get_session(update.effective_user.id)
    session['login_type'] = 'user'
    await update.message.reply_text('Please enter your username:')
    return LOGIN

async def admin_login(update: Update, context: CallbackContext):
    session = get_session(update.effective_user.id)
    session['login_type'] = 'admin'
    await update.message.reply_text('Please enter your admin username:')
    return ADMIN_USERNAME_STATE

async def register(update: Update, context: CallbackContext):
    if not await check_channel_membership(update, context):
        return
    await update.message.reply_text('Please contact an admin to register for an account.')

async def buy_credits(update: Update, context: CallbackContext):
    await update.message.reply_text(
        'To buy credits, please contact our sales team or visit our website:\n'
        'https://your-website.com/buy-credits'  # Replace with your actual website
    )

async def back(update: Update, context: CallbackContext):
    keyboard = [
        ['User Login', 'Admin Login'],
        ['Register', 'Buy Credits']
    ]
    reply_markup = {'keyboard': keyboard, 'resize_keyboard': True, 'one_time_keyboard': True}
    await update.message.reply_text('Main Menu:', reply_markup=reply_markup)

# Login process handlers
async def handle_login_username(update: Update, context: CallbackContext):
    session = get_session(update.effective_user.id)
    session['username'] = update.message.text
    await update.message.reply_text('Please enter your password:')
    return PASSWORD

async def handle_login_password(update: Update, context: CallbackContext):
    session = get_session(update.effective_user.id)
    username = session['username']
    password = update.message.text
    user_id = str(update.effective_user.id)
    
    if session['login_type'] == 'admin':
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            users = load_users()
            users[user_id] = {
                'username': username,
                'loggedIn': True,
                'isAdmin': True,
                'loginTime': datetime.now().isoformat()
            }
            save_users(users)
            
            keyboard = [
                ['Add User', 'Manage Credits'],
                ['User List', 'Logout']
            ]
            reply_markup = {'keyboard': keyboard, 'resize_keyboard': True}
            await update.message.reply_text('Admin login successful!', reply_markup=reply_markup)
        else:
            await update.message.reply_text('Invalid admin credentials. Please try again.')
    else:
        users = load_users()
        credits = load_credits()
        
        user_found = False
        for uid, user_data in users.items():
            if user_data.get('username') == username:
                users[user_id] = {
                    'username': username,
                    'loggedIn': True,
                    'isAdmin': False,
                    'loginTime': datetime.now().isoformat()
                }
                save_users(users)
                
                user_found = True
                user_credits = credits.get(username, 0)
                
                keyboard = [
                    ['Dashboard', 'Search'],
                    ['Buy Credits', 'Logout']
                ]
                reply_markup = {'keyboard': keyboard, 'resize_keyboard': True}
                await update.message.reply_text(
                    f'Login successful!\n\nWelcome, {username}\nYour current credits: {user_credits}',
                    reply_markup=reply_markup
                )
                break
        
        if not user_found:
            await update.message.reply_text('Invalid username or password. Please try again or contact an admin to register.')
    
    # Clear session
    session.clear()
    return ConversationHandler.END

async def handle_admin_username(update: Update, context: CallbackContext):
    session = get_session(update.effective_user.id)
    session['admin_username'] = update.message.text
    await update.message.reply_text('Please enter your admin password:')
    return ADMIN_PASSWORD_STATE

async def handle_admin_password(update: Update, context: CallbackContext):
    session = get_session(update.effective_user.id)
    username = session['admin_username']
    password = update.message.text
    user_id = str(update.effective_user.id)
    
    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        users = load_users()
        users[user_id] = {
            'username': username,
            'loggedIn': True,
            'isAdmin': True,
            'loginTime': datetime.now().isoformat()
        }
        save_users(users)
        
        keyboard = [
            ['Add User', 'Manage Credits'],
            ['User List', 'Logout']
        ]
        reply_markup = {'keyboard': keyboard, 'resize_keyboard': True}
        await update.message.reply_text('Admin login successful!', reply_markup=reply_markup)
    else:
        await update.message.reply_text('Invalid admin credentials. Please try again.')
    
    # Clear session
    session.clear()
    return ConversationHandler.END

# Search functionality
async def search_command(update: Update, context: CallbackContext):
    user_id = str(update.effective_user.id)
    
    if not is_logged_in(user_id):
        await update.message.reply_text('You need to login first. Use /login to access your account.')
        return
    
    if is_admin(user_id):
        await update.message.reply_text('Admins cannot use the search function. Please use a user account.')
        return
    
    if not context.args:
        await update.message.reply_text('Please provide a search query. Usage: /s example.com')
        return
    
    query = ' '.join(context.args)
    
    # Check credits
    users = load_users()
    credits = load_credits()
    username = users[user_id]['username']
    user_credits = credits.get(username, 0)
    
    if user_credits < CREDITS_PER_SEARCH:
        await update.message.reply_text(
            f"You don't have enough credits. Current credits: {user_credits}\n\nPlease buy more credits to continue searching."
        )
        return
    
    # Deduct credits
    credits[username] = user_credits - CREDITS_PER_SEARCH
    save_credits(credits)
    
    # Perform search
    await update.message.reply_text('Searching... Please wait.')
    
    try:
        response = requests.get(f"{API_URL}?query={query}")
        response.raise_for_status()
        
        # Create a temporary file with the results
        filename = f"search_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        filepath = os.path.join(TEMP_DIR, filename)
        
        # Write results to file
        with open(filepath, 'w') as f:
            f.write(json.dumps(response.json(), indent=2))
        
        # Send file to user
        with open(filepath, 'rb') as f:
            await update.message.reply_document(f)
        
        # Delete the temporary file
        os.remove(filepath)
        
    except requests.RequestException as e:
        logger.error(f"Search error: {e}")
        await update.message.reply_text('Error performing search. Please try again later.')
    except Exception as e:
        logger.error(f"Error sending file: {e}")
        await update.message.reply_text('Error sending results. Please try again later.')

# Dashboard and other functions
async def dashboard(update: Update, context: CallbackContext):
    user_id = str(update.effective_user.id)
    
    if not is_logged_in(user_id):
        await update.message.reply_text('You need to login first. Use /login to access your account.')
        return
    
    users = load_users()
    credits = load_credits()
    username = users[user_id]['username']
    user_credits = credits.get(username, 0)
    
    await update.message.reply_text(
        f"📊 Your Dashboard\n\n"
        f"Username: {username}\n"
        f"Credits: {user_credits}\n"
        f"Searches Cost: {CREDITS_PER_SEARCH} credit per search\n\n"
        f"Use /s example.com to search for a domain."
    )

async def search_help(update: Update, context: CallbackContext):
    user_id = str(update.effective_user.id)
    
    if not is_logged_in(user_id):
        await update.message.reply_text('You need to login first. Use /login to access your account.')
        return
    
    await update.message.reply_text(
        'To search, use the following format:\n\n/s example.com\n\n'
        'Replace "example.com" with the domain you want to search for.'
    )

async def logout(update: Update, context: CallbackContext):
    user_id = str(update.effective_user.id)
    users = load_users()
    
    if user_id in users:
        users[user_id]['loggedIn'] = False
        save_users(users)
    
    keyboard = [
        ['User Login', 'Admin Login'],
        ['Register', 'Buy Credits']
    ]
    reply_markup = {'keyboard': keyboard, 'resize_keyboard': True, 'one_time_keyboard': True}
    await update.message.reply_text('You have been logged out.', reply_markup=reply_markup)

# Admin functions
async def add_user(update: Update, context: CallbackContext):
    user_id = str(update.effective_user.id)
    
    if not is_admin(user_id):
        await update.message.reply_text('This command is for administrators only.')
        return
    
    session = get_session(user_id)
    session['admin_action'] = 'add_user'
    await update.message.reply_text('Please enter the new username:')
    return ADD_USER_USERNAME

async def manage_credits(update: Update, context: CallbackContext):
    user_id = str(update.effective_user.id)
    
    if not is_admin(user_id):
        await update.message.reply_text('This command is for administrators only.')
        return
    
    session = get_session(user_id)
    session['admin_action'] = 'manage_credits'
    await update.message.reply_text('Please enter the username to manage credits:')
    return MANAGE_CREDITS_USER

async def user_list(update: Update, context: CallbackContext):
    user_id = str(update.effective_user.id)
    
    if not is_admin(user_id):
        await update.message.reply_text('This command is for administrators only.')
        return
    
    users = load_users()
    credits = load_credits()
    
    user_list_text = '📋 User List:\n\n'
    
    for uid, user_data in users.items():
        if not user_data.get('isAdmin', False):
            username = user_data.get('username', 'Unknown')
            user_credits = credits.get(username, 0)
            user_list_text += f"• {username}: {user_credits} credits\n"
    
    if user_list_text == '📋 User List:\n\n':
        user_list_text = 'No users found.'
    
    await update.message.reply_text(user_list_text)

# Admin action handlers
async def handle_add_user_username(update: Update, context: CallbackContext):
    session = get_session(update.effective_user.id)
    session['new_username'] = update.message.text
    await update.message.reply_text('Please enter the password for this user:')
    return ADD_USER_PASSWORD

async def handle_add_user_password(update: Update, context: CallbackContext):
    session = get_session(update.effective_user.id)
    username = session['new_username']
    password = update.message.text
    
    # Initialize credits for the new user
    credits = load_credits()
    credits[username] = 0  # Start with 0 credits
    save_credits(credits)
    
    await update.message.reply_text(
        f"User {username} has been added successfully with 0 credits.\n\n"
        'You can now manage their credits using the "Manage Credits" option.'
    )
    
    # Clear session
    session.clear()
    return ConversationHandler.END

async def handle_manage_credits_user(update: Update, context: CallbackContext):
    session = get_session(update.effective_user.id)
    session['target_username'] = update.message.text
    await update.message.reply_text('Enter the amount of credits to add (positive number) or subtract (negative number):')
    return MANAGE_CREDITS_AMOUNT

async def handle_manage_credits_amount(update: Update, context: CallbackContext):
    session = get_session(update.effective_user.id)
    username = session['target_username']
    
    try:
        credit_change = int(update.message.text)
    except ValueError:
        await update.message.reply_text('Please enter a valid number.')
        return MANAGE_CREDITS_AMOUNT
    
    credits = load_credits()
    current_credits = credits.get(username, 0)
    new_credits = current_credits + credit_change
    
    if new_credits < 0:
        await update.message.reply_text('Cannot reduce credits below 0.')
        return MANAGE_CREDITS_AMOUNT
    
    credits[username] = new_credits
    save_credits(credits)
    
    await update.message.reply_text(
        f"Credits updated for {username}:\n"
        f"Previous: {current_credits}\n"
        f"Change: {'+' if credit_change > 0 else ''}{credit_change}\n"
        f"New total: {new_credits}"
    )
    
    # Clear session
    session.clear()
    return ConversationHandler.END

# Cancel handler
async def cancel(update: Update, context: CallbackContext):
    session = get_session(update.effective_user.id)
    session.clear()
    await update.message.reply_text('Operation cancelled.')
    return ConversationHandler.END

def main():
    # Create the Updater and pass it your bot's token
    updater = Updater(BOT_TOKEN)
    
    # Get the dispatcher to register handlers
    dispatcher = updater.dispatcher
    
    # Command handlers
    dispatcher.add_handler(CommandHandler('start', start))
    dispatcher.add_handler(CommandHandler('login', login_command))
    dispatcher.add_handler(CommandHandler('s', search_command))
    
    # Message handlers for buttons
    dispatcher.add_handler(MessageHandler(Filters.regex('^User Login$'), user_login))
    dispatcher.add_handler(MessageHandler(Filters.regex('^Admin Login$'), admin_login))
    dispatcher.add_handler(MessageHandler(Filters.regex('^Register$'), register))
    dispatcher.add_handler(MessageHandler(Filters.regex('^Buy Credits$'), buy_credits))
    dispatcher.add_handler(MessageHandler(Filters.regex('^Back$'), back))
    dispatcher.add_handler(MessageHandler(Filters.regex('^Dashboard$'), dashboard))
    dispatcher.add_handler(MessageHandler(Filters.regex('^Search$'), search_help))
    dispatcher.add_handler(MessageHandler(Filters.regex('^Logout$'), logout))
    dispatcher.add_handler(MessageHandler(Filters.regex('^Add User$'), add_user))
    dispatcher.add_handler(MessageHandler(Filters.regex('^Manage Credits$'), manage_credits))
    dispatcher.add_handler(MessageHandler(Filters.regex('^User List$'), user_list))
    
    # User login conversation handler
    user_login_conv = ConversationHandler(
        entry_points=[MessageHandler(Filters.regex('^User Login$'), user_login)],
        states={
            LOGIN: [MessageHandler(Filters.text & ~Filters.command, handle_login_username)],
            PASSWORD: [MessageHandler(Filters.text & ~Filters.command, handle_login_password)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    # Admin login conversation handler
    admin_login_conv = ConversationHandler(
        entry_points=[MessageHandler(Filters.regex('^Admin Login$'), admin_login)],
        states={
            ADMIN_USERNAME_STATE: [MessageHandler(Filters.text & ~Filters.command, handle_admin_username)],
            ADMIN_PASSWORD_STATE: [MessageHandler(Filters.text & ~Filters.command, handle_admin_password)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    # Add user conversation handler
    add_user_conv = ConversationHandler(
        entry_points=[MessageHandler(Filters.regex('^Add User$'), add_user)],
        states={
            ADD_USER_USERNAME: [MessageHandler(Filters.text & ~Filters.command, handle_add_user_username)],
            ADD_USER_PASSWORD: [MessageHandler(Filters.text & ~Filters.command, handle_add_user_password)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    # Manage credits conversation handler
    manage_credits_conv = ConversationHandler(
        entry_points=[MessageHandler(Filters.regex('^Manage Credits$'), manage_credits)],
        states={
            MANAGE_CREDITS_USER: [MessageHandler(Filters.text & ~Filters.command, handle_manage_credits_user)],
            MANAGE_CREDITS_AMOUNT: [MessageHandler(Filters.text & ~Filters.command, handle_manage_credits_amount)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    # Add conversation handlers to dispatcher
    dispatcher.add_handler(user_login_conv)
    dispatcher.add_handler(admin_login_conv)
    dispatcher.add_handler(add_user_conv)
    dispatcher.add_handler(manage_credits_conv)
    
    # Start the Bot
    updater.start_polling()
    
    # Run the bot until you press Ctrl-C
    updater.idle()

if __name__ == '__main__':
    main()