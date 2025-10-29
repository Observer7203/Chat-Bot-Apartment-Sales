"""Keyboards for Telegram bot"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from src.localization.translations import get_text

class Keyboards:
    """Bot keyboards"""

    def language_selection(self) -> InlineKeyboardMarkup:
        """Language selection keyboard"""
        builder = InlineKeyboardBuilder()
        builder.row(
            InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang_ru"),
            InlineKeyboardButton(text="🇰🇿 Қазақша", callback_data="lang_kz")
        )
        return builder.as_markup()

    def main_menu(self, lang: str) -> InlineKeyboardMarkup:
        """Main menu keyboard"""
        builder = InlineKeyboardBuilder()

        # First row
        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'menu_about'),
                callback_data="menu_about"
            )
        )

        # Second row
        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'menu_layouts'),
                callback_data="menu_layouts"
            ),
            InlineKeyboardButton(
                text=get_text(lang, 'menu_payment'),
                callback_data="menu_payment"
            )
        )

        # Third row
        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'menu_deadline'),
                callback_data="menu_deadline"
            ),
            InlineKeyboardButton(
                text=get_text(lang, 'menu_request'),
                callback_data="menu_request"
            )
        )

        # Fourth row
        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'menu_promotions'),
                callback_data="menu_promotions"
            ),
            InlineKeyboardButton(
                text="🤖 ИИ-консультант",
                callback_data="menu_ai_chat"
            )
        )

        # Fifth row
        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'menu_language'),
                callback_data="menu_language"
            )
        )

        return builder.as_markup()

    def layouts_menu(self, lang: str) -> InlineKeyboardMarkup:
        """Layouts menu keyboard"""
        builder = InlineKeyboardBuilder()

        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'layout_1room'),
                callback_data="layout_1room"
            ),
            InlineKeyboardButton(
                text=get_text(lang, 'layout_2room'),
                callback_data="layout_2room"
            )
        )

        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'layout_3room'),
                callback_data="layout_3room"
            ),
            InlineKeyboardButton(
                text=get_text(lang, 'layout_penthouse'),
                callback_data="layout_penthouse"
            )
        )

        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'btn_back'),
                callback_data="main_menu"
            )
        )

        return builder.as_markup()

    def payment_menu(self, lang: str) -> InlineKeyboardMarkup:
        """Payment menu keyboard"""
        builder = InlineKeyboardBuilder()

        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'payment_installment'),
                callback_data="payment_installment"
            )
        )

        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'payment_mortgage'),
                callback_data="payment_mortgage"
            )
        )

        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'payment_full'),
                callback_data="payment_full"
            )
        )

        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'btn_back'),
                callback_data="main_menu"
            )
        )

        return builder.as_markup()

    def back_to_menu(self, lang: str) -> InlineKeyboardMarkup:
        """Back to menu keyboard"""
        builder = InlineKeyboardBuilder()
        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'btn_main_menu'),
                callback_data="main_menu"
            )
        )
        return builder.as_markup()

    def back_to_layouts(self, lang: str) -> InlineKeyboardMarkup:
        """Back to layouts keyboard"""
        builder = InlineKeyboardBuilder()
        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'btn_back'),
                callback_data="menu_layouts"
            ),
            InlineKeyboardButton(
                text=get_text(lang, 'btn_main_menu'),
                callback_data="main_menu"
            )
        )
        return builder.as_markup()

    def apartment_actions(self, lang: str) -> InlineKeyboardMarkup:
        """Apartment actions keyboard"""
        builder = InlineKeyboardBuilder()

        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'btn_leave_request'),
                callback_data="menu_request"
            )
        )

        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'btn_back'),
                callback_data="menu_layouts"
            ),
            InlineKeyboardButton(
                text=get_text(lang, 'btn_main_menu'),
                callback_data="main_menu"
            )
        )

        return builder.as_markup()

    def payment_actions(self, lang: str) -> InlineKeyboardMarkup:
        """Payment actions keyboard"""
        builder = InlineKeyboardBuilder()

        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'btn_leave_request'),
                callback_data="menu_request"
            )
        )

        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'btn_back'),
                callback_data="menu_payment"
            ),
            InlineKeyboardButton(
                text=get_text(lang, 'btn_main_menu'),
                callback_data="main_menu"
            )
        )

        return builder.as_markup()

    def cancel_button(self, lang: str) -> ReplyKeyboardMarkup:
        """Cancel button keyboard"""
        builder = ReplyKeyboardBuilder()
        builder.row(
            KeyboardButton(text=get_text(lang, 'btn_cancel'))
        )
        return builder.as_markup(resize_keyboard=True)

    def confirmation(self, lang: str) -> InlineKeyboardMarkup:
        """Confirmation keyboard"""
        builder = InlineKeyboardBuilder()
        builder.row(
            InlineKeyboardButton(
                text=get_text(lang, 'btn_yes'),
                callback_data="confirm_yes"
            ),
            InlineKeyboardButton(
                text=get_text(lang, 'btn_no'),
                callback_data="confirm_no"
            )
        )
        return builder.as_markup()

    def admin_menu(self) -> InlineKeyboardMarkup:
        """Admin menu keyboard"""
        builder = InlineKeyboardBuilder()

        builder.row(
            InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")
        )

        builder.row(
            InlineKeyboardButton(text="📨 Рассылка", callback_data="admin_broadcast")
        )

        builder.row(
            InlineKeyboardButton(text="📝 Заявки", callback_data="admin_applications")
        )

        builder.row(
            InlineKeyboardButton(text="🏠 Квартиры", callback_data="admin_apartments")
        )

        return builder.as_markup()

    def broadcast_confirmation(self) -> InlineKeyboardMarkup:
        """Broadcast confirmation keyboard"""
        builder = InlineKeyboardBuilder()
        builder.row(
            InlineKeyboardButton(text="✅ Отправить", callback_data="broadcast_confirm"),
            InlineKeyboardButton(text="❌ Отмена", callback_data="broadcast_cancel")
        )
        return builder.as_markup()