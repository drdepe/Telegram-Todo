#!/usr/bin/env python3
"""
Telegram Task Management Bot
A friendly bot to help you manage and track your tasks with positive reminders!
"""

import logging
import os
import sqlite3
from datetime import datetime, timedelta
from typing import Optional
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Database setup
DB_NAME = os.getenv("DB_PATH", "tasks.db")

# Emojis for positive messaging
EMOJIS = {
    "wave": "👋",
    "check": "✅",
    "star": "⭐",
    "fire": "🔥",
    "rocket": "🚀",
    "tada": "🎉",
    "clap": "👏",
    "heart": "❤️",
    "sun": "☀️",
    "moon": "🌙",
    "calendar": "📅",
    "list": "📋",
    "bell": "🔔",
    "trash": "🗑️",
    "plus": "➕",
    "done": "✨",
    "trophy": "🏆",
    "sparkles": "💫"
}


class TaskDatabase:
    """Handles all database operations for tasks"""
    
    def __init__(self, db_name: str = DB_NAME):
        self.db_name = db_name
        self.init_database()
    
    def init_database(self):
        """Initialize the database with tasks table"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task_text TEXT NOT NULL,
                reminder_timeframe TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_reminded TIMESTAMP,
                next_reminder TIMESTAMP,
                is_completed BOOLEAN DEFAULT 0,
                escalation_count INTEGER DEFAULT 0
            )
        ''')
        conn.commit()
        conn.close()
    
    def add_task(self, user_id: int, task_text: str, reminder_timeframe: str) -> int:
        """Add a new task for a user"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        
        # Calculate next reminder based on timeframe
        next_reminder = self._calculate_next_reminder(reminder_timeframe)
        
        cursor.execute('''
            INSERT INTO tasks (user_id, task_text, reminder_timeframe, next_reminder)
            VALUES (?, ?, ?, ?)
        ''', (user_id, task_text, reminder_timeframe, next_reminder))
        
        task_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return task_id
    
    def _calculate_next_reminder(self, timeframe: str) -> datetime:
        """Calculate the next reminder datetime based on timeframe"""
        now = datetime.now()
        timeframe_lower = timeframe.lower()
        
        if "day" in timeframe_lower or "daily" in timeframe_lower:
            return now + timedelta(days=1)
        elif "2 days" in timeframe_lower or "two days" in timeframe_lower:
            return now + timedelta(days=2)
        elif "week" in timeframe_lower or "weekly" in timeframe_lower:
            return now + timedelta(days=7)
        elif "month" in timeframe_lower or "monthly" in timeframe_lower:
            return now + timedelta(days=30)
        else:
            # Default to daily
            return now + timedelta(days=1)
    
    def get_tasks_for_today(self, user_id: int) -> list:
        """Get all tasks due today for a user"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        
        today = datetime.now().date()
        cursor.execute('''
            SELECT id, task_text, reminder_timeframe, escalation_count
            FROM tasks
            WHERE user_id = ? AND is_completed = 0
            AND (date(next_reminder) <= date('now') OR next_reminder IS NULL)
            ORDER BY escalation_count ASC, created_at ASC
        ''', (user_id,))
        
        tasks = cursor.fetchall()
        conn.close()
        return tasks
    
    def mark_task_done(self, user_id: int, task_id: int) -> bool:
        """Mark a task as completed"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE tasks
            SET is_completed = 1
            WHERE id = ? AND user_id = ? AND is_completed = 0
        ''', (task_id, user_id))
        
        success = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return success
    
    def remove_task(self, user_id: int, task_id: int) -> bool:
        """Remove a task"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        
        cursor.execute('''
            DELETE FROM tasks
            WHERE id = ? AND user_id = ?
        ''', (task_id, user_id))
        
        success = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return success
    
    def escalate_incomplete_tasks(self, user_id: int):
        """Move incomplete tasks to 2-day reminder cycle"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        
        # Get tasks that were due and not completed
        # Only escalate tasks that are NOT already in 2-day mode
        now = datetime.now()
        cursor.execute('''
            SELECT id FROM tasks
            WHERE user_id = ? AND is_completed = 0
            AND date(next_reminder) < date('now')
            AND reminder_timeframe != '2 days'
        ''', (user_id,))
        
        incomplete_tasks = cursor.fetchall()
        
        # Update them to 2-day reminder
        next_reminder = now + timedelta(days=2)
        for task_id_tuple in incomplete_tasks:
            cursor.execute('''
                UPDATE tasks
                SET reminder_timeframe = '2 days',
                    next_reminder = ?,
                    escalation_count = escalation_count + 1,
                    last_reminded = datetime('now')
                WHERE id = ?
            ''', (next_reminder, task_id_tuple[0]))
        
        # Also update next_reminder for tasks already in 2-day mode that are overdue
        cursor.execute('''
            SELECT id FROM tasks
            WHERE user_id = ? AND is_completed = 0
            AND date(next_reminder) < date('now')
            AND reminder_timeframe = '2 days'
        ''', (user_id,))
        
        overdue_2day_tasks = cursor.fetchall()
        for task_id_tuple in overdue_2day_tasks:
            cursor.execute('''
                UPDATE tasks
                SET next_reminder = ?,
                    last_reminded = datetime('now')
                WHERE id = ?
            ''', (next_reminder, task_id_tuple[0]))
        
        conn.commit()
        conn.close()
        return len(incomplete_tasks)
    
    def get_all_active_tasks(self, user_id: int) -> list:
        """Get all active (non-completed) tasks for a user"""
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, task_text, reminder_timeframe, next_reminder, escalation_count
            FROM tasks
            WHERE user_id = ? AND is_completed = 0
            ORDER BY created_at ASC
        ''', (user_id,))
        
        tasks = cursor.fetchall()
        conn.close()
        return tasks


# Initialize database
db = TaskDatabase()


def get_positive_message(action: str) -> str:
    """Get positive messages with emojis"""
    messages = {
        "welcome": f"{EMOJIS['wave']} Hey there! Welcome to your task management buddy! {EMOJIS['star']}",
        "task_added": f"{EMOJIS['check']} Great! I've added your task! {EMOJIS['rocket']}",
        "task_done": f"{EMOJIS['trophy']} Amazing work! Task marked as done! {EMOJIS['sparkles']}",
        "task_removed": f"{EMOJIS['trash']} Task removed successfully! {EMOJIS['check']}",
        "no_tasks": f"{EMOJIS['sun']} You're all caught up! No tasks for today! {EMOJIS['tada']}",
        "keep_going": f"{EMOJIS['fire']} Keep going! You're doing great! {EMOJIS['heart']}",
        "good_job": f"{EMOJIS['clap']} Good job staying on top of things! {EMOJIS['star']}"
    }
    return messages.get(action, f"{EMOJIS['star']} Great!")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command"""
    welcome_msg = f"{get_positive_message('welcome')}\n\n"
    welcome_msg += f"{EMOJIS['list']} Here's how to use me:\n"
    welcome_msg += f"• Add a task: Just send me a message like:\n"
    welcome_msg += f"  'Add task: Buy groceries every day'\n"
    welcome_msg += f"  'Add task: Review code weekly'\n"
    welcome_msg += f"• View today's tasks: /tasks\n"
    welcome_msg += f"• Mark task done: /done <task_id>\n"
    welcome_msg += f"• Remove task: /remove <task_id>\n"
    welcome_msg += f"• View all tasks: /all\n\n"
    welcome_msg += f"{EMOJIS['bell']} Reminder timeframes: 'every day', '2 days', 'week', 'month'"
    
    await update.message.reply_text(welcome_msg)


async def add_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle task addition"""
    user_id = update.effective_user.id
    message_text = update.message.text.lower()
    
    # Parse the task
    if "add task:" in message_text:
        task_part = message_text.split("add task:")[1].strip()
    elif message_text.startswith("/add"):
        if context.args:
            task_part = " ".join(context.args)
        else:
            await update.message.reply_text(
                f"{EMOJIS['plus']} Please provide a task!\n"
                f"Usage: /add <task> <timeframe>\n"
                f"Example: /add Buy groceries every day"
            )
            return
    else:
        task_part = message_text
    
    # Extract timeframe
    timeframes = ["every day", "daily", "2 days", "two days", "week", "weekly", "month", "monthly"]
    timeframe = "every day"  # default
    task_text = task_part
    
    for tf in timeframes:
        if tf in task_part:
            timeframe = tf
            task_text = task_part.replace(tf, "").strip()
            break
    
    if not task_text:
        await update.message.reply_text(
            f"{EMOJIS['list']} Please provide a task description!"
        )
        return
    
    task_id = db.add_task(user_id, task_text, timeframe)
    response = f"{get_positive_message('task_added')}\n\n"
    response += f"{EMOJIS['calendar']} Task #{task_id}: {task_text}\n"
    response += f"{EMOJIS['bell']} Reminder: {timeframe}"
    
    await update.message.reply_text(response)


async def list_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /tasks command - show today's tasks"""
    user_id = update.effective_user.id
    
    # Check and escalate incomplete tasks before showing today's tasks
    escalated_count = db.escalate_incomplete_tasks(user_id)
    
    tasks = db.get_tasks_for_today(user_id)
    
    if not tasks:
        if escalated_count > 0:
            await update.message.reply_text(
                f"{get_positive_message('no_tasks')}\n\n"
                f"{EMOJIS['bell']} Note: {escalated_count} overdue task(s) moved to 2-day reminders! {EMOJIS['heart']}"
            )
        else:
            await update.message.reply_text(get_positive_message('no_tasks'))
        return
    
    message = f"{EMOJIS['list']} {EMOJIS['sun']} Today's Tasks {EMOJIS['sun']}\n\n"
    
    for task_id, task_text, timeframe, escalation_count in tasks:
        escalation_emoji = ""
        escalation_note = ""
        if escalation_count > 0:
            escalation_emoji = f"{EMOJIS['bell']}"
            escalation_note = f" (reminder #{escalation_count + 1})"
        
        message += f"{EMOJIS['calendar']} #{task_id}: {task_text}\n"
        message += f"   {EMOJIS['bell']} {timeframe}{escalation_note}\n\n"
    
    if escalated_count > 0:
        message += f"{EMOJIS['bell']} {escalated_count} overdue task(s) moved to 2-day reminders! {EMOJIS['heart']}\n\n"
    
    message += f"{EMOJIS['fire']} {get_positive_message('keep_going')}\n"
    message += f"Use /done <task_id> to mark tasks as completed!"
    
    await update.message.reply_text(message)


async def mark_done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /done command"""
    user_id = update.effective_user.id
    
    if not context.args:
        await update.message.reply_text(
            f"{EMOJIS['check']} Please provide a task ID!\n"
            f"Usage: /done <task_id>"
        )
        return
    
    try:
        task_id = int(context.args[0])
        success = db.mark_task_done(user_id, task_id)
        
        if success:
            await update.message.reply_text(get_positive_message('task_done'))
        else:
            await update.message.reply_text(
                f"{EMOJIS['list']} Task not found or already completed! "
                f"Use /all to see your tasks."
            )
    except ValueError:
        await update.message.reply_text(
            f"{EMOJIS['list']} Please provide a valid task ID (number)!"
        )


async def remove_task(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /remove command"""
    user_id = update.effective_user.id
    
    if not context.args:
        await update.message.reply_text(
            f"{EMOJIS['trash']} Please provide a task ID!\n"
            f"Usage: /remove <task_id>"
        )
        return
    
    try:
        task_id = int(context.args[0])
        success = db.remove_task(user_id, task_id)
        
        if success:
            await update.message.reply_text(get_positive_message('task_removed'))
        else:
            await update.message.reply_text(
                f"{EMOJIS['list']} Task not found! Use /all to see your tasks."
            )
    except ValueError:
        await update.message.reply_text(
            f"{EMOJIS['list']} Please provide a valid task ID (number)!"
        )


async def list_all_tasks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /all command - show all active tasks"""
    user_id = update.effective_user.id
    tasks = db.get_all_active_tasks(user_id)
    
    if not tasks:
        await update.message.reply_text(
            f"{EMOJIS['tada']} No active tasks! You're all set! {EMOJIS['star']}"
        )
        return
    
    message = f"{EMOJIS['list']} {EMOJIS['star']} All Your Tasks {EMOJIS['star']}\n\n"
    
    for task_id, task_text, timeframe, next_reminder, escalation_count in tasks:
        escalation_emoji = ""
        escalation_note = ""
        if escalation_count > 0:
            escalation_emoji = f"{EMOJIS['bell']}"
            escalation_note = f" (escalated {escalation_count}x)"
        
        next_reminder_str = ""
        if next_reminder:
            try:
                reminder_date = datetime.fromisoformat(next_reminder) if isinstance(next_reminder, str) else next_reminder
                next_reminder_str = f"Next reminder: {reminder_date.strftime('%Y-%m-%d')}"
            except:
                next_reminder_str = ""
        
        message += f"{EMOJIS['calendar']} #{task_id}: {task_text}\n"
        message += f"   {EMOJIS['bell']} {timeframe}{escalation_note}\n"
        if next_reminder_str:
            message += f"   {next_reminder_str}\n"
        message += "\n"
    
    message += f"{EMOJIS['heart']} You've got this! {EMOJIS['rocket']}"
    
    await update.message.reply_text(message)


async def daily_reminder_check(context: ContextTypes.DEFAULT_TYPE):
    """Check and send reminders for tasks due"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Get all users with tasks due today that haven't been reminded today
    cursor.execute('''
        SELECT DISTINCT user_id
        FROM tasks
        WHERE is_completed = 0
        AND (date(next_reminder) <= date('now') OR next_reminder IS NULL)
        AND (last_reminded IS NULL OR date(last_reminded) < date('now'))
    ''')
    
    users = cursor.fetchall()
    conn.close()
    
    for user_tuple in users:
        user_id = user_tuple[0]
        tasks = db.get_tasks_for_today(user_id)
        
        if tasks:
            # Update last_reminded and next_reminder for all tasks shown
            now = datetime.now()
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            
            for task_id, task_text, timeframe, escalation_count in tasks:
                # Calculate next reminder based on current timeframe
                if "day" in timeframe.lower() or "daily" in timeframe.lower():
                    next_reminder = now + timedelta(days=1)
                elif "2 days" in timeframe.lower() or "two days" in timeframe.lower():
                    next_reminder = now + timedelta(days=2)
                elif "week" in timeframe.lower() or "weekly" in timeframe.lower():
                    next_reminder = now + timedelta(days=7)
                elif "month" in timeframe.lower() or "monthly" in timeframe.lower():
                    next_reminder = now + timedelta(days=30)
                else:
                    next_reminder = now + timedelta(days=1)
                
                cursor.execute('''
                    UPDATE tasks
                    SET last_reminded = datetime('now'),
                        next_reminder = ?
                    WHERE id = ?
                ''', (next_reminder, task_id))
            
            conn.commit()
            conn.close()
            
            # Determine greeting based on time
            hour = now.hour
            if 5 <= hour < 12:
                greeting = f"{EMOJIS['sun']} Good morning"
            elif 12 <= hour < 17:
                greeting = f"{EMOJIS['sun']} Good afternoon"
            elif 17 <= hour < 21:
                greeting = f"{EMOJIS['moon']} Good evening"
            else:
                greeting = f"{EMOJIS['moon']} Good evening"
            
            message = f"{EMOJIS['bell']} {greeting}! Here are your tasks for today! {EMOJIS['sun']}\n\n"
            
            for task_id, task_text, timeframe, escalation_count in tasks:
                escalation_note = ""
                if escalation_count > 0:
                    escalation_note = f" {EMOJIS['bell']} (reminder #{escalation_count + 1})"
                
                message += f"{EMOJIS['calendar']} #{task_id}: {task_text}\n"
                message += f"   {EMOJIS['bell']} {timeframe}{escalation_note}\n\n"
            
            message += f"{EMOJIS['fire']} You've got this! Use /done <task_id> when you complete a task! {EMOJIS['rocket']}"
            
            try:
                await context.bot.send_message(chat_id=user_id, text=message)
            except Exception as e:
                logger.error(f"Error sending reminder to user {user_id}: {e}")
        
        # Escalate incomplete tasks from previous days (only once per day)
        current_hour = datetime.now().hour
        if current_hour == 23:  # Run escalation check at 11 PM
            escalated_count = db.escalate_incomplete_tasks(user_id)
            if escalated_count > 0:
                try:
                    await context.bot.send_message(
                        chat_id=user_id,
                        text=f"{EMOJIS['bell']} {escalated_count} task(s) moved to 2-day reminders. Don't worry, we'll keep reminding you! {EMOJIS['heart']}"
                    )
                except Exception as e:
                    logger.error(f"Error sending escalation notice to user {user_id}: {e}")


def main():
    """Main function to run the bot"""
    # Get bot token from environment
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    
    if not bot_token:
        logger.error("TELEGRAM_BOT_TOKEN not found in environment variables!")
        logger.error("Please create a .env file with: TELEGRAM_BOT_TOKEN=your_token_here")
        return
    
    # Create application
    application = Application.builder().token(bot_token).build()
    
    # Register handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("tasks", list_tasks))
    application.add_handler(CommandHandler("done", mark_done))
    application.add_handler(CommandHandler("remove", remove_task))
    application.add_handler(CommandHandler("all", list_all_tasks))
    application.add_handler(CommandHandler("add", add_task))
    
    # Handle regular messages (for adding tasks)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, add_task))
    
    # Set up daily reminder job
    job_queue = application.job_queue
    if job_queue:
        # Check every hour for reminders
        job_queue.run_repeating(
            daily_reminder_check,
            interval=3600,  # 1 hour in seconds
            first=10  # Start after 10 seconds
        )
    
    # Start the bot
    logger.info(f"{EMOJIS['rocket']} Bot is starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()

