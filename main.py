"""Main entry point for AstoriaBot"""
import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from loguru import logger

from src.config import config
from src.bot.handlers import BotHandlers
from src.bot.ai_handlers import AIHandlers
from src.services.google_sheets import GoogleSheetsService
from src.services.ai_assistant import AIAssistant
from src.database.models import init_db, get_session

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Configure loguru
logger.add(
    "logs/bot.log",
    rotation="1 day",
    retention="7 days",
    level=config.LOG_LEVEL
)

async def main():
    """Main function to start the bot"""
    try:
        # Validate configuration
        config.validate()

        # Initialize database
        logger.info("Initializing database...")
        engine = init_db(config.DATABASE_URL)
        db_session = get_session(engine)

        # Initialize Google Sheets service
        logger.info("Connecting to Google Sheets...")
        gs_service = GoogleSheetsService(
            config.GOOGLE_SHEETS_CREDENTIALS_FILE,
            config.GOOGLE_SHEETS_ID
        )

        # Initialize bot and dispatcher
        logger.info("Initializing bot...")
        bot = Bot(
            token=config.TELEGRAM_BOT_TOKEN,
            parse_mode=ParseMode.MARKDOWN
        )
        dp = Dispatcher(storage=MemoryStorage())

        # Initialize AI assistant (optional - works without API key too)
        ai_api_key = config.OPENAI_API_KEY if hasattr(config, 'OPENAI_API_KEY') else None
        ai_assistant = AIAssistant(api_key=ai_api_key)

        # Initialize handlers
        handlers = BotHandlers(gs_service, db_session, config)
        dp.include_router(handlers.router)

        # Initialize AI handlers
        ai_handlers = AIHandlers(ai_assistant, db_session, config)
        dp.include_router(ai_handlers.router)

        # Start webhook or polling based on config
        if config.WEBHOOK_URL:
            # Use webhook for production
            from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
            from aiohttp import web

            async def on_startup(bot: Bot) -> None:
                await bot.set_webhook(f"{config.WEBHOOK_URL}{config.WEBHOOK_PATH}")
                logger.info(f"Webhook set to {config.WEBHOOK_URL}{config.WEBHOOK_PATH}")

            # Create aiohttp app
            app = web.Application()
            webhook_requests_handler = SimpleRequestHandler(
                dispatcher=dp,
                bot=bot
            )
            webhook_requests_handler.register(app, path=config.WEBHOOK_PATH)
            setup_application(app, dp, bot=bot)

            # Configure startup
            dp.startup.register(on_startup)

            # Start webhook
            logger.info(f"Starting webhook on {config.WEBAPP_HOST}:{config.WEBAPP_PORT}")
            web.run_app(
                app,
                host=config.WEBAPP_HOST,
                port=config.WEBAPP_PORT
            )
        else:
            # Use polling for development
            logger.info("Starting bot in polling mode...")

            # Delete webhook if exists
            await bot.delete_webhook(drop_pending_updates=True)

            # Start polling
            await dp.start_polling(bot)

    except Exception as e:
        logger.error(f"Failed to start bot: {e}")
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())