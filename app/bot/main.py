import os
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler, MessageHandler, filters
from app.services.messages.langgraph import MessageService

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

service = MessageService()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    # Trigger initial greeting
    result = await service.process_message(user_id, "")
    if result.get("reply"):
        await context.bot.send_message(chat_id=update.effective_chat.id, text=result["reply"])

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text
    
    try:
        result = await service.process_message(user_id, text)
        
        if result.get("reply"):
            await context.bot.send_message(chat_id=update.effective_chat.id, text=result["reply"])
            
        if result.get("event") == "assign_to_manager":
            meta = result.get("metadata", {})
            logging.info(f"MANAGER ASSIGNMENT: {meta}")
            await context.bot.send_message(chat_id=update.effective_chat.id, text="[SYSTEM] Order sent to manager.")
            
    except Exception as e:
        logging.error(f"Error: {e}", exc_info=True)
        await context.bot.send_message(chat_id=update.effective_chat.id, text="Error occurred.")

def run_bot():
    token = os.getenv("TELEGRAM_TOKEN")
    if not token:
        print("Error: TELEGRAM_TOKEN not found.")
        return

    application = ApplicationBuilder().token(token).build()
    application.add_handler(CommandHandler('start', start))
    application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message))
    
    print("Bot is running...")
    application.run_polling()

if __name__ == "__main__":
    run_bot()
