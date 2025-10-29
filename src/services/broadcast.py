"""Broadcast service for sending messages to users"""
import asyncio
from typing import List, Optional
from datetime import datetime
import logging
from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

from src.database.models import User, Broadcast
from src.localization.translations import get_text

logger = logging.getLogger(__name__)

class BroadcastService:
    """Service for managing broadcasts"""

    def __init__(self, bot: Bot, db_session):
        self.bot = bot
        self.db = db_session

    async def send_broadcast(
        self,
        message_text: str,
        image_url: Optional[str] = None,
        target_users: Optional[List[str]] = None,
        admin_id: str = None
    ) -> dict:
        """Send broadcast to users"""

        # Create broadcast record
        broadcast = Broadcast(
            admin_id=admin_id,
            message=message_text,
            image_url=image_url,
            status='in_progress',
            created_at=datetime.utcnow()
        )
        self.db.add(broadcast)
        self.db.commit()

        # Get target users
        if target_users:
            users = self.db.query(User).filter(
                User.telegram_id.in_(target_users),
                User.is_active == True
            ).all()
        else:
            # Send to all active users
            users = self.db.query(User).filter(User.is_active == True).all()

        broadcast.total_users = len(users)
        self.db.commit()

        # Statistics
        sent_count = 0
        failed_count = 0
        failed_users = []

        # Send messages
        for user in users:
            try:
                if image_url:
                    # Send with image
                    await self.bot.send_photo(
                        user.telegram_id,
                        photo=image_url,
                        caption=message_text,
                        parse_mode="Markdown"
                    )
                else:
                    # Send text only
                    await self.bot.send_message(
                        user.telegram_id,
                        message_text,
                        parse_mode="Markdown"
                    )

                sent_count += 1

                # Small delay to avoid rate limiting
                await asyncio.sleep(0.05)

            except TelegramForbiddenError:
                # User blocked bot
                user.is_active = False
                self.db.commit()
                failed_count += 1
                failed_users.append(user.telegram_id)
                logger.warning(f"User {user.telegram_id} has blocked the bot")

            except TelegramBadRequest as e:
                failed_count += 1
                failed_users.append(user.telegram_id)
                logger.error(f"Failed to send to {user.telegram_id}: {e}")

            except Exception as e:
                failed_count += 1
                failed_users.append(user.telegram_id)
                logger.error(f"Unexpected error sending to {user.telegram_id}: {e}")

        # Update broadcast record
        broadcast.sent_count = sent_count
        broadcast.failed_count = failed_count
        broadcast.status = 'completed'
        broadcast.completed_at = datetime.utcnow()
        self.db.commit()

        return {
            'sent': sent_count,
            'failed': failed_count,
            'total': len(users),
            'failed_users': failed_users
        }

    async def send_targeted_broadcast(
        self,
        message_text: str,
        filter_criteria: dict,
        image_url: Optional[str] = None,
        admin_id: str = None
    ) -> dict:
        """Send broadcast to filtered users"""

        query = self.db.query(User).filter(User.is_active == True)

        # Apply filters
        if filter_criteria.get('language'):
            query = query.filter(User.language == filter_criteria['language'])

        if filter_criteria.get('has_application'):
            from src.database.models import Application
            user_ids_with_applications = self.db.query(Application.telegram_id).distinct().all()
            query = query.filter(User.telegram_id.in_([uid[0] for uid in user_ids_with_applications]))

        if filter_criteria.get('registered_after'):
            query = query.filter(User.created_at >= filter_criteria['registered_after'])

        users = query.all()
        target_user_ids = [user.telegram_id for user in users]

        return await self.send_broadcast(
            message_text,
            image_url,
            target_user_ids,
            admin_id
        )

    async def schedule_broadcast(
        self,
        message_text: str,
        scheduled_time: datetime,
        image_url: Optional[str] = None,
        target_users: Optional[List[str]] = None,
        admin_id: str = None
    ):
        """Schedule broadcast for later"""
        # This would integrate with APScheduler or similar
        # For now, just save to database
        broadcast = Broadcast(
            admin_id=admin_id,
            message=message_text,
            image_url=image_url,
            status='scheduled',
            created_at=scheduled_time,
            total_users=len(target_users) if target_users else 0
        )
        self.db.add(broadcast)
        self.db.commit()

        return broadcast.id

    async def send_personalized_broadcast(
        self,
        template: str,
        user_data: dict,
        image_url: Optional[str] = None,
        admin_id: str = None
    ) -> dict:
        """Send personalized messages to users"""

        sent_count = 0
        failed_count = 0

        for telegram_id, data in user_data.items():
            try:
                # Personalize message
                message = template.format(**data)

                if image_url:
                    await self.bot.send_photo(
                        telegram_id,
                        photo=image_url,
                        caption=message,
                        parse_mode="Markdown"
                    )
                else:
                    await self.bot.send_message(
                        telegram_id,
                        message,
                        parse_mode="Markdown"
                    )

                sent_count += 1
                await asyncio.sleep(0.05)

            except Exception as e:
                failed_count += 1
                logger.error(f"Failed to send personalized message to {telegram_id}: {e}")

        return {
            'sent': sent_count,
            'failed': failed_count,
            'total': len(user_data)
        }

    def get_broadcast_history(self, limit: int = 10) -> List[Broadcast]:
        """Get broadcast history"""
        return self.db.query(Broadcast)\
            .order_by(Broadcast.created_at.desc())\
            .limit(limit)\
            .all()

    def get_broadcast_stats(self, broadcast_id: int) -> Optional[Broadcast]:
        """Get broadcast statistics"""
        return self.db.query(Broadcast).filter(Broadcast.id == broadcast_id).first()