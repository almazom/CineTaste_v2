"""Tests for RussianDateExtractor - TDD approach."""

from datetime import date
from unittest.mock import patch

import pytest

from cinetaste_v2.scraping.parsers.date_extractor import RussianDateExtractor


class TestRussianMonthNames:
    """Test parsing all 12 Russian month names."""

    def test_parse_january(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 15 января")
        assert result is not None
        assert result.month == 1
        assert result.day == 15

    def test_parse_february(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 28 февраля")
        assert result is not None
        assert result.month == 2
        assert result.day == 28

    def test_parse_march(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 1 марта")
        assert result is not None
        assert result.month == 3
        assert result.day == 1

    def test_parse_april(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 10 апреля")
        assert result is not None
        assert result.month == 4
        assert result.day == 10

    def test_parse_may(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 5 мая")
        assert result is not None
        assert result.month == 5
        assert result.day == 5

    def test_parse_june(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 20 июня")
        assert result is not None
        assert result.month == 6
        assert result.day == 20

    def test_parse_july(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 4 июля")
        assert result is not None
        assert result.month == 7
        assert result.day == 4

    def test_parse_august(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 15 августа")
        assert result is not None
        assert result.month == 8
        assert result.day == 15

    def test_parse_september(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 1 сентября")
        assert result is not None
        assert result.month == 9
        assert result.day == 1

    def test_parse_october(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 31 октября")
        assert result is not None
        assert result.month == 10
        assert result.day == 31

    def test_parse_november(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 11 ноября")
        assert result is not None
        assert result.month == 11
        assert result.day == 11

    def test_parse_december(self):
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 25 декабря")
        assert result is not None
        assert result.month == 12
        assert result.day == 25


class TestParseScheduleHeading:
    """Test parse_schedule_heading method."""

    def test_parse_schedule_heading_valid(self):
        """Test parsing valid schedule heading."""
        extractor = RussianDateExtractor()
        result = extractor.parse_schedule_heading("Расписание 28 февраля")
        assert result is not None
        assert result.day == 28
        assert result.month == 2

    def test_parse_schedule_heading_with_year(self):
        """Test parsing heading with explicit year."""
        extractor = RussianDateExtractor()
        result = extractor.parse_schedule_heading("Расписание 15 марта 2026")
        assert result is not None
        assert result.day == 15
        assert result.month == 3
        assert result.year == 2026

    def test_parse_schedule_heading_case_insensitive(self):
        """Test that parsing is case insensitive."""
        extractor = RussianDateExtractor()
        result = extractor.parse_schedule_heading("РАСПИСАНИЕ 10 ФЕВРАЛЯ")
        assert result is not None
        assert result.day == 10
        assert result.month == 2

    def test_parse_schedule_heading_single_digit_day(self):
        """Test parsing single digit day."""
        extractor = RussianDateExtractor()
        result = extractor.parse_schedule_heading("Расписание 5 января")
        assert result is not None
        assert result.day == 5
        assert result.month == 1


class TestYearRollover:
    """Test handling year rollover for dates in the past."""

    @patch('cinetaste_v2.scraping.parsers.date_extractor.date')
    def test_handle_year_rollover_past_date(self, mock_date):
        """If parsed date is in past, assume next year."""
        # Mock today as March 1, 2026
        mock_date.today.return_value = date(2026, 3, 1)
        mock_date.side_effect = lambda *args, **kw: date(*args, **kw)

        extractor = RussianDateExtractor()
        # February 28 is in the past relative to March 1
        result = extractor.extract_date("Расписание 28 февраля")
        assert result is not None
        assert result.year == 2027
        assert result.month == 2
        assert result.day == 28

    @patch('cinetaste_v2.scraping.parsers.date_extractor.date')
    def test_no_rollover_future_date(self, mock_date):
        """If parsed date is in future, keep current year."""
        # Mock today as February 1, 2026
        mock_date.today.return_value = date(2026, 2, 1)
        mock_date.side_effect = lambda *args, **kw: date(*args, **kw)

        extractor = RussianDateExtractor()
        # February 28 is in the future relative to February 1
        result = extractor.extract_date("Расписание 28 февраля")
        assert result is not None
        assert result.year == 2026
        assert result.month == 2
        assert result.day == 28

    @patch('cinetaste_v2.scraping.parsers.date_extractor.date')
    def test_handle_year_rollover_january(self, mock_date):
        """Test rollover from December to January."""
        # Mock today as December 31, 2026
        mock_date.today.return_value = date(2026, 12, 31)
        mock_date.side_effect = lambda *args, **kw: date(*args, **kw)

        extractor = RussianDateExtractor()
        # January 5 is in the past (next year)
        result = extractor.extract_date("Расписание 5 января")
        assert result is not None
        assert result.year == 2027
        assert result.month == 1
        assert result.day == 5


class TestInvalidDateHandling:
    """Test handling of invalid/missing dates."""

    def test_invalid_date_missing_month(self):
        """Return None for missing month."""
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 28")
        assert result is None

    def test_invalid_date_missing_day(self):
        """Return None for missing day."""
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание февраля")
        assert result is None

    def test_invalid_date_wrong_format(self):
        """Return None for wrong format."""
        extractor = RussianDateExtractor()
        result = extractor.extract_date("28.02.2026")
        assert result is None

    def test_invalid_date_unknown_month(self):
        """Return None for unknown month name."""
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 28 foobar")
        assert result is None

    def test_invalid_date_empty_string(self):
        """Return None for empty string."""
        extractor = RussianDateExtractor()
        result = extractor.extract_date("")
        assert result is None

    def test_invalid_date_none_input(self):
        """Return None for None input."""
        extractor = RussianDateExtractor()
        result = extractor.extract_date(None)
        assert result is None

    def test_invalid_day_number(self):
        """Return None for invalid day number."""
        extractor = RussianDateExtractor()
        result = extractor.extract_date("Расписание 32 января")
        assert result is None

    def test_parse_schedule_heading_invalid(self):
        """Return None for invalid heading."""
        extractor = RussianDateExtractor()
        result = extractor.parse_schedule_heading("Some other text")
        assert result is None


class TestExtractFromHtml:
    """Test extract_from_html method."""

    def test_extract_from_html_with_h2_heading(self):
        """Extract date from HTML with h2 heading."""
        html = """
        <html>
            <body>
                <h2>Расписание 28 февраля</h2>
                <p>Some content</p>
            </body>
        </html>
        """
        extractor = RussianDateExtractor()
        result = extractor.extract_from_html(html)
        assert result is not None
        assert result.day == 28
        assert result.month == 2

    def test_extract_from_html_with_h1_heading(self):
        """Extract date from HTML with h1 heading."""
        html = """
        <html>
            <body>
                <h1>Расписание 15 марта</h1>
            </body>
        </html>
        """
        extractor = RussianDateExtractor()
        result = extractor.extract_from_html(html)
        assert result is not None
        assert result.day == 15
        assert result.month == 3

    def test_extract_from_html_with_h3_heading(self):
        """Extract date from HTML with h3 heading."""
        html = """
        <html>
            <body>
                <h3>Расписание 1 апреля</h3>
            </body>
        </html>
        """
        extractor = RussianDateExtractor()
        result = extractor.extract_from_html(html)
        assert result is not None
        assert result.day == 1
        assert result.month == 4

    def test_extract_from_html_no_heading(self):
        """Return None when no schedule heading found."""
        html = """
        <html>
            <body>
                <h2>Some other title</h2>
                <p>Content here</p>
            </body>
        </html>
        """
        extractor = RussianDateExtractor()
        result = extractor.extract_from_html(html)
        assert result is None

    def test_extract_from_html_div_with_schedule(self):
        """Extract date from div containing schedule text."""
        html = """
        <html>
            <body>
                <div class="schedule">Расписание 20 мая</div>
            </body>
        </html>
        """
        extractor = RussianDateExtractor()
        result = extractor.extract_from_html(html)
        assert result is not None
        assert result.day == 20
        assert result.month == 5

    def test_extract_from_html_empty(self):
        """Return None for empty HTML."""
        extractor = RussianDateExtractor()
        result = extractor.extract_from_html("")
        assert result is None

    def test_extract_from_html_none(self):
        """Return None for None input."""
        extractor = RussianDateExtractor()
        result = extractor.extract_from_html(None)
        assert result is None

    def test_extract_from_html_complex_page(self):
        """Extract date from a complex HTML page."""
        html = """
        <!DOCTYPE html>
        <html>
        <head><title>Cinema</title></head>
        <body>
            <nav>Navigation</nav>
            <main>
                <article class="movie">
                    <h1>Movie Title</h1>
                    <h2>Расписание 10 июня</h2>
                    <table>
                        <tr><td>10:00</td></tr>
                    </table>
                </article>
            </main>
        </body>
        </html>
        """
        extractor = RussianDateExtractor()
        result = extractor.extract_from_html(html)
        assert result is not None
        assert result.day == 10
        assert result.month == 6
