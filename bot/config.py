# bot/config.py
import os
from dotenv import load_dotenv

load_dotenv()  # загружаем переменные из .env

class Settings:
    def __init__(self):
        self.bot_token = os.getenv("BOT_TOKEN")
        self.database_url = os.getenv("DATABASE_URL")
        # список ID админов через запятую
        self.admin_ids = [
            int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()
        ]

        if not self.bot_token:
            raise RuntimeError("BOT_TOKEN не задан в .env")
        if not self.database_url:
            raise RuntimeError("DATABASE_URL не задан в .env")

settings = Settings()
