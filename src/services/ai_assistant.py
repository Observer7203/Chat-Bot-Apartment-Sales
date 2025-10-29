"""AI Assistant service for natural language processing"""
import openai
import logging
from typing import Dict, Any, Optional, List
import json
import re
from datetime import datetime

logger = logging.getLogger(__name__)

class AIAssistant:
    """AI-powered assistant for natural conversations"""

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-3.5-turbo"):
        """
        Initialize AI Assistant

        Args:
            api_key: OpenAI API key (optional, can use local models)
            model: Model to use for responses
        """
        self.api_key = api_key
        self.model = model
        self.use_openai = api_key is not None

        if self.use_openai:
            openai.api_key = api_key

        # Context about the real estate complex
        self.system_prompt = """
        Ты - виртуальный консультант по продажам в жилом комплексе Astoria в Алматы.

        Информация о ЖК Astoria:
        - Локация: г. Алматы, пр. Аль-Фараби
        - Типы квартир: 1-комнатные (от 45м²), 2-комнатные (от 65м²), 3-комнатные (от 85м²), Пентхаусы (от 120м²)
        - Цены: от 450,000₸ за м²
        - Условия оплаты: Рассрочка до 36 месяцев (первый взнос 30%), Ипотека от 11.5%, 100% оплата со скидкой 5%
        - Сроки сдачи: 1 очередь - IV квартал 2025, 2 очередь - II квартал 2026, 3 очередь - IV квартал 2026
        - Преимущества: Закрытая территория, подземный паркинг, детские площадки, панорамные виды

        Твои задачи:
        1. Дружелюбно и профессионально отвечать на вопросы клиентов
        2. Предоставлять точную информацию о квартирах и условиях
        3. Выявлять потребности клиента (бюджет, количество комнат, сроки)
        4. Мягко подводить к оставлению заявки на просмотр
        5. НЕ придумывать информацию, если чего-то не знаешь

        Стиль общения:
        - Дружелюбный и профессиональный
        - Используй "Вы" при обращении
        - Будь кратким, но информативным
        - Используй эмодзи умеренно (🏠 🔑 ✨ 📍)
        """

        # Intent patterns for understanding user queries
        self.intent_patterns = {
            'price': ['цен', 'стои', 'сколько', 'бюджет', 'price', 'баға'],
            'layout': ['планировк', 'комнат', 'площад', 'метр', 'layout', 'бөлме'],
            'payment': ['рассрочк', 'ипотек', 'оплат', 'кредит', 'төлем'],
            'location': ['где', 'адрес', 'располож', 'находит', 'местонахожд', 'орналас'],
            'deadline': ['когда', 'сдач', 'срок', 'готов', 'построй', 'мерзім'],
            'contact': ['заявк', 'звон', 'связ', 'встреч', 'просмотр', 'консультац'],
            'infrastructure': ['инфраструктур', 'парковк', 'детск', 'магазин', 'школ']
        }

        # Knowledge base for quick responses
        self.knowledge_base = {
            'price_1room': "1-комнатные квартиры от 45м² стоят от 20,250,000₸",
            'price_2room': "2-комнатные квартиры от 65м² стоят от 29,250,000₸",
            'price_3room': "3-комнатные квартиры от 85м² стоят от 38,250,000₸",
            'price_penthouse': "Пентхаусы от 120м² стоят от 54,000,000₸",
            'installment': "Рассрочка до 36 месяцев без процентов, первоначальный взнос от 30%",
            'mortgage': "Ипотека от партнерских банков под 11.5% годовых, первый взнос от 20%",
            'location': "ЖК Astoria находится по адресу: г. Алматы, пр. Аль-Фараби",
            'deadline_1': "1 очередь будет сдана в IV квартале 2025 года",
            'deadline_2': "2 очередь будет сдана во II квартале 2026 года",
            'deadline_3': "3 очередь будет сдана в IV квартале 2026 года",
        }

        # Conversation memory
        self.conversations = {}

    def detect_intent(self, message: str) -> Dict[str, Any]:
        """
        Detect user intent from message

        Args:
            message: User message

        Returns:
            Dictionary with detected intents and entities
        """
        message_lower = message.lower()
        detected_intents = []

        for intent, patterns in self.intent_patterns.items():
            if any(pattern in message_lower for pattern in patterns):
                detected_intents.append(intent)

        # Extract entities
        entities = {
            'room_count': None,
            'budget': None,
            'area': None
        }

        # Extract room count
        room_patterns = {
            '1': ['1-комн', 'одноком', '1 комн', 'студ'],
            '2': ['2-комн', 'двухком', '2 комн', 'двушк'],
            '3': ['3-комн', 'трехком', '3 комн', 'трешк'],
            'penthouse': ['пентхаус', 'penthouse']
        }

        for room_type, patterns in room_patterns.items():
            if any(pattern in message_lower for pattern in patterns):
                entities['room_count'] = room_type
                break

        # Extract budget (simple regex for numbers with optional currency)
        budget_match = re.search(r'(\d+[\d\s]*)(млн|миллион|тыс|тысяч)?', message_lower)
        if budget_match:
            number = int(budget_match.group(1).replace(' ', ''))
            multiplier = budget_match.group(2)
            if multiplier and 'млн' in multiplier or 'миллион' in multiplier:
                entities['budget'] = number * 1000000
            elif multiplier and 'тыс' in multiplier:
                entities['budget'] = number * 1000
            else:
                entities['budget'] = number

        return {
            'intents': detected_intents,
            'entities': entities,
            'confidence': len(detected_intents) > 0
        }

    def generate_contextual_response(self, message: str, user_context: Dict[str, Any]) -> str:
        """
        Generate contextual response based on user message and context

        Args:
            message: User message
            user_context: User context (history, preferences, etc.)

        Returns:
            Generated response
        """
        # Detect intent
        intent_data = self.detect_intent(message)
        intents = intent_data['intents']
        entities = intent_data['entities']

        # Build response based on intent
        response_parts = []

        if 'price' in intents:
            if entities['room_count']:
                room_key = f"price_{entities['room_count']}room"
                if room_key in self.knowledge_base:
                    response_parts.append(f"🏠 {self.knowledge_base[room_key]}")
            else:
                response_parts.append("💰 У нас есть квартиры от 20 до 120 млн тенге. Какое количество комнат Вас интересует?")

        if 'layout' in intents:
            response_parts.append("📐 У нас доступны 1, 2, 3-комнатные квартиры и роскошные пентхаусы. Могу показать планировки.")

        if 'payment' in intents:
            response_parts.append(f"💳 {self.knowledge_base['installment']}\n🏦 {self.knowledge_base['mortgage']}")

        if 'location' in intents:
            response_parts.append(f"📍 {self.knowledge_base['location']}")

        if 'deadline' in intents:
            deadlines = [self.knowledge_base['deadline_1'],
                        self.knowledge_base['deadline_2'],
                        self.knowledge_base['deadline_3']]
            response_parts.append("🏗 Сроки сдачи:\n" + "\n".join(f"• {d}" for d in deadlines))

        if 'contact' in intents:
            response_parts.append("📝 Отлично! Я могу записать Вас на просмотр. Нажмите кнопку 'Оставить заявку' ниже.")

        # If no specific intent detected, use AI or fallback
        if not response_parts:
            if self.use_openai:
                return self.generate_ai_response(message, user_context)
            else:
                return self.generate_fallback_response(message)

        # Add call-to-action if appropriate
        if len(intents) > 0 and 'contact' not in intents:
            response_parts.append("\n\n✨ Хотите записаться на персональный просмотр?")

        return "\n\n".join(response_parts)

    def generate_ai_response(self, message: str, user_context: Dict[str, Any]) -> str:
        """
        Generate response using OpenAI API

        Args:
            message: User message
            user_context: User context

        Returns:
            AI-generated response
        """
        try:
            # Prepare conversation history
            messages = [
                {"role": "system", "content": self.system_prompt}
            ]

            # Add conversation history if exists
            user_id = user_context.get('user_id')
            if user_id and user_id in self.conversations:
                messages.extend(self.conversations[user_id][-6:])  # Last 3 exchanges

            # Add current message
            messages.append({"role": "user", "content": message})

            # Generate response
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=messages,
                max_tokens=300,
                temperature=0.7,
                presence_penalty=0.3,
                frequency_penalty=0.3
            )

            ai_response = response.choices[0].message.content

            # Save to conversation history
            if user_id:
                if user_id not in self.conversations:
                    self.conversations[user_id] = []
                self.conversations[user_id].append({"role": "user", "content": message})
                self.conversations[user_id].append({"role": "assistant", "content": ai_response})

            return ai_response

        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return self.generate_fallback_response(message)

    def generate_fallback_response(self, message: str) -> str:
        """
        Generate fallback response when AI is not available

        Args:
            message: User message

        Returns:
            Fallback response
        """
        message_lower = message.lower()

        # Simple keyword-based responses
        if any(word in message_lower for word in ['привет', 'здравств', 'добр']):
            return "👋 Здравствуйте! Добро пожаловать в ЖК Astoria! Чем могу помочь?"

        elif any(word in message_lower for word in ['спасиб', 'благодар']):
            return "😊 Пожалуйста! Если у Вас возникнут вопросы, я всегда рад помочь!"

        elif '?' in message:
            return "🤔 Интересный вопрос! Давайте я подберу для Вас лучший вариант. Используйте меню ниже или опишите, что Вас интересует."

        else:
            return "📋 Я могу рассказать Вам о квартирах, ценах, условиях оплаты и записать на просмотр. Выберите интересующий раздел в меню или задайте вопрос!"

    def suggest_next_action(self, conversation_history: List[Dict], user_profile: Dict) -> Dict[str, Any]:
        """
        Suggest next action based on conversation

        Args:
            conversation_history: History of conversation
            user_profile: User profile data

        Returns:
            Suggested action with reasoning
        """
        # Analyze conversation
        mentioned_budget = False
        mentioned_rooms = False
        asked_about_viewing = False

        for msg in conversation_history:
            content = msg.get('content', '').lower()
            if any(word in content for word in ['бюджет', 'стои', 'цен']):
                mentioned_budget = True
            if any(word in content for word in ['комнат', 'планиров']):
                mentioned_rooms = True
            if any(word in content for word in ['просмотр', 'встреч', 'заявк']):
                asked_about_viewing = True

        # Suggest action
        if asked_about_viewing:
            return {
                'action': 'request_contact',
                'message': '📝 Отлично! Нажмите "Оставить заявку" чтобы записаться на просмотр.',
                'button': 'menu_request'
            }
        elif mentioned_budget and mentioned_rooms:
            return {
                'action': 'show_options',
                'message': '🏠 Покажу подходящие варианты!',
                'button': 'menu_layouts'
            }
        elif mentioned_budget:
            return {
                'action': 'ask_preferences',
                'message': '📐 Какое количество комнат Вас интересует?',
                'buttons': ['layout_1room', 'layout_2room', 'layout_3room']
            }
        else:
            return {
                'action': 'explore',
                'message': '📋 Расскажу подробнее о нашем комплексе!',
                'button': 'menu_about'
            }

    def personalize_message(self, template: str, user_data: Dict) -> str:
        """
        Personalize message template with user data

        Args:
            template: Message template
            user_data: User data for personalization

        Returns:
            Personalized message
        """
        personalized = template

        # Add user name if available
        if user_data.get('first_name'):
            personalized = f"{user_data['first_name']}, {personalized.lower()}"

        # Adjust based on user preferences
        if user_data.get('preferred_rooms'):
            room_count = user_data['preferred_rooms']
            personalized += f"\n\n🎯 Кстати, у нас есть отличные {room_count}-комнатные квартиры!"

        # Add time-based greeting
        hour = datetime.now().hour
        if 6 <= hour < 12:
            greeting = "Доброе утро! ☀️"
        elif 12 <= hour < 18:
            greeting = "Добрый день! 🌤"
        elif 18 <= hour < 23:
            greeting = "Добрый вечер! 🌙"
        else:
            greeting = "Доброй ночи! 🌃"

        if not user_data.get('returning_user'):
            personalized = f"{greeting} {personalized}"

        return personalized

    def analyze_sentiment(self, message: str) -> Dict[str, Any]:
        """
        Analyze sentiment of user message

        Args:
            message: User message

        Returns:
            Sentiment analysis results
        """
        positive_words = ['хорош', 'отлич', 'супер', 'класс', 'нрав', 'устраив', 'подход']
        negative_words = ['плох', 'дорог', 'не устраив', 'не подход', 'далек', 'маленьк']
        urgent_words = ['срочн', 'быстр', 'сегодня', 'завтра', 'сейчас']

        message_lower = message.lower()

        sentiment = 'neutral'
        urgency = 'normal'

        # Check sentiment
        positive_count = sum(1 for word in positive_words if word in message_lower)
        negative_count = sum(1 for word in negative_words if word in message_lower)

        if positive_count > negative_count:
            sentiment = 'positive'
        elif negative_count > positive_count:
            sentiment = 'negative'

        # Check urgency
        if any(word in message_lower for word in urgent_words):
            urgency = 'high'

        return {
            'sentiment': sentiment,
            'urgency': urgency,
            'confidence': 0.8 if positive_count + negative_count > 0 else 0.5
        }