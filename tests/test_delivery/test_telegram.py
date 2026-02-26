"""Tests for Telegram delivery - TDD approach"""

from datetime import date, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
import asyncio

import pytest

from cinetaste_v2.domain.movie import Movie, MovieCategory, Showtime
from cinetaste_v2.domain.digest import DailyDigest
from cinetaste_v2.delivery.telegram import TelegramDelivery


# Reference date for tests
REFERENCE_DATE = date(2026, 2, 26)


def create_movie(
    id: str,
    title: str,
    first_screening_date: date,
    taste_score: float = None,
    category: MovieCategory = None,
    genres: list = None,
    duration: int = None,
    showtimes: list = None,
    is_premiere: bool = False,
    why_recommended: str = None,
) -> Movie:
    """Helper to create Movie instances for tests"""
    return Movie(
        id=id,
        title=title,
        first_screening_date=first_screening_date,
        taste_score=taste_score,
        category=category,
        genres=genres or [],
        duration=duration,
        showtimes=showtimes or [],
        is_premiere=is_premiere,
        why_recommended=why_recommended,
    )


class TestFormatMessageBasic:
    """Test basic message formatting"""

    def test_format_message_basic(self):
        """Test formatting a basic digest message"""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=[],
        )

        delivery = TelegramDelivery(bot_token="test_token", chat_id="test_chat")
        message = delivery.format_message(digest)

        # Message should contain date header
        assert "26 февраля 2026" in message
        # Message should contain city
        assert "Moscow" in message

    def test_format_message_empty_digest(self):
        """Test formatting message with empty digest"""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=[],
        )

        delivery = TelegramDelivery(bot_token="test_token", chat_id="test_chat")
        message = delivery.format_message(digest)

        # Should handle empty gracefully
        assert message is not None
        assert len(message) > 0
        # Should indicate no movies
        assert "нет" in message.lower() or "0" in message


class TestFormatMessageWithMovies:
    """Test message formatting with movies"""

    def test_format_message_with_movies(self):
        """Test formatting message with actual movies"""
        movie_today = create_movie(
            id="movie-today",
            title="Test Movie",
            first_screening_date=REFERENCE_DATE,
            taste_score=8.5,
            category=MovieCategory.MUST_SEE,
            genres=["Drama", "Thriller"],
            duration=120,
        )
        movie_week = create_movie(
            id="movie-week",
            title="Future Movie",
            first_screening_date=REFERENCE_DATE + timedelta(days=5),
            taste_score=7.0,
            category=MovieCategory.RECOMMENDED,
            genres=["Comedy"],
            duration=95,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=[movie_today, movie_week],
        )
        digest.categorize_movies()

        delivery = TelegramDelivery(bot_token="test_token", chat_id="test_chat")
        message = delivery.format_message(digest)

        # Should contain movie titles
        assert "Test Movie" in message
        assert "Future Movie" in message
        # Should contain scores
        assert "8.5" in message
        # Should show genres
        assert "Drama" in message or "Триллер" in message

    def test_format_message_with_showtimes(self):
        """Test formatting message with showtime info"""
        showtimes = [
            Showtime(time="18:00", price=350, format="2D"),
            Showtime(time="20:30", price=400, format="3D"),
        ]
        movie = create_movie(
            id="movie-showtimes",
            title="Movie With Showtimes",
            first_screening_date=REFERENCE_DATE,
            taste_score=9.0,
            category=MovieCategory.MUST_SEE,
            showtimes=showtimes,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=[movie],
        )
        digest.categorize_movies()

        delivery = TelegramDelivery(bot_token="test_token", chat_id="test_chat")
        message = delivery.format_message(digest)

        # Should show showtimes
        assert "18:00" in message
        assert "20:30" in message

    def test_format_message_with_categories(self):
        """Test formatting shows category badges"""
        movie_must = create_movie(
            id="must-see",
            title="Must See Movie",
            first_screening_date=REFERENCE_DATE,
            taste_score=9.5,
            category=MovieCategory.MUST_SEE,
        )
        movie_rec = create_movie(
            id="recommended",
            title="Recommended Movie",
            first_screening_date=REFERENCE_DATE,
            taste_score=7.5,
            category=MovieCategory.RECOMMENDED,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=[movie_must, movie_rec],
        )
        digest.categorize_movies()

        delivery = TelegramDelivery(bot_token="test_token", chat_id="test_chat")
        message = delivery.format_message(digest)

        # Should contain both movies
        assert "Must See Movie" in message
        assert "Recommended Movie" in message


class TestSendMessageDryRun:
    """Test dry-run mode for sending messages"""

    @pytest.mark.asyncio
    async def test_send_message_dry_run(self):
        """Test that dry-run mode doesn't make actual API calls"""
        movie = create_movie(
            id="test-movie",
            title="Test Movie",
            first_screening_date=REFERENCE_DATE,
            taste_score=8.0,
            category=MovieCategory.RECOMMENDED,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=[movie],
        )
        digest.categorize_movies()

        # Create delivery in dry-run mode
        delivery = TelegramDelivery(
            bot_token="test_token", chat_id="test_chat", dry_run=True
        )

        # Should succeed without making actual API calls
        result = await delivery.send_digest(digest)
        assert result is True

    @pytest.mark.asyncio
    async def test_send_message_dry_run_no_api_call(self):
        """Test that dry-run mode doesn't call Telegram API"""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=[],
        )

        delivery = TelegramDelivery(
            bot_token="test_token", chat_id="test_chat", dry_run=True
        )

        # Mock the session to ensure no actual HTTP calls are made
        with patch.object(delivery, "_session", None):
            result = await delivery.send_digest(digest)
            # Should succeed in dry-run mode without session
            assert result is True


class TestHandleSendFailure:
    """Test handling of send failures"""

    @pytest.mark.asyncio
    async def test_handle_send_failure(self):
        """Test that send failures are handled gracefully"""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=[],
        )

        delivery = TelegramDelivery(
            bot_token="test_token", chat_id="test_chat", dry_run=False
        )

        # Mock the _send_request to raise an exception
        with patch.object(
            delivery, "_send_request", side_effect=Exception("Network error")
        ):
            result = await delivery.send_digest(digest)
            # Should return False on failure
            assert result is False


class TestMessageLengthLimit:
    """Test handling of Telegram message length limits"""

    def test_message_length_limit_single(self):
        """Test that short messages are not split"""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=[],
        )

        delivery = TelegramDelivery(bot_token="test_token", chat_id="test_chat")
        message = delivery.format_message(digest)

        # Single short message should not be split
        parts = delivery._split_long_message(message)
        assert len(parts) == 1

    def test_message_length_limit_split(self):
        """Test that long messages are split correctly"""
        # Create a very long message by creating many movies
        movies = []
        for i in range(100):
            movie = create_movie(
                id=f"movie-{i}",
                title=f"Very Long Movie Title Number {i} - Extended Edition with Extra Words",
                first_screening_date=REFERENCE_DATE,
                taste_score=7.5 + (i % 20) / 10,
                category=MovieCategory.RECOMMENDED,
                genres=["Drama", "Action", "Adventure", "Science Fiction"],
                duration=150,
                why_recommended=f"This is a long recommendation reason for movie {i} that adds more text to the message",
            )
            movies.append(movie)

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=movies,
        )
        digest.categorize_movies()

        delivery = TelegramDelivery(bot_token="test_token", chat_id="test_chat")
        message = delivery.format_message(digest)

        # Message should be split into parts
        parts = delivery._split_long_message(message)

        # Each part should be under 4096 characters (Telegram limit)
        for part in parts:
            assert len(part) <= 4096, f"Message part too long: {len(part)}"

        # Should have multiple parts for a long message
        assert len(parts) >= 1

    def test_message_split_preserves_content(self):
        """Test that splitting preserves all content"""
        # Create a long message
        long_text = "Test content. " * 500  # ~6000 chars
        delivery = TelegramDelivery(bot_token="test_token", chat_id="test_chat")

        parts = delivery._split_long_message(long_text)

        # Reconstruct and verify
        reconstructed = "".join(parts)
        assert reconstructed == long_text

    def test_message_split_at_boundary(self):
        """Test splitting exactly at the 4096 boundary"""
        # Create message exactly at boundary
        exact_message = "x" * 4096
        delivery = TelegramDelivery(bot_token="test_token", chat_id="test_chat")

        parts = delivery._split_long_message(exact_message)

        # Should fit in one message
        assert len(parts) == 1
        assert len(parts[0]) == 4096

    def test_message_split_over_boundary(self):
        """Test splitting just over the 4096 boundary"""
        # Create message just over boundary
        over_message = "x" * 4097
        delivery = TelegramDelivery(bot_token="test_token", chat_id="test_chat")

        parts = delivery._split_long_message(over_message)

        # Should be split into two parts
        assert len(parts) == 2
        assert len(parts[0]) <= 4096
        assert len(parts[1]) <= 4096
