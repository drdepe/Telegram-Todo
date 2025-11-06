# 📋 Telegram Task Management Bot

A friendly and positive Telegram bot to help you manage your tasks with smart reminders and auto-escalation! 🚀

## ✨ Features

- ✅ **Add Tasks** with reminder timeframes (every day, 2 days, week, month)
- 🗑️ **Remove Tasks** by ID
- 📅 **View Today's Tasks** with `/tasks` command
- 🔄 **Auto-escalation**: Incomplete tasks automatically become 2-day reminders
- ✅ **Mark Tasks Done** by task number/ID
- 😊 **Positive Messages** and emojis throughout the app
- 🐳 **Dockerized** for easy deployment

## 🚀 Quick Start

### Prerequisites

1. A Telegram account
2. Docker and Docker Compose installed
3. A Telegram bot token (get it from [@BotFather](https://t.me/BotFather))

### Setup

1. **Get your bot token:**
   - Open Telegram and search for [@BotFather](https://t.me/BotFather)
   - Send `/newbot` and follow the instructions
   - Copy the token you receive

2. **Configure the bot:**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and add your bot token:
   ```
   TELEGRAM_BOT_TOKEN=your_actual_token_here
   ```

3. **Run with Docker:**
   ```bash
   docker-compose up -d
   ```

4. **Start chatting:**
   - Find your bot on Telegram (search for the username you gave it)
   - Send `/start` to begin!

## 📖 Usage

### Commands

- `/start` - Welcome message and instructions
- `/tasks` - View today's tasks
- `/all` - View all active tasks
- `/done <task_id>` - Mark a task as completed
- `/remove <task_id>` - Remove a task
- `/add <task> <timeframe>` - Add a new task

### Adding Tasks

You can add tasks in two ways:

1. **Using the /add command:**
   ```
   /add Buy groceries every day
   /add Review code weekly
   /add Pay bills monthly
   ```

2. **By sending a message:**
   ```
   Add task: Buy groceries every day
   Add task: Review code weekly
   ```

### Reminder Timeframes

- `every day` or `daily` - Remind every day
- `2 days` or `two days` - Remind every 2 days
- `week` or `weekly` - Remind weekly
- `month` or `monthly` - Remind monthly

### Example Flow

1. **Add a task:**
   ```
   /add Exercise every day
   ```
   Bot responds: ✅ Great! I've added your task! 🚀

2. **View today's tasks:**
   ```
   /tasks
   ```
   Bot shows all tasks due today

3. **Complete a task:**
   ```
   /done 1
   ```
   Bot responds: 🏆 Amazing work! Task marked as done! ✨

4. **If you don't complete a task:**
   - The bot automatically escalates it to a 2-day reminder
   - You'll get reminders every 2 days until completed

## 🐳 Docker Commands

### Start the bot:
```bash
docker-compose up -d
```

### View logs:
```bash
docker-compose logs -f
```

### Stop the bot:
```bash
docker-compose down
```

### Restart the bot:
```bash
docker-compose restart
```

## 📁 Project Structure

```
.
├── bot.py              # Main bot application
├── requirements.txt    # Python dependencies
├── Dockerfile         # Docker image definition
├── docker-compose.yml # Docker Compose configuration
├── .env.example       # Environment variables template
├── .env              # Your actual environment variables (create this)
├── tasks.db          # SQLite database (created automatically)
└── README.md         # This file
```

## 🔧 Development

### Run without Docker:

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set up environment:
   ```bash
   cp .env.example .env
   # Edit .env with your token
   ```

3. Run the bot:
   ```bash
   python bot.py
   ```

## 📝 Notes

- The bot uses SQLite database to store tasks
- Tasks are user-specific (each user has their own task list)
- Incomplete tasks automatically escalate to 2-day reminders
- The bot checks for reminders every hour
- All data is stored locally in `tasks.db`

## 🎉 Enjoy!

Have fun managing your tasks with positive vibes! 🌟

