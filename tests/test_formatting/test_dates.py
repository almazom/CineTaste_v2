"""Tests for human date formatting."""
from datetime import date, timedelta

from cinetaste_v2.formatting.dates import (
    format_date_russian,
    format_relative_date,
    format_date_range,
    format_time_human,
)


class TestFormatDateRussian:
    """Tests for format_date_russian function."""

    def test_format_date_russian_february(self):
        """Test formatting date in February."""
        d = date(2026, 2, 28)
        result = format_date_russian(d)
        assert result == "28 февраля 2026"

    def test_format_date_russian_january(self):
        """Test formatting date in January."""
        d = date(2026, 1, 15)
        result = format_date_russian(d)
        assert result == "15 января 2026"

    def test_format_date_russian_december(self):
        """Test formatting date in December."""
        d = date(2026, 12, 31)
        result = format_date_russian(d)
        assert result == "31 декабря 2026"


class TestFormatRelativeDate:
    """Tests for format_relative_date function."""

    def test_format_relative_date_today(self):
        """Test formatting today's date."""
        reference = date(2026, 2, 26)
        d = date(2026, 2, 26)
        result = format_relative_date(d, reference)
        assert result == "сегодня"

    def test_format_relative_date_tomorrow(self):
        """Test formatting tomorrow's date."""
        reference = date(2026, 2, 26)
        d = date(2026, 2, 27)
        result = format_relative_date(d, reference)
        assert result == "завтра"

    def test_format_relative_date_yesterday(self):
        """Test formatting yesterday's date."""
        reference = date(2026, 2, 26)
        d = date(2026, 2, 25)
        result = format_relative_date(d, reference)
        assert result == "вчера"

    def test_format_relative_date_this_week_thursday(self):
        """Test formatting date in this week (Thursday)."""
        # Feb 26, 2026 is Thursday
        reference = date(2026, 2, 26)  # Thursday
        d = date(2026, 2, 26)  # Same day - Thursday
        result = format_relative_date(d, reference)
        assert result == "сегодня"  # Same day should be "сегодня"

    def test_format_relative_date_this_week_future(self):
        """Test formatting date later in this week."""
        # Feb 26, 2026 is Thursday
        reference = date(2026, 2, 26)  # Thursday
        d = date(2026, 3, 1)  # Sunday - within same week
        result = format_relative_date(d, reference)
        # Days 3+ in the future should show day name
        assert result == "в воскресенье"

    def test_format_relative_date_next_week_monday(self):
        """Test formatting date in next week (Monday)."""
        # Feb 26, 2026 is Thursday
        reference = date(2026, 2, 26)  # Thursday
        # Next Monday is March 2
        d = date(2026, 3, 2)
        result = format_relative_date(d, reference)
        assert result == "в следующий понедельник"

    def test_format_relative_date_next_week_wednesday(self):
        """Test formatting date in next week (Wednesday)."""
        # Feb 26, 2026 is Thursday
        reference = date(2026, 2, 26)  # Thursday
        # Next Wednesday is March 4
        d = date(2026, 3, 4)
        result = format_relative_date(d, reference)
        assert result == "в следующую среду"

    def test_format_relative_date_far_future(self):
        """Test formatting date far in the future."""
        reference = date(2026, 2, 26)
        d = date(2026, 3, 15)
        result = format_relative_date(d, reference)
        assert result == "15 марта"

    def test_format_relative_date_far_future_with_year(self):
        """Test formatting date in different year."""
        reference = date(2026, 12, 28)
        d = date(2027, 1, 5)
        result = format_relative_date(d, reference)
        assert result == "5 января 2027"

    def test_format_relative_date_past_this_week(self):
        """Test formatting past date in same week."""
        # Feb 26, 2026 is Thursday
        reference = date(2026, 2, 26)  # Thursday
        d = date(2026, 2, 24)  # Tuesday - past but same week
        result = format_relative_date(d, reference)
        # Past dates show day and month
        assert result == "24 февраля"


class TestFormatDateRange:
    """Tests for format_date_range function."""

    def test_format_date_range_same_month(self):
        """Test formatting date range within same month."""
        start = date(2026, 2, 26)
        end = date(2026, 3, 5)
        result = format_date_range(start, end)
        assert result == "26 февраля - 5 марта"

    def test_format_date_range_single_day(self):
        """Test formatting single day range."""
        start = date(2026, 2, 26)
        end = date(2026, 2, 26)
        result = format_date_range(start, end)
        assert result == "26 февраля"

    def test_format_date_range_cross_year(self):
        """Test formatting date range across years."""
        start = date(2026, 12, 28)
        end = date(2027, 1, 5)
        result = format_date_range(start, end)
        assert result == "28 декабря 2026 - 5 января 2027"


class TestFormatTimeHuman:
    """Tests for format_time_human function."""

    def test_format_time_morning(self):
        """Test formatting morning time."""
        result = format_time_human("09:30")
        assert result == "утром"

    def test_format_time_day(self):
        """Test formatting daytime."""
        result = format_time_human("14:00")
        assert result == "днём"

    def test_format_time_evening(self):
        """Test formatting evening time."""
        result = format_time_human("18:30")
        assert result == "вечером"

    def test_format_time_night(self):
        """Test formatting night time."""
        result = format_time_human("22:00")
        assert result == "ночью"

    def test_format_time_early_morning(self):
        """Test formatting early morning time."""
        result = format_time_human("06:00")
        assert result == "утром"

    def test_format_time_late_night(self):
        """Test formatting late night time."""
        result = format_time_human("23:30")
        assert result == "ночью"

    def test_format_time_afternoon(self):
        """Test formatting afternoon time."""
        result = format_time_human("16:00")
        assert result == "днём"
