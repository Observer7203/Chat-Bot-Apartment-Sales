"""Telegram bot handlers"""
from aiogram import Router, types, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from typing import Optional
import re
import logging
from datetime import datetime

from src.localization.translations import get_text
from src.services.google_sheets import GoogleSheetsService
from src.database.models import User, Application, Analytics
from src.bot.keyboards import Keyboards

logger = logging.getLogger(__name__)

# Define states
class ApplicationStates(StatesGroup):
    """States for application process"""
    waiting_for_name = State()
    waiting_for_phone = State()
    confirmation = State()

class BroadcastStates(StatesGroup):
    """States for broadcast"""
    waiting_for_message = State()
    waiting_for_image = State()
    confirmation = State()

class BotHandlers:
    """Main bot handlers"""

    def __init__(self, google_sheets_service: GoogleSheetsService, db_session, config):
        self.router = Router()
        self.gs_service = google_sheets_service
        self.db = db_session
        self.config = config
        self.keyboards = Keyboards()
        self._register_handlers()

    def _register_handlers(self):
        """Register all handlers"""
        # Start command
        self.router.message(CommandStart())(self.start_command)

        # Language selection
        self.router.callback_query(F.data.startswith("lang_"))(self.select_language)

        # Main menu handlers
        self.router.callback_query(F.data == "menu_about")(self.show_about)
        self.router.callback_query(F.data == "menu_layouts")(self.show_layouts_menu)
        self.router.callback_query(F.data == "menu_payment")(self.show_payment_menu)
        self.router.callback_query(F.data == "menu_deadline")(self.show_deadlines)
        self.router.callback_query(F.data == "menu_request")(self.start_application)
        self.router.callback_query(F.data == "menu_promotions")(self.show_promotions)
        self.router.callback_query(F.data == "menu_language")(self.change_language)
        self.router.callback_query(F.data == "main_menu")(self.show_main_menu)

        # Layout selection
        self.router.callback_query(F.data.startswith("layout_"))(self.show_apartments)

        # Payment options
        self.router.callback_query(F.data.startswith("payment_"))(self.show_payment_details)

        # Application process
        self.router.message(ApplicationStates.waiting_for_name)(self.process_name)
        self.router.message(ApplicationStates.waiting_for_phone)(self.process_phone)
        self.router.callback_query(ApplicationStates.confirmation)(self.process_confirmation)

        # Admin commands
        self.router.message(Command("admin"))(self.admin_panel)
        self.router.message(Command("stats"))(self.show_stats)
        self.router.message(Command("broadcast"))(self.start_broadcast)

        # Broadcast handlers
        self.router.message(BroadcastStates.waiting_for_message)(self.process_broadcast_message)
        self.router.message(BroadcastStates.waiting_for_image)(self.process_broadcast_image)
        self.router.callback_query(BroadcastStates.confirmation)(self.confirm_broadcast)

    def get_user_language(self, user_id: int) -> str:
        """Get user language from database"""
        user = self.db.query(User).filter_by(telegram_id=str(user_id)).first()
        return user.language if user else 'ru'

    def save_user(self, telegram_user: types.User, language: str = 'ru'):
        """Save or update user in database"""
        user = self.db.query(User).filter_by(telegram_id=str(telegram_user.id)).first()

        if not user:
            user = User(
                telegram_id=str(telegram_user.id),
                username=telegram_user.username,
                first_name=telegram_user.first_name,
                last_name=telegram_user.last_name,
                language=language
            )
            self.db.add(user)
        else:
            user.username = telegram_user.username
            user.first_name = telegram_user.first_name
            user.last_name = telegram_user.last_name
            user.updated_at = datetime.utcnow()

        self.db.commit()
        return user

    def log_analytics(self, user_id: int, action: str, details: str = None):
        """Log user analytics"""
        analytics = Analytics(
            telegram_id=str(user_id),
            action=action,
            details=details
        )
        self.db.add(analytics)
        self.db.commit()

    async def start_command(self, message: types.Message, state: FSMContext):
        """Handle /start command"""
        user = self.save_user(message.from_user)
        await state.clear()

        # Show language selection for new users
        existing_user = self.db.query(User).filter_by(telegram_id=str(message.from_user.id)).first()

        if not existing_user or not existing_user.language:
            await message.answer(
                "🌐 Please choose your language / Тілді таңдаңыз:",
                reply_markup=self.keyboards.language_selection()
            )
        else:
            lang = existing_user.language
            await message.answer(
                get_text(lang, 'welcome'),
                reply_markup=self.keyboards.main_menu(lang)
            )

        self.log_analytics(message.from_user.id, 'start_command')

    async def select_language(self, callback: types.CallbackQuery):
        """Handle language selection"""
        language = callback.data.replace("lang_", "")

        # Update user language
        user = self.db.query(User).filter_by(telegram_id=str(callback.from_user.id)).first()
        if user:
            user.language = language
            self.db.commit()
        else:
            self.save_user(callback.from_user, language)

        await callback.message.edit_text(
            get_text(language, 'language_selected')
        )
        await callback.message.answer(
            get_text(language, 'welcome'),
            reply_markup=self.keyboards.main_menu(language)
        )

        self.log_analytics(callback.from_user.id, 'language_selected', language)
        await callback.answer()

    async def show_main_menu(self, callback: types.CallbackQuery):
        """Show main menu"""
        lang = self.get_user_language(callback.from_user.id)
        await callback.message.edit_text(
            get_text(lang, 'main_menu'),
            reply_markup=self.keyboards.main_menu(lang)
        )
        await callback.answer()

    async def show_about(self, callback: types.CallbackQuery):
        """Show about information"""
        lang = self.get_user_language(callback.from_user.id)

        await callback.message.edit_text(
            get_text(lang, 'about_text'),
            reply_markup=self.keyboards.back_to_menu(lang),
            parse_mode="Markdown"
        )

        self.log_analytics(callback.from_user.id, 'view_about')
        await callback.answer()

    async def show_layouts_menu(self, callback: types.CallbackQuery):
        """Show layouts menu"""
        lang = self.get_user_language(callback.from_user.id)

        await callback.message.edit_text(
            get_text(lang, 'choose_layout'),
            reply_markup=self.keyboards.layouts_menu(lang)
        )

        self.log_analytics(callback.from_user.id, 'view_layouts_menu')
        await callback.answer()

    async def show_apartments(self, callback: types.CallbackQuery):
        """Show apartments by type"""
        lang = self.get_user_language(callback.from_user.id)
        apartment_type = callback.data.replace("layout_", "")

        # Get apartments from Google Sheets
        apartments = self.gs_service.get_apartments(apartment_type)

        if not apartments:
            await callback.message.edit_text(
                get_text(lang, 'no_apartments'),
                reply_markup=self.keyboards.back_to_layouts(lang)
            )
        else:
            # Show first 5 apartments
            text = f"🏠 {get_text(lang, f'layout_{apartment_type}')}\\n\\n"

            for apt in apartments[:5]:
                if apt['status'].lower() in ['свободна', 'available']:
                    text += get_text(
                        lang,
                        'apartment_info',
                        type=apt['type'],
                        area=apt['area'],
                        price_sqm=f"{apt['price_per_sqm']:,.0f}",
                        total_price=f"{apt['total_price']:,.0f}",
                        floor=apt['floor'],
                        status=apt['status']
                    )
                    text += "\\n---\\n\\n"

            await callback.message.edit_text(
                text,
                reply_markup=self.keyboards.apartment_actions(lang),
                parse_mode="Markdown"
            )

        self.log_analytics(callback.from_user.id, 'view_apartments', apartment_type)
        await callback.answer()

    async def show_payment_menu(self, callback: types.CallbackQuery):
        """Show payment menu"""
        lang = self.get_user_language(callback.from_user.id)

        await callback.message.edit_text(
            get_text(lang, 'payment_title'),
            reply_markup=self.keyboards.payment_menu(lang)
        )

        self.log_analytics(callback.from_user.id, 'view_payment_menu')
        await callback.answer()

    async def show_payment_details(self, callback: types.CallbackQuery):
        """Show payment details"""
        lang = self.get_user_language(callback.from_user.id)
        payment_type = callback.data.replace("payment_", "")

        text_key = f'payment_{payment_type}_text'
        await callback.message.edit_text(
            get_text(lang, text_key),
            reply_markup=self.keyboards.payment_actions(lang),
            parse_mode="Markdown"
        )

        self.log_analytics(callback.from_user.id, 'view_payment_details', payment_type)
        await callback.answer()

    async def show_deadlines(self, callback: types.CallbackQuery):
        """Show construction deadlines"""
        lang = self.get_user_language(callback.from_user.id)

        await callback.message.edit_text(
            get_text(lang, 'deadline_text'),
            reply_markup=self.keyboards.back_to_menu(lang),
            parse_mode="Markdown"
        )

        self.log_analytics(callback.from_user.id, 'view_deadlines')
        await callback.answer()

    async def start_application(self, callback: types.CallbackQuery, state: FSMContext):
        """Start application process"""
        lang = self.get_user_language(callback.from_user.id)

        await callback.message.edit_text(get_text(lang, 'request_start'))
        await callback.message.answer(
            get_text(lang, 'request_name'),
            reply_markup=self.keyboards.cancel_button(lang)
        )

        await state.set_state(ApplicationStates.waiting_for_name)
        await state.update_data(language=lang)

        self.log_analytics(callback.from_user.id, 'start_application')
        await callback.answer()

    async def process_name(self, message: types.Message, state: FSMContext):
        """Process application name"""
        data = await state.get_data()
        lang = data.get('language', 'ru')

        if message.text == get_text(lang, 'btn_cancel'):
            await state.clear()
            await message.answer(
                get_text(lang, 'request_cancelled'),
                reply_markup=self.keyboards.main_menu(lang)
            )
            return

        await state.update_data(name=message.text)
        await message.answer(
            get_text(lang, 'request_phone'),
            reply_markup=self.keyboards.cancel_button(lang)
        )
        await state.set_state(ApplicationStates.waiting_for_phone)

    async def process_phone(self, message: types.Message, state: FSMContext):
        """Process application phone"""
        data = await state.get_data()
        lang = data.get('language', 'ru')

        if message.text == get_text(lang, 'btn_cancel'):
            await state.clear()
            await message.answer(
                get_text(lang, 'request_cancelled'),
                reply_markup=self.keyboards.main_menu(lang)
            )
            return

        # Validate phone number
        phone = re.sub(r'[^0-9+]', '', message.text)
        if len(phone) < 10:
            await message.answer(
                get_text(lang, 'invalid_phone'),
                reply_markup=self.keyboards.cancel_button(lang)
            )
            return

        await state.update_data(phone=phone)

        # Show confirmation
        await message.answer(
            get_text(lang, 'request_confirm', name=data['name'], phone=phone),
            reply_markup=self.keyboards.confirmation(lang)
        )
        await state.set_state(ApplicationStates.confirmation)

    async def process_confirmation(self, callback: types.CallbackQuery, state: FSMContext):
        """Process application confirmation"""
        data = await state.get_data()
        lang = data.get('language', 'ru')

        if callback.data == 'confirm_yes':
            # Save application to database
            application = Application(
                telegram_id=str(callback.from_user.id),
                user_id=callback.from_user.id,
                name=data['name'],
                phone=data['phone'],
                apartment_type=data.get('apartment_type', ''),
                status='new'
            )
            self.db.add(application)
            self.db.commit()

            # Add to Google Sheets
            self.gs_service.add_application({
                'id': application.id,
                'name': data['name'],
                'phone': data['phone'],
                'telegram_id': str(callback.from_user.id),
                'username': callback.from_user.username,
                'apartment_type': data.get('apartment_type', '')
            })

            # Notify manager
            await self.notify_manager(application, callback.from_user)

            await callback.message.edit_text(get_text(lang, 'request_success'))
            await callback.message.answer(
                get_text(lang, 'main_menu'),
                reply_markup=self.keyboards.main_menu(lang)
            )

            self.log_analytics(callback.from_user.id, 'application_completed')
        else:
            await callback.message.edit_text(get_text(lang, 'request_cancelled'))
            await callback.message.answer(
                get_text(lang, 'main_menu'),
                reply_markup=self.keyboards.main_menu(lang)
            )

        await state.clear()
        await callback.answer()

    async def notify_manager(self, application: Application, user: types.User):
        """Send notification to manager"""
        from aiogram import Bot
        bot = Bot(token=self.config.TELEGRAM_BOT_TOKEN)

        text = get_text(
            'ru',
            'new_request',
            name=application.name,
            phone=application.phone,
            date=application.created_at.strftime('%Y-%m-%d %H:%M'),
            interest=application.apartment_type or 'Не указано'
        )

        try:
            await bot.send_message(
                self.config.MANAGER_TELEGRAM_ID,
                text,
                parse_mode="Markdown"
            )
        except Exception as e:
            logger.error(f"Failed to notify manager: {e}")

    async def show_promotions(self, callback: types.CallbackQuery):
        """Show promotions"""
        lang = self.get_user_language(callback.from_user.id)

        promotions = self.gs_service.get_promotions()

        if not promotions:
            text = "🎁 Акции временно недоступны"
        else:
            text = "🎁 **Актуальные акции:**\\n\\n"
            for promo in promotions:
                text += f"📌 **{promo['title']}**\\n"
                text += f"{promo['description']}\\n"
                if promo['discount']:
                    text += f"💰 Скидка: {promo['discount']}\\n"
                text += "\\n"

        await callback.message.edit_text(
            text,
            reply_markup=self.keyboards.back_to_menu(lang),
            parse_mode="Markdown"
        )

        self.log_analytics(callback.from_user.id, 'view_promotions')
        await callback.answer()

    async def change_language(self, callback: types.CallbackQuery):
        """Change language"""
        await callback.message.edit_text(
            "🌐 Please choose your language / Тілді таңдаңыз:",
            reply_markup=self.keyboards.language_selection()
        )
        await callback.answer()

    # Admin functions
    async def admin_panel(self, message: types.Message):
        """Show admin panel"""
        if str(message.from_user.id) not in self.config.ADMIN_TELEGRAM_IDS:
            return

        text = "👨‍💼 **Админ панель**\\n\\n"
        text += "Доступные команды:\\n"
        text += "/stats - Статистика\\n"
        text += "/broadcast - Рассылка\\n"

        await message.answer(text, parse_mode="Markdown")

    async def show_stats(self, message: types.Message):
        """Show statistics"""
        if str(message.from_user.id) not in self.config.ADMIN_TELEGRAM_IDS:
            return

        stats = self.gs_service.get_apartment_stats()
        users_count = self.db.query(User).count()
        applications_count = self.db.query(Application).count()

        text = "📊 **Статистика**\\n\\n"
        text += f"👥 Пользователей: {users_count}\\n"
        text += f"📝 Заявок: {applications_count}\\n\\n"
        text += f"🏠 **Квартиры:**\\n"
        text += f"Всего: {stats.get('total', 0)}\\n"
        text += f"Свободно: {stats.get('available', 0)}\\n"
        text += f"В резерве: {stats.get('reserved', 0)}\\n"
        text += f"Продано: {stats.get('sold', 0)}\\n"

        await message.answer(text, parse_mode="Markdown")

    async def start_broadcast(self, message: types.Message, state: FSMContext):
        """Start broadcast"""
        if str(message.from_user.id) not in self.config.ADMIN_TELEGRAM_IDS:
            return

        await message.answer("📨 Введите текст рассылки:")
        await state.set_state(BroadcastStates.waiting_for_message)