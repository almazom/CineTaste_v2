"""
CineTaste v2 Movie Domain Model

AI-first design with deterministic availability status calculation.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional, List, Dict, Any
from enum import Enum


class AvailabilityStatus(Enum):
    """When is the movie available"""

    TODAY = "today"
    TOMORROW = "tomorrow"
    THIS_WEEK = "this_week"
    NEXT_WEEK = "next_week"
    THIS_MONTH = "this_month"
    FUTURE = "future"
    UNKNOWN = "unknown"


class MovieCategory(Enum):
    """Recommendation categories"""

    MUST_SEE = "must_see"
    RECOMMENDED = "recommended"
    MAYBE = "maybe"
    AVOID = "avoid"


@dataclass
class Showtime:
    """A single movie showing"""

    time: str  # HH:MM format
    price: Optional[int] = None  # In rubles
    format: str = "2D"  # 2D, 3D, IMAX, etc.
    hall_type: str = "standard"  # standard, VIP, etc.
    pushkin_card: bool = False
    date: Optional[date] = None  # Which day this showtime is for

    def __str__(self) -> str:
        price_str = f" {self.price}₽" if self.price else ""
        pushkin = " [Пушкинская]" if self.pushkin_card else ""
        return f"{self.time}{price_str}{pushkin}"

    def to_json(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dict"""
        return {
            "time": self.time,
            "price": self.price,
            "format": self.format,
            "hall_type": self.hall_type,
            "pushkin_card": self.pushkin_card,
            "date": self.date.isoformat() if self.date else None,
        }


@dataclass
class Movie:
    """A movie with all its metadata"""

    # Identification
    id: str  # Unique slug/ID
    title: str
    original_title: Optional[str] = None

    # Basic info
    year: Optional[int] = None
    genres: List[str] = field(default_factory=list)
    duration: Optional[int] = None  # Minutes
    age_rating: Optional[str] = None

    # People
    directors: List[str] = field(default_factory=list)
    actors: List[str] = field(default_factory=list)

    # Descriptions
    description: Optional[str] = None
    short_description: Optional[str] = None

    # Media
    poster_url: Optional[str] = None
    trailer_url: Optional[str] = None

    # Source info
    source: str = "unknown"  # Which cinema/theater
    source_url: Optional[str] = None

    # DATE AWARENESS - Critical for planning
    first_screening_date: Optional[date] = None  # When it starts showing
    last_screening_date: Optional[date] = None  # When it stops
    available_dates: List[date] = field(default_factory=list)  # All specific dates

    # Scheduling (can be empty if not showing today)
    showtimes: List[Showtime] = field(default_factory=list)

    # Status
    is_premiere: bool = False
    is_preview: bool = False  # Предпоказ

    # Flags
    tags: List[str] = field(default_factory=list)

    # Scoring (filled by recommendation engine)
    taste_score: Optional[float] = None
    category: Optional[MovieCategory] = None
    why_recommended: Optional[str] = None

    def __post_init__(self) -> None:
        """Convert duration from string if needed"""
        if self.duration and isinstance(self.duration, str):
            try:
                self.duration = int("".join(filter(str.isdigit, self.duration)))
            except (ValueError, TypeError):
                self.duration = None

    @property
    def duration_formatted(self) -> str:
        """Format duration as Hч Mм"""
        if not self.duration:
            return "?"
        hours = self.duration // 60
        mins = self.duration % 60
        if hours > 0:
            return f"{hours}ч {mins}м"
        return f"{mins}м"

    @property
    def genres_str(self) -> str:
        """Genres as comma-separated string"""
        return ", ".join(self.genres) if self.genres else "Жанр не указан"

    def availability_status(self, reference_date: date) -> AvailabilityStatus:
        """
        Determine when this movie is available relative to reference_date.

        MUST be deterministic: same reference_date always produces same result.

        Args:
            reference_date: The date to calculate availability from

        Returns:
            AvailabilityStatus enum value
        """
        if not self.first_screening_date:
            return AvailabilityStatus.UNKNOWN

        if self.first_screening_date == reference_date:
            return AvailabilityStatus.TODAY

        if self.first_screening_date == reference_date + timedelta(days=1):
            return AvailabilityStatus.TOMORROW

        days_until = (self.first_screening_date - reference_date).days

        if 2 <= days_until <= 7:
            return AvailabilityStatus.THIS_WEEK

        if 8 <= days_until <= 14:
            return AvailabilityStatus.NEXT_WEEK

        if 15 <= days_until <= 30:
            return AvailabilityStatus.THIS_MONTH

        return AvailabilityStatus.FUTURE

    def to_json(self) -> Dict[str, Any]:
        """
        Convert to JSON-serializable dictionary for AI-first output.

        Returns:
            Dict with all fields, dates as ISO strings, enums as values
        """
        return {
            "id": self.id,
            "title": self.title,
            "original_title": self.original_title,
            "year": self.year,
            "genres": self.genres,
            "duration": self.duration,
            "age_rating": self.age_rating,
            "directors": self.directors,
            "actors": self.actors,
            "description": self.description,
            "short_description": self.short_description,
            "poster_url": self.poster_url,
            "trailer_url": self.trailer_url,
            "source": self.source,
            "source_url": self.source_url,
            "first_screening_date": (
                self.first_screening_date.isoformat()
                if self.first_screening_date
                else None
            ),
            "last_screening_date": (
                self.last_screening_date.isoformat()
                if self.last_screening_date
                else None
            ),
            "available_dates": [d.isoformat() for d in self.available_dates],
            "showtimes": [s.to_json() for s in self.showtimes],
            "is_premiere": self.is_premiere,
            "is_preview": self.is_preview,
            "tags": self.tags,
            "taste_score": self.taste_score,
            "category": self.category.value if self.category else None,
            "why_recommended": self.why_recommended,
        }
