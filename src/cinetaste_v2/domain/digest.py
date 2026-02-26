"""
CineTaste v2 DailyDigest Domain Model

AI-first design for daily movie recommendations digest.
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional, List, Dict, Any

from cinetaste_v2.domain.movie import (
    Movie,
    MovieCategory,
    AvailabilityStatus,
)


@dataclass
class DailyDigest:
    """
    Daily digest of movie recommendations.

    Aggregates movies by availability timeframe and provides
    AI-first JSON output for consumption by LLMs.
    """

    # Core metadata
    current_date: date
    city: str
    source: str  # Which cinema/theater source

    # Movies categorized by availability
    showing_today: List[Movie] = field(default_factory=list)
    this_week: List[Movie] = field(default_factory=list)
    next_week: List[Movie] = field(default_factory=list)
    this_month: List[Movie] = field(default_factory=list)

    # High-interest future movies (score >= 8)
    future_high_interest: List[Movie] = field(default_factory=list)

    # All movies (unfiltered)
    all_movies: List[Movie] = field(default_factory=list)

    # Statistics
    stats: Dict[str, Any] = field(default_factory=dict)

    def categorize_movies(self) -> None:
        """
        Categorize all_movies by availability status.

        Populates showing_today, this_week, next_week, this_month,
        and future_high_interest lists.
        """
        # Clear existing categorizations
        self.showing_today = []
        self.this_week = []
        self.next_week = []
        self.this_month = []
        self.future_high_interest = []

        for movie in self.all_movies:
            status = movie.availability_status(self.current_date)

            if status == AvailabilityStatus.TODAY:
                self.showing_today.append(movie)
            elif status == AvailabilityStatus.TOMORROW:
                # Tomorrow is also part of "this week" for planning
                self.this_week.append(movie)
            elif status == AvailabilityStatus.THIS_WEEK:
                self.this_week.append(movie)
            elif status == AvailabilityStatus.NEXT_WEEK:
                self.next_week.append(movie)
            elif status == AvailabilityStatus.THIS_MONTH:
                self.this_month.append(movie)
            elif status == AvailabilityStatus.FUTURE:
                # Check if high interest (score >= 8)
                if movie.taste_score is not None and movie.taste_score >= 8.0:
                    self.future_high_interest.append(movie)

    def get_movies_by_category(self, category: MovieCategory) -> List[Movie]:
        """
        Get all movies matching a specific recommendation category.

        Args:
            category: The MovieCategory to filter by

        Returns:
            List of movies in the specified category
        """
        return [m for m in self.all_movies if m.category == category]

    def calculate_stats(self) -> None:
        """
        Calculate statistics about the digest.

        Populates the stats dictionary with counts and breakdowns.
        """
        self.stats = {
            "total_movies": len(self.all_movies),
            "showing_today_count": len(self.showing_today),
            "this_week_count": len(self.this_week),
            "next_week_count": len(self.next_week),
            "this_month_count": len(self.this_month),
            "future_high_interest_count": len(self.future_high_interest),
            "must_see_count": len(self.get_movies_by_category(MovieCategory.MUST_SEE)),
            "recommended_count": len(self.get_movies_by_category(MovieCategory.RECOMMENDED)),
            "maybe_count": len(self.get_movies_by_category(MovieCategory.MAYBE)),
            "avoid_count": len(self.get_movies_by_category(MovieCategory.AVOID)),
            "premieres_count": sum(1 for m in self.all_movies if m.is_premiere),
            "category_breakdown": {
                "must_see": len(self.get_movies_by_category(MovieCategory.MUST_SEE)),
                "recommended": len(self.get_movies_by_category(MovieCategory.RECOMMENDED)),
                "maybe": len(self.get_movies_by_category(MovieCategory.MAYBE)),
                "avoid": len(self.get_movies_by_category(MovieCategory.AVOID)),
            },
        }

    def to_json(self) -> Dict[str, Any]:
        """
        Convert to JSON-serializable dictionary for AI-first output.

        Returns:
            Dict with all fields, dates as ISO strings, movies as JSON objects
        """
        return {
            "current_date": self.current_date.isoformat(),
            "city": self.city,
            "source": self.source,
            "showing_today": [m.to_json() for m in self.showing_today],
            "this_week": [m.to_json() for m in self.this_week],
            "next_week": [m.to_json() for m in self.next_week],
            "this_month": [m.to_json() for m in self.this_month],
            "future_high_interest": [m.to_json() for m in self.future_high_interest],
            "all_movies": [m.to_json() for m in self.all_movies],
            "stats": self.stats,
        }
