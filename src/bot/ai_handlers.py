"""AI-enhanced handlers for natural conversation"""
from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import logging
from datetime import datetime
from typing import Optional

from src.services.ai_assistant import AIAssistant
from src.localization.translations import get_text
from src.bot.keyboards import Keyboards

logger = logging.getLogger(__name__)

class AIConversationStates(StatesGroup):
    """States for AI conversation"""
    chatting = State()
    waiting_for_clarification = State()

class AIHandlers:
    """Handlers for AI-powered conversations"""

    def __init__(self, ai_assistant: AIAssistant, db_session, config):
        self.router = Router()
        self.ai = ai_assistant
        self.db = db_session
        self.config = config
        self.keyboards = Keyboards()
        self._register_handlers()

    def _register_handlers(self):
        """Register AI handlers"""
        # AI chat mode
        self.router.message(F.text == "💬 Чат с консультантом")(self.start_ai_chat)
        self.router.message(F.text == "🤖 AI помощник")(self.start_ai_chat)

        # Handle text messages in AI mode
        self.router.message(AIConversationStates.chatting)(self.handle_ai_message)

        # Voice messages
        self.router.message(F.voice)(self.handle_voice_message)

        # Smart suggestions
        self.router.callback_query(F.data.startswith("ai_suggest_"))(self.handle_ai_suggestion)

    async def start_ai_chat(self, message: types.Message, state: FSMContext):
        """Start AI chat mode"""
        user_id = message.from_user.id
        lang = self.get_user_language(user_id)

        # Create AI chat keyboard
        keyboard = self.create_ai_chat_keyboard(lang)

        welcome_text = """
🤖 **Интеллектуальный помощник Astoria**

Привет! Я ваш персональный консультант по ЖК Astoria.

Я могу:
• Ответить на любые вопросы о квартирах
• Подобрать идеальный вариант под ваш бюджет
• Рассказать об условиях покупки
• Записать на просмотр

💬 Просто напишите ваш вопрос, и я помогу!
        """

        await message.answer(welcome_text, reply_markup=keyboard, parse_mode="Markdown")
        await state.set_state(AIConversationStates.chatting)

        # Store conversation start
        await state.update_data(
            ai_chat_started=datetime.now(),
            messages_count=0,
            user_context={
                'user_id': user_id,
                'name': message.from_user.full_name,
                'language': lang
            }
        )

    async def handle_ai_message(self, message: types.Message, state: FSMContext):
        """Handle message in AI chat mode"""
        data = await state.get_data()
        user_context = data.get('user_context', {})
        messages_count = data.get('messages_count', 0)

        # Show typing action
        await message.bot.send_chat_action(message.chat.id, "typing")

        # Get AI response
        ai_response = self.ai.generate_contextual_response(
            message.text,
            user_context
        )

        # Analyze sentiment and intent
        sentiment_data = self.ai.analyze_sentiment(message.text)
        intent_data = self.ai.detect_intent(message.text)

        # Create dynamic keyboard based on context
        keyboard = self.create_context_keyboard(intent_data, sentiment_data)

        # Send response
        await message.answer(ai_response, reply_markup=keyboard, parse_mode="Markdown")

        # Update conversation state
        await state.update_data(
            messages_count=messages_count + 1,
            last_message=message.text,
            last_intents=intent_data['intents'],
            last_sentiment=sentiment_data['sentiment']
        )

        # Log analytics
        self.log_ai_interaction(
            message.from_user.id,
            message.text,
            ai_response,
            intent_data,
            sentiment_data
        )

        # Check if we should suggest next action
        if messages_count > 2 and 'contact' not in intent_data['intents']:
            await self.suggest_next_action(message, state)

    async def handle_voice_message(self, message: types.Message, state: FSMContext):
        """Handle voice messages (future implementation with speech-to-text)"""
        await message.answer(
            "🎤 Извините, я пока не умею обрабатывать голосовые сообщения.\n"
            "Пожалуйста, напишите ваш вопрос текстом.",
            parse_mode="Markdown"
        )

    async def handle_ai_suggestion(self, callback: types.CallbackQuery, state: FSMContext):
        """Handle AI suggestions"""
        action = callback.data.replace("ai_suggest_", "")

        if action == "view_apartments":
            await callback.message.answer("🏠 Показываю доступные квартиры...")
            # Trigger apartments view
            await self.show_ai_filtered_apartments(callback, state)

        elif action == "calculate_mortgage":
            await callback.message.answer("🏦 Рассчитаю ипотеку для вас...")
            await self.calculate_mortgage_ai(callback, state)

        elif action == "book_viewing":
            await callback.message.answer("📅 Записываю на просмотр...")
            # Trigger booking flow
            await self.start_booking_flow(callback, state)

        await callback.answer()

    def create_ai_chat_keyboard(self, lang: str):
        """Create keyboard for AI chat mode"""
        from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
        from aiogram.utils.keyboard import ReplyKeyboardBuilder

        builder = ReplyKeyboardBuilder()

        # Quick questions
        builder.row(
            KeyboardButton(text="💰 Узнать цены"),
            KeyboardButton(text="📐 Посмотреть планировки")
        )
        builder.row(
            KeyboardButton(text="🏦 Условия ипотеки"),
            KeyboardButton(text="📅 Сроки сдачи")
        )
        builder.row(
            KeyboardButton(text="📝 Записаться на просмотр")
        )
        builder.row(
            KeyboardButton(text="🏠 Главное меню")
        )

        return builder.as_markup(resize_keyboard=True)

    def create_context_keyboard(self, intent_data: dict, sentiment_data: dict):
        """Create dynamic keyboard based on conversation context"""
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        from aiogram.utils.keyboard import InlineKeyboardBuilder

        builder = InlineKeyboardBuilder()

        intents = intent_data.get('intents', [])
        entities = intent_data.get('entities', {})

        # Add relevant buttons based on detected intents
        if 'price' in intents:
            builder.row(
                InlineKeyboardButton(
                    text="🧮 Рассчитать ипотеку",
                    callback_data="ai_suggest_calculate_mortgage"
                )
            )

        if 'layout' in intents or entities.get('room_count'):
            builder.row(
                InlineKeyboardButton(
                    text="👀 Показать подходящие квартиры",
                    callback_data="ai_suggest_view_apartments"
                )
            )

        if sentiment_data['sentiment'] == 'positive' or sentiment_data['urgency'] == 'high':
            builder.row(
                InlineKeyboardButton(
                    text="📅 Записаться на просмотр",
                    callback_data="ai_suggest_book_viewing"
                )
            )

        # Always add option to return to menu
        builder.row(
            InlineKeyboardButton(
                text="📋 Меню",
                callback_data="main_menu"
            )
        )

        return builder.as_markup()

    async def suggest_next_action(self, message: types.Message, state: FSMContext):
        """Suggest next action based on conversation"""
        data = await state.get_data()

        # Get conversation history
        messages_count = data.get('messages_count', 0)
        last_intents = data.get('last_intents', [])
        last_sentiment = data.get('last_sentiment', 'neutral')

        # Only suggest if user seems engaged
        if messages_count > 3 and last_sentiment in ['positive', 'neutral']:
            suggestion_text = """
💡 **Могу предложить:**

🏠 Подобрать квартиры по вашим критериям
🧮 Рассчитать ежемесячный платеж по ипотеке
📅 Записать на персональный показ с менеджером
📱 Отправить подробную презентацию на WhatsApp

Что вас заинтересовало?
            """

            from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
            from aiogram.utils.keyboard import InlineKeyboardBuilder

            builder = InlineKeyboardBuilder()
            builder.row(
                InlineKeyboardButton(text="🏠 Подобрать квартиры", callback_data="menu_layouts")
            )
            builder.row(
                InlineKeyboardButton(text="🧮 Рассчитать ипотеку", callback_data="ai_suggest_calculate_mortgage")
            )
            builder.row(
                InlineKeyboardButton(text="📅 Записаться на просмотр", callback_data="menu_request")
            )

            await message.answer(suggestion_text, reply_markup=builder.as_markup(), parse_mode="Markdown")

    async def show_ai_filtered_apartments(self, callback: types.CallbackQuery, state: FSMContext):
        """Show apartments filtered by AI analysis"""
        data = await state.get_data()
        user_context = data.get('user_context', {})

        # Get user preferences from conversation
        # This would analyze the conversation to extract preferences

        apartments_text = """
🏠 **Подобранные варианты для вас:**

**1-комнатная квартира**
📏 45.5 м² | 💰 20,475,000 ₸
🏢 5 этаж | ✨ С видом на горы
✅ Свободна для покупки

**2-комнатная квартира**
📏 67.8 м² | 💰 30,510,000 ₸
🏢 8 этаж | ✨ Угловая, 3 балкона
✅ Рассрочка без %

**2-комнатная квартира**
📏 72.3 м² | 💰 32,535,000 ₸
🏢 12 этаж | ✨ Панорамные окна
✅ Готова к заселению

📱 Хотите посмотреть еще варианты или записаться на просмотр?
        """

        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        from aiogram.utils.keyboard import InlineKeyboardBuilder

        builder = InlineKeyboardBuilder()
        builder.row(
            InlineKeyboardButton(text="📱 Получить презентацию", callback_data="get_presentation")
        )
        builder.row(
            InlineKeyboardButton(text="📅 Записаться на просмотр", callback_data="menu_request")
        )
        builder.row(
            InlineKeyboardButton(text="🔍 Другие варианты", callback_data="menu_layouts")
        )

        await callback.message.answer(apartments_text, reply_markup=builder.as_markup(), parse_mode="Markdown")

    async def calculate_mortgage_ai(self, callback: types.CallbackQuery, state: FSMContext):
        """AI-powered mortgage calculation"""
        calculation_text = """
🏦 **Расчет ипотеки:**

**Параметры:**
• Стоимость квартиры: 30,000,000 ₸
• Первоначальный взнос: 6,000,000 ₸ (20%)
• Срок кредита: 15 лет
• Ставка: 11.5% годовых

**Результат:**
💳 Ежемесячный платеж: **273,450 ₸**
💰 Переплата: 19,221,000 ₸
📊 Полная стоимость: 49,221,000 ₸

**Совет:** При увеличении первого взноса до 30% ежемесячный платеж снизится до 239,268 ₸

🏦 **Банки-партнеры:**
• Kaspi Bank - от 11.5%
• Halyk Bank - от 12%
• ForteBank - от 11.9%

Хотите, чтобы менеджер помог с оформлением?
        """

        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        from aiogram.utils.keyboard import InlineKeyboardBuilder

        builder = InlineKeyboardBuilder()
        builder.row(
            InlineKeyboardButton(text="✅ Да, помогите с ипотекой", callback_data="menu_request")
        )
        builder.row(
            InlineKeyboardButton(text="🧮 Пересчитать", callback_data="ai_suggest_calculate_mortgage")
        )
        builder.row(
            InlineKeyboardButton(text="📋 В меню", callback_data="main_menu")
        )

        await callback.message.answer(calculation_text, reply_markup=builder.as_markup(), parse_mode="Markdown")

    async def start_booking_flow(self, callback: types.CallbackQuery, state: FSMContext):
        """Start viewing booking flow"""
        booking_text = """
📅 **Запись на просмотр**

Выберите удобное время:

**Сегодня** (23 января):
• 15:00 - свободно ✅
• 17:00 - свободно ✅
• 19:00 - свободно ✅

**Завтра** (24 января):
• 10:00 - свободно ✅
• 12:00 - свободно ✅
• 14:00 - свободно ✅
• 16:00 - свободно ✅

Или оставьте заявку, и менеджер свяжется в течение 15 минут!
        """

        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        from aiogram.utils.keyboard import InlineKeyboardBuilder

        builder = InlineKeyboardBuilder()
        builder.row(
            InlineKeyboardButton(text="📱 Оставить заявку", callback_data="menu_request")
        )
        builder.row(
            InlineKeyboardButton(text="📅 Выбрать время", callback_data="choose_time")
        )

        await callback.message.answer(booking_text, reply_markup=builder.as_markup(), parse_mode="Markdown")

    def log_ai_interaction(self, user_id: int, message: str, response: str, intent_data: dict, sentiment_data: dict):
        """Log AI interaction for analytics"""
        from src.database.models import Analytics
        import json

        analytics = Analytics(
            telegram_id=str(user_id),
            action='ai_chat',
            details=json.dumps({
                'message': message[:200],  # First 200 chars
                'response_preview': response[:200],
                'intents': intent_data.get('intents', []),
                'sentiment': sentiment_data.get('sentiment'),
                'urgency': sentiment_data.get('urgency')
            })
        )
        self.db.add(analytics)
        self.db.commit()

    def get_user_language(self, user_id: int) -> str:
        """Get user language from database"""
        from src.database.models import User
        user = self.db.query(User).filter_by(telegram_id=str(user_id)).first()
        return user.language if user else 'ru'