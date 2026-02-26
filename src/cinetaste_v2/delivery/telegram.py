"""
CineTaste v2 Telegram Delivery

Delivers daily movie digests via Telegram Bot API.
Supports dry-run mode for testing and handles message length limits.
"""

import asyncio
import logging
from typing import List, Optional

from cinetaste_v2.domain.digest import DailyDigest
from cinetaste_v2.domain.movie import Movie, MovieCategory
from cinetaste_v2.formatting.dates import format_date_russian

logger = logging.getLogger(__name__)

# Telegram message length limit
TELEGRAM_MAX_MESSAGE_LENGTH = 4096


class TelegramDelivery:
    """
    Telegram delivery for daily movie digests.

    Supports:
    - Dry-run mode for testing (no actual API calls)
    - Message length limit handling (splits long messages)
    - Russian language formatting
    """

    def __init__(
        self, bot_token: str, chat_id: str, dry_run: bool = False
    ) -> None:
        """
        Initialize Telegram delivery.

        Args:
            bot_token: Telegram bot token
            chat_id: Target chat ID
            dry_run: If True, don't make actual API calls
        """
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.dry_run = dry_run
        self._session: Optional[object] = None

    def format_message(self, digest: DailyDigest) -> str:
        """
        Format a digest into a Telegram message.

        Args:
            digest: The daily digest to format

        Returns:
            Formatted message string in Russian
        """
        lines: List[str] = []

        # Header with date
        date_str = format_date_russian(digest.current_date)
        lines.append(f"🎬 *Афиша на {date_str}*")
        lines.append(f"📍 {digest.city}")
        lines.append("")

        # Movies showing today
        if digest.showing_today:
            lines.append("🎬 *Сегодня в кино:*")
            for movie in digest.showing_today:
                lines.append(self._format_movie(movie))
            lines.append("")

        # This week's movies
        if digest.this_week:
            lines.append("📅 *На этой неделе:*")
            for movie in digest.this_week:
                lines.append(self._format_movie(movie))
            lines.append("")

        # Next week's movies
        if digest.next_week:
            lines.append("📆 *На следующей неделе:*")
            for movie in digest.next_week:
                lines.append(self._format_movie(movie))
            lines.append("")

        # This month's movies
        if digest.this_month:
            lines.append("🗓 *В этом месяце:*")
            for movie in digest.this_month:
                lines.append(self._format_movie(movie))
            lines.append("")

        # High interest future movies
        if digest.future_high_interest:
            lines.append("⭐ *Ожидается скоро:*")
            for movie in digest.future_high_interest:
                lines.append(self._format_movie(movie))
            lines.append("")

        # If no movies at all
        if not any([
            digest.showing_today,
            digest.this_week,
            digest.next_week,
            digest.this_month,
            digest.future_high_interest,
        ]):
            lines.append("😔 Фильмов не найдено")

        # Statistics
        if digest.stats:
            lines.append("")
            lines.append("📊 *Статистика:*")
            total = digest.stats.get("total_movies", 0)
            must_see = digest.stats.get("must_see_count", 0)
            recommended = digest.stats.get("recommended_count", 0)
            lines.append(f"Всего: {total} | 🔥 Must See: {must_see} | ✅ Рекомендую: {recommended}")

        return "\n".join(lines)

    def _format_movie(self, movie: Movie) -> str:
        """
        Format a single movie for the message.

        Args:
            movie: Movie to format

        Returns:
            Formatted movie string
        """
        parts = []

        # Category badge
        category_badge = self._get_category_badge(movie.category)
        if category_badge:
            parts.append(category_badge)

        # Title with score
        title_part = f"*{movie.title}*"
        if movie.taste_score is not None:
            title_part += f" ({movie.taste_score:.1f})"
        parts.append(title_part)

        # Genres and duration
        info_parts = []
        if movie.genres:
            info_parts.append(", ".join(movie.genres[:3]))
        if movie.duration:
            info_parts.append(movie.duration_formatted)
        if info_parts:
            parts.append(f"  _{' | '.join(info_parts)}_")

        # Showtimes for today's movies
        if movie.showtimes:
            showtime_str = "  🕒 " + ", ".join(str(s) for s in movie.showtimes[:5])
            parts.append(showtime_str)

        # Why recommended
        if movie.why_recommended:
            parts.append(f"  💬 {movie.why_recommended}")

        return "\n".join(parts)

    def _get_category_badge(self, category: Optional[MovieCategory]) -> str:
        """Get emoji badge for movie category."""
        if category is None:
            return ""
        badges = {
            MovieCategory.MUST_SEE: "🔥",
            MovieCategory.RECOMMENDED: "✅",
            MovieCategory.MAYBE: "🤔",
            MovieCategory.AVOID: "❌",
        }
        return badges.get(category, "")

    async def send_digest(self, digest: DailyDigest) -> bool:
        """
        Send the digest via Telegram.

        Args:
            digest: The daily digest to send

        Returns:
            True if sent successfully, False otherwise
        """
        message = self.format_message(digest)
        parts = self._split_long_message(message)

        if self.dry_run:
            logger.info(f"[DRY RUN] Would send {len(parts)} message(s)")
            return True

        try:
            for i, part in enumerate(parts):
                success = await self._send_request(part)
                if not success:
                    logger.error(f"Failed to send message part {i + 1}/{len(parts)}")
                    return False
            logger.info(f"Successfully sent {len(parts)} message(s)")
            return True
        except Exception as e:
            logger.error(f"Error sending digest: {e}")
            return False

    async def _send_request(self, message: str) -> bool:
        """
        Send a single message to Telegram API.

        Args:
            message: Message text to send

        Returns:
            True if successful, False otherwise
        """
        import aiohttp

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": message,
            "parse_mode": "Markdown",
        }

        if self._session is None:
            self._session = aiohttp.ClientSession()

        try:
            async with self._session.post(url, json=payload) as response:
                if response.status == 200:
                    return True
                else:
                    error_text = await response.text()
                    logger.error(f"Telegram API error: {response.status} - {error_text}")
                    return False
        except Exception as e:
            logger.error(f"Request failed: {e}")
            raise

    def _split_long_message(self, message: str) -> List[str]:
        """
        Split a message into parts if it exceeds Telegram's length limit.

        Args:
            message: The message to potentially split

        Returns:
            List of message parts, each under 4096 characters
        """
        if len(message) <= TELEGRAM_MAX_MESSAGE_LENGTH:
            return [message]

        parts: List[str] = []
        remaining = message

        while remaining:
            if len(remaining) <= TELEGRAM_MAX_MESSAGE_LENGTH:
                parts.append(remaining)
                break

            # Find a good split point (newline preferred)
            split_point = TELEGRAM_MAX_MESSAGE_LENGTH

            # Try to split at a newline
            newline_pos = remaining.rfind("\n", 0, TELEGRAM_MAX_MESSAGE_LENGTH)
            if newline_pos > TELEGRAM_MAX_MESSAGE_LENGTH // 2:
                split_point = newline_pos + 1
            else:
                # Try to split at a space
                space_pos = remaining.rfind(" ", 0, TELEGRAM_MAX_MESSAGE_LENGTH)
                if space_pos > TELEGRAM_MAX_MESSAGE_LENGTH // 2:
                    split_point = space_pos + 1

            parts.append(remaining[:split_point])
            remaining = remaining[split_point:]

        return parts

    async def close(self) -> None:
        """Close the HTTP session if open."""
        if self._session is not None:
            await self._session.close()
            self._session = None
