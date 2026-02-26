"""
Russian date extractor for parsing schedule dates from cinema websites.

Extracts dates from Russian text like "Расписание 28 февраля"
and handles year rollover for past dates.
"""

import re
from datetime import date
from typing import Optional

from bs4 import BeautifulSoup


class RussianDateExtractor:
    """
    Extract dates from Russian schedule headings.

    Handles:
    - All 12 Russian month names in genitive case
    - Year rollover (if date is in past, assume next year)
    - HTML parsing to find schedule headings
    """

    MONTH_MAP = {
        'января': 1,
        'февраля': 2,
        'марта': 3,
        'апреля': 4,
        'мая': 5,
        'июня': 6,
        'июля': 7,
        'августа': 8,
        'сентября': 9,
        'октября': 10,
        'ноября': 11,
        'декабря': 12,
    }

    # Pattern to match "Расписание DD month" with optional year
    SCHEDULE_PATTERN = re.compile(
        r'Расписание\s+(\d{1,2})\s+(' + '|'.join(MONTH_MAP.keys()) + r')(?:\s+(\d{4}))?',
        re.IGNORECASE
    )

    def extract_date(self, text: Optional[str]) -> Optional[date]:
        """
        Extract date from text containing Russian schedule heading.

        Args:
            text: Text that may contain a date in format "Расписание DD месяца"

        Returns:
            date object if successful, None otherwise
        """
        if not text:
            return None

        match = self.SCHEDULE_PATTERN.search(text)
        if not match:
            return None

        day_str, month_name, year_str = match.groups()

        month = self.MONTH_MAP.get(month_name.lower())
        if not month:
            return None

        try:
            day = int(day_str)

            # Use explicit year if provided
            if year_str:
                year = int(year_str)
            else:
                year = date.today().year

            parsed = date(year, month, day)

            # If no explicit year and date is in past, assume next year
            if not year_str and parsed < date.today():
                parsed = date(year + 1, month, day)

            return parsed
        except ValueError:
            return None

    def parse_schedule_heading(self, heading: Optional[str]) -> Optional[date]:
        """
        Parse a schedule heading string.

        This is an alias for extract_date, provided for API clarity.

        Args:
            heading: Heading text like "Расписание 28 февраля"

        Returns:
            date object if successful, None otherwise
        """
        return self.extract_date(heading)

    def extract_from_html(self, html: Optional[str]) -> Optional[date]:
        """
        Extract date from HTML content by finding schedule headings.

        Looks for headings (h1, h2, h3) or divs/spans containing schedule text.

        Args:
            html: HTML content to parse

        Returns:
            date object if successful, None otherwise
        """
        if not html:
            return None

        try:
            soup = BeautifulSoup(html, 'html.parser')
        except Exception:
            return None

        # Priority 1: Look for heading tags with "Расписание"
        for tag in ['h1', 'h2', 'h3']:
            for elem in soup.find_all(tag):
                text = elem.get_text()
                if 'Расписание' in text:
                    result = self.extract_date(text)
                    if result:
                        return result

        # Priority 2: Look for divs/spans with schedule text
        for tag in ['div', 'span']:
            for elem in soup.find_all(tag):
                text = elem.get_text()
                if 'Расписание' in text and re.search(r'\d{1,2}\s+\w+', text):
                    result = self.extract_date(text)
                    if result:
                        return result

        return None
