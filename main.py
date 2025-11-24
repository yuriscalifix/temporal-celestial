import os
from dotenv import load_dotenv
from app.bot.main import run_bot

if __name__ == "__main__":
    load_dotenv()
    run_bot()
