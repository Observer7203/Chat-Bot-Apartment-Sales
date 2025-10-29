"""Configuration module for AstoriaBot"""
import os
from typing import List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Main configuration class"""

    # Telegram Configuration
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    MANAGER_TELEGRAM_ID = os.getenv('MANAGER_TELEGRAM_ID')
    ADMIN_TELEGRAM_IDS = os.getenv('ADMIN_TELEGRAM_IDS', '').split(',')

    # Google Sheets Configuration
    GOOGLE_SHEETS_CREDENTIALS_FILE = os.getenv('GOOGLE_SHEETS_CREDENTIALS_FILE', 'credentials.json')
    GOOGLE_SHEETS_ID = os.getenv('GOOGLE_SHEETS_ID')
    GOOGLE_SHEETS_RANGE = os.getenv('GOOGLE_SHEETS_RANGE', 'Sheet1!A1:H100')

    # Database Configuration
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///astoria_bot.db')

    # Redis Configuration
    REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')

    # WhatsApp Configuration (Optional)
    WHATSAPP_API_URL = os.getenv('WHATSAPP_API_URL')
    WHATSAPP_API_TOKEN = os.getenv('WHATSAPP_API_TOKEN')
    WHATSAPP_PHONE_NUMBER_ID = os.getenv('WHATSAPP_PHONE_NUMBER_ID')

    # Application Settings
    DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LANGUAGE_DEFAULT = os.getenv('LANGUAGE_DEFAULT', 'ru')
    TIMEZONE = os.getenv('TIMEZONE', 'Asia/Almaty')

    # Media Storage
    MEDIA_PATH = os.getenv('MEDIA_PATH', './media')
    PLANNINGS_PATH = os.getenv('PLANNINGS_PATH', './media/plannings')

    # Webhook Configuration
    WEBHOOK_URL = os.getenv('WEBHOOK_URL')
    WEBHOOK_PATH = os.getenv('WEBHOOK_PATH', '/webhook')
    WEBAPP_HOST = os.getenv('WEBAPP_HOST', '0.0.0.0')
    WEBAPP_PORT = int(os.getenv('WEBAPP_PORT', 8080))

    # Bot Settings
    MAX_MESSAGE_LENGTH = 4096
    CACHE_TTL = 300  # Cache TTL in seconds (5 minutes)

    @classmethod
    def validate(cls):
        """Validate required configuration"""
        if not cls.TELEGRAM_BOT_TOKEN:
            raise ValueError("TELEGRAM_BOT_TOKEN is required")
        if not cls.MANAGER_TELEGRAM_ID:
            raise ValueError("MANAGER_TELEGRAM_ID is required")
        if not cls.GOOGLE_SHEETS_ID:
            raise ValueError("GOOGLE_SHEETS_ID is required")
        return True

config = Config()