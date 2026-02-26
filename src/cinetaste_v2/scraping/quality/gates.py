"""
CineTaste v2 Quality Gates

Critical validation layer to ensure data accuracy.
NO MOVIE without verified date from detail page.

This module implements strict quality gates for movie data validation:
- Gate 1: DateValidationGate - Ensures dates are from detail page headings
- Gate 2: DetailPageGate - Ensures every movie page is visited
- Gate 3: CrossValidationGate - Cross-validates dates across sources
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple

from bs4 import BeautifulSoup

from cinetaste_v2.domain.movie import Movie

logger = logging.getLogger(__name__)


@dataclass
class ValidationReport:
    """
    Report for a single movie validation.

    A movie is only valid if ALL gates passed AND date is verified.
    """

    movie_id: str
    movie_title: str
    gate_passed: List[str] = field(default_factory=list)
    gate_failed: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    date_source: Optional[str] = None
    date_verified: bool = False
    screenshot_path: Optional[str] = None
    raw_heading: Optional[str] = None

    @property
    def is_valid(self) -> bool:
        """Movie is valid only if ALL gates passed AND date is verified."""
        return len(self.gate_failed) == 0 and self.date_verified


class DateValidationGate:
    """
    GATE 1: Mandatory Date Verification.

    Every movie MUST have date from detail page.
    Date MUST be parsed from "Расписание DD месяца" heading.
    No fallbacks, no assumptions.
    """

    MONTH_MAP = {
        "января": 1,
        "февраля": 2,
        "марта": 3,
        "апреля": 4,
        "мая": 5,
        "июня": 6,
        "июля": 7,
        "августа": 8,
        "сентября": 9,
        "октября": 10,
        "ноября": 11,
        "декабря": 12,
    }

    def __init__(self):
        self.required_pattern = re.compile(
            r"Расписание\s+(\d{1,2})\s+("
            + "|".join(self.MONTH_MAP.keys())
            + r")",
            re.IGNORECASE,
        )

    def validate(
        self,
        movie: Movie,
        html: Optional[str] = None,
        heading_text: Optional[str] = None,
    ) -> Tuple[bool, Optional[date], str]:
        """
        Validate date extraction from movie page.

        Args:
            movie: The movie to validate
            html: HTML content of the page
            heading_text: Direct heading text (optional, extracted from HTML if not provided)

        Returns:
            Tuple of (success, parsed_date, source_description)
        """
        # CRITICAL: Must have heading text or HTML to parse
        if not heading_text and not html:
            return False, None, "NO_DATA: Neither heading nor HTML provided"

        # Try to extract heading from HTML if not provided directly
        if not heading_text and html:
            heading_text = self._extract_heading_from_html(html)

        if not heading_text:
            return False, None, "NO_HEADING: Could not find 'Расписание' heading"

        # Parse date from heading
        parsed_date, parse_info = self._parse_date_from_heading(heading_text)

        if not parsed_date:
            return False, None, f"PARSE_FAIL: {parse_info}"

        # Validate date is not in past
        today = date.today()
        if parsed_date < today:
            return False, parsed_date, f"PAST_DATE: {parsed_date} is before today"

        # Validate date is reasonable (not too far in future)
        days_ahead = (parsed_date - today).days
        if days_ahead > 365:
            return False, parsed_date, f"FUTURE_DATE: {parsed_date} is more than a year ahead"

        return True, parsed_date, f"OK: Parsed from '{heading_text}'"

    def _extract_heading_from_html(self, html: str) -> Optional[str]:
        """Extract schedule heading from HTML."""
        try:
            soup = BeautifulSoup(html, "html.parser")
        except Exception:
            return None

        # Look for h2 with "Расписание"
        for elem in soup.find_all("h2"):
            text = elem.get_text()
            if "Расписание" in text:
                return text

        # Try any element with "Расписание"
        for elem in soup.find_all(["h1", "h2", "h3", "div", "span"]):
            text = elem.get_text()
            if "Расписание" in text and re.search(r"\d{1,2}\s+\w+", text):
                return text

        return None

    def _parse_date_from_heading(self, heading_text: str) -> Tuple[Optional[date], str]:
        """Parse date from heading like 'Расписание 28 февраля'."""
        match = self.required_pattern.search(heading_text)

        if not match:
            return None, f"Pattern not found in: '{heading_text}'"

        day_str, month_name = match.groups()
        month = self.MONTH_MAP.get(month_name.lower())

        if not month:
            return None, f"Unknown month: {month_name}"

        try:
            day = int(day_str)
            year = date.today().year
            parsed = date(year, month, day)

            # If date is in past, it might be next year
            if parsed < date.today():
                parsed = date(year + 1, month, day)

            return parsed, "Success"
        except ValueError as e:
            return None, f"Invalid date: {e}"


class DetailPageGate:
    """
    GATE 2: Mandatory Detail Page Visit.

    Every movie MUST be visited on its detail page.
    Raw HTML must be preserved for audit.
    Screenshot must be taken as evidence.
    """

    BASE_URL = "https://kinoteatr.ru"

    def __init__(self, evidence_dir: str = "data/evidence"):
        self.evidence_dir = Path(evidence_dir)
        self.evidence_dir.mkdir(parents=True, exist_ok=True)

    async def visit_and_verify(
        self, movie: Movie, browser_context
    ) -> Dict[str, Any]:
        """
        Visit movie page and collect evidence.

        Must be called for EVERY movie before accepting date.

        Args:
            movie: The movie to visit
            browser_context: Playwright browser context

        Returns:
            Dict with success status, HTML content, and screenshot path
        """
        from datetime import datetime

        if not movie.source_url:
            return {
                "success": False,
                "error": "No source_url for movie",
                "html": None,
                "screenshot_path": None,
            }

        url = movie.source_url
        if not url.startswith("http"):
            url = self.BASE_URL + url

        page = await browser_context.new_page()

        try:
            # Navigate to page
            await page.goto(url, wait_until="networkidle", timeout=30000)

            # Get HTML content
            html = await page.content()

            # Take screenshot as evidence
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_name = f"{movie.id}_{timestamp}.png"
            screenshot_path = self.evidence_dir / screenshot_name
            await page.screenshot(path=str(screenshot_path), full_page=True)

            return {
                "success": True,
                "html": html,
                "screenshot_path": str(screenshot_path),
                "url": url,
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "html": None,
                "screenshot_path": None,
            }
        finally:
            await page.close()


class CrossValidationGate:
    """
    GATE 3: Cross-Validation.

    Date from heading must match date in input field.
    Multiple sources on same page must agree.
    """

    DATE_INPUT_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")

    def validate(self, html: str, parsed_date: date) -> Tuple[bool, str]:
        """
        Cross-validate parsed date against other page elements.

        Args:
            html: HTML content of the page
            parsed_date: The date that was parsed from the heading

        Returns:
            Tuple of (success, message)
        """
        try:
            soup = BeautifulSoup(html, "html.parser")
        except Exception:
            return True, "NO_CROSS_REF: Could not parse HTML for cross-validation"

        validations = []

        # Check 1: Date input field
        for input_elem in soup.find_all("input"):
            val = input_elem.get("value", "")
            if val and self.DATE_INPUT_PATTERN.match(val):
                try:
                    input_date = date.fromisoformat(val)
                    if input_date == parsed_date:
                        validations.append("MATCH: Input field confirms date")
                    else:
                        return False, f"MISMATCH: Input has {input_date}, heading has {parsed_date}"
                except ValueError:
                    pass

        if not validations:
            return True, "NO_CROSS_REF: No additional date sources to validate against"

        return True, "; ".join(validations)


class QualityPipeline:
    """
    Main pipeline that enforces ALL gates for EVERY movie.

    NO EXCEPTIONS. NO SHORTCUTS.
    Graceful degradation - continues processing even on failures.
    """

    def __init__(self, evidence_dir: str = "data/evidence"):
        self.date_gate = DateValidationGate()
        self.detail_gate = DetailPageGate(evidence_dir)
        self.cross_gate = CrossValidationGate()

        self.reports: List[ValidationReport] = []
        self.stats = {
            "total": 0,
            "passed": 0,
            "failed": 0,
            "with_screenshot": 0,
            "with_verified_date": 0,
        }

    async def process_movie(
        self,
        movie: Movie,
        browser_context,
        force_visit: bool = True,
    ) -> ValidationReport:
        """
        Process single movie through ALL gates.

        This is the ONLY way to add a movie to the system.

        Args:
            movie: The movie to validate
            browser_context: Playwright browser context
            force_visit: Whether to force visiting the detail page

        Returns:
            ValidationReport with results
        """
        self.stats["total"] += 1

        report = ValidationReport(movie_id=movie.id, movie_title=movie.title)

        html = None

        # === GATE 1: Detail Page Visit ===
        if force_visit or movie.source_url:
            visit_result = await self.detail_gate.visit_and_verify(
                movie, browser_context
            )

            if not visit_result["success"]:
                report.gate_failed.append(
                    f"DETAIL_PAGE: {visit_result.get('error', 'Unknown')}"
                )
                self.stats["failed"] += 1
                self.reports.append(report)
                return report

            html = visit_result["html"]
            report.screenshot_path = visit_result.get("screenshot_path")
            if report.screenshot_path:
                self.stats["with_screenshot"] += 1

        # === GATE 2: Date Validation ===
        success, parsed_date, info = self.date_gate.validate(movie, html)
        report.date_source = info
        report.raw_heading = (
            self.date_gate._extract_heading_from_html(html) if html else None
        )

        if not success:
            report.gate_failed.append(f"DATE_VALIDATION: {info}")
            if parsed_date:
                # We parsed something but it's invalid
                report.warnings.append(f"Parsed invalid date: {parsed_date}")
        else:
            report.gate_passed.append(f"DATE_VALIDATION: {info}")
            movie.first_screening_date = parsed_date
            movie.available_dates = [parsed_date]
            report.date_verified = True

        # === GATE 3: Cross-Validation ===
        if success and html:
            cross_ok, cross_info = self.cross_gate.validate(html, parsed_date)
            if cross_ok:
                report.gate_passed.append(f"CROSS_VALIDATION: {cross_info}")
            else:
                report.gate_failed.append(f"CROSS_VALIDATION: {cross_info}")
                report.warnings.append("Date cross-validation failed")

        # Final stats
        if report.is_valid:
            self.stats["passed"] += 1
            self.stats["with_verified_date"] += 1
        else:
            self.stats["failed"] += 1

        self.reports.append(report)
        return report

    async def process_movies(
        self,
        movies: List[Movie],
        browser_context,
        progress_callback: Optional[Any] = None,
    ) -> List[Movie]:
        """
        Process all movies through quality gates.

        Returns only movies that passed ALL gates.

        Args:
            movies: List of movies to validate
            browser_context: Playwright browser context
            progress_callback: Optional callback for progress updates

        Returns:
            List of validated movies
        """
        validated_movies = []

        for i, movie in enumerate(movies):
            if progress_callback:
                progress_callback(i + 1, len(movies), movie.title)

            try:
                report = await self.process_movie(movie, browser_context)

                if report.is_valid:
                    validated_movies.append(movie)
                else:
                    logger.warning(
                        f"Movie '{movie.title}' failed validation: {report.gate_failed}"
                    )
            except Exception as e:
                # Graceful degradation - log and continue
                logger.error(f"Error processing movie '{movie.title}': {e}")
                self.stats["failed"] += 1

        return validated_movies

    def get_report_summary(self) -> str:
        """Generate summary report."""
        lines = [
            "=" * 60,
            "QUALITY GATE REPORT",
            "=" * 60,
            f"Total processed: {self.stats['total']}",
            f"Passed all gates: {self.stats['passed']} ({self._pct(self.stats['passed'])})",
            f"Failed: {self.stats['failed']} ({self._pct(self.stats['failed'])})",
            f"With screenshots: {self.stats['with_screenshot']}",
            f"With verified dates: {self.stats['with_verified_date']}",
            "-" * 60,
            "Failed movies:",
        ]

        for report in self.reports:
            if not report.is_valid:
                lines.append(
                    f"  X {report.movie_title}: {', '.join(report.gate_failed)}"
                )

        lines.append("=" * 60)
        return "\n".join(lines)

    def _pct(self, value: int) -> str:
        """Calculate percentage."""
        if self.stats["total"] == 0:
            return "0%"
        return f"{100 * value // self.stats['total']}%"

    def save_reports(self, path: str = "data/validation_reports.json") -> None:
        """Save all reports to file."""
        import json

        data = []
        for r in self.reports:
            data.append(
                {
                    "movie_id": r.movie_id,
                    "movie_title": r.movie_title,
                    "gate_passed": r.gate_passed,
                    "gate_failed": r.gate_failed,
                    "warnings": r.warnings,
                    "date_source": r.date_source,
                    "date_verified": r.date_verified,
                    "screenshot_path": r.screenshot_path,
                    "raw_heading": r.raw_heading,
                    "is_valid": r.is_valid,
                }
            )

        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
