"""Tests for DailyDigest domain model - TDD approach"""

from datetime import date, timedelta
from typing import Dict, Any

import pytest

from cinetaste_v2.domain.movie import (
    Movie,
    Showtime,
    MovieCategory,
    AvailabilityStatus,
)
from cinetaste_v2.domain.digest import DailyDigest


# Reference date for tests
REFERENCE_DATE = date(2026, 2, 26)


def create_movie(
    id: str,
    title: str,
    first_screening_date: date,
    taste_score: float = None,
    category: MovieCategory = None,
    **kwargs,
) -> Movie:
    """Helper to create Movie instances for tests"""
    return Movie(
        id=id,
        title=title,
        first_screening_date=first_screening_date,
        taste_score=taste_score,
        category=category,
        **kwargs,
    )


class TestDailyDigestCreation:
    """Test basic DailyDigest creation"""

    def test_daily_digest_creation_minimal(self):
        """Test creating a digest with minimal data"""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="kinopoisk",
            all_movies=[],
        )

        assert digest.current_date == REFERENCE_DATE
        assert digest.city == "Moscow"
        assert digest.source == "kinopoisk"
        assert digest.all_movies == []
        assert digest.showing_today == []
        assert digest.this_week == []
        assert digest.next_week == []
        assert digest.this_month == []
        assert digest.future_high_interest == []

    def test_daily_digest_creation_with_movies(self):
        """Test creating a digest with movies"""
        movie_today = create_movie(
            id="movie-today",
            title="Today Movie",
            first_screening_date=REFERENCE_DATE,
        )
        movie_week = create_movie(
            id="movie-week",
            title="Week Movie",
            first_screening_date=REFERENCE_DATE + timedelta(days=3),
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=[movie_today, movie_week],
        )

        assert len(digest.all_movies) == 2
        assert digest.current_date == REFERENCE_DATE

    def test_daily_digest_default_values(self):
        """Test that default values are set correctly"""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test City",
            source="test",
            all_movies=[],
        )

        # All category lists should default to empty
        assert digest.showing_today == []
        assert digest.this_week == []
        assert digest.next_week == []
        assert digest.this_month == []
        assert digest.future_high_interest == []
        assert digest.stats == {}


class TestDailyDigestToJson:
    """Test DailyDigest.to_json() for AI-first JSON output"""

    def test_daily_digest_to_json_basic(self):
        """Test to_json with basic digest"""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="kinopoisk",
            all_movies=[],
        )

        result = digest.to_json()

        assert isinstance(result, dict)
        assert result["current_date"] == "2026-02-26"
        assert result["city"] == "Moscow"
        assert result["source"] == "kinopoisk"
        assert result["all_movies"] == []
        assert result["showing_today"] == []
        assert result["this_week"] == []
        assert result["next_week"] == []
        assert result["this_month"] == []
        assert result["future_high_interest"] == []
        assert result["stats"] == {}

    def test_daily_digest_to_json_with_movies(self):
        """Test to_json properly serializes movies"""
        movie = create_movie(
            id="test-movie",
            title="Test Movie",
            first_screening_date=REFERENCE_DATE,
            taste_score=8.5,
            category=MovieCategory.MUST_SEE,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test",
            all_movies=[movie],
            showing_today=[movie],
        )

        result = digest.to_json()

        assert len(result["all_movies"]) == 1
        assert result["all_movies"][0]["id"] == "test-movie"
        assert result["all_movies"][0]["title"] == "Test Movie"
        assert result["all_movies"][0]["taste_score"] == 8.5
        assert result["all_movies"][0]["category"] == "must_see"

    def test_daily_digest_to_json_date_serialization(self):
        """Test to_json properly serializes dates"""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[],
        )

        result = digest.to_json()

        # Date should be ISO format string
        assert result["current_date"] == "2026-02-26"
        assert isinstance(result["current_date"], str)

    def test_daily_digest_to_json_with_stats(self):
        """Test to_json includes stats"""
        stats = {
            "total_movies": 10,
            "must_see_count": 2,
            "premieres_count": 3,
        }

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[],
            stats=stats,
        )

        result = digest.to_json()

        assert result["stats"]["total_movies"] == 10
        assert result["stats"]["must_see_count"] == 2
        assert result["stats"]["premieres_count"] == 3


class TestCategorizeMoviesByAvailability:
    """Test categorize_movies() method to sort movies by availability"""

    def test_categorize_movies_empty(self):
        """Test categorization with no movies"""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[],
        )

        digest.categorize_movies()

        assert digest.showing_today == []
        assert digest.this_week == []
        assert digest.next_week == []
        assert digest.this_month == []

    def test_categorize_movies_today(self):
        """Test categorization for movies showing today"""
        movie = create_movie(
            id="today-movie",
            title="Today",
            first_screening_date=REFERENCE_DATE,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie],
        )

        digest.categorize_movies()

        assert len(digest.showing_today) == 1
        assert digest.showing_today[0].id == "today-movie"
        assert digest.this_week == []
        assert digest.next_week == []

    def test_categorize_movies_this_week(self):
        """Test categorization for movies this week (2-7 days)"""
        movie = create_movie(
            id="week-movie",
            title="This Week",
            first_screening_date=REFERENCE_DATE + timedelta(days=3),
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie],
        )

        digest.categorize_movies()

        assert digest.showing_today == []
        assert len(digest.this_week) == 1
        assert digest.this_week[0].id == "week-movie"
        assert digest.next_week == []

    def test_categorize_movies_next_week(self):
        """Test categorization for movies next week (8-14 days)"""
        movie = create_movie(
            id="next-week-movie",
            title="Next Week",
            first_screening_date=REFERENCE_DATE + timedelta(days=10),
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie],
        )

        digest.categorize_movies()

        assert digest.showing_today == []
        assert digest.this_week == []
        assert len(digest.next_week) == 1
        assert digest.next_week[0].id == "next-week-movie"

    def test_categorize_movies_this_month(self):
        """Test categorization for movies this month (15-30 days)"""
        movie = create_movie(
            id="month-movie",
            title="This Month",
            first_screening_date=REFERENCE_DATE + timedelta(days=20),
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie],
        )

        digest.categorize_movies()

        assert digest.showing_today == []
        assert digest.this_week == []
        assert digest.next_week == []
        assert len(digest.this_month) == 1
        assert digest.this_month[0].id == "month-movie"

    def test_categorize_movies_mixed(self):
        """Test categorization with movies across all categories"""
        movie_today = create_movie(
            id="today",
            title="Today",
            first_screening_date=REFERENCE_DATE,
        )
        movie_week = create_movie(
            id="week",
            title="Week",
            first_screening_date=REFERENCE_DATE + timedelta(days=5),
        )
        movie_next_week = create_movie(
            id="next-week",
            title="Next Week",
            first_screening_date=REFERENCE_DATE + timedelta(days=12),
        )
        movie_month = create_movie(
            id="month",
            title="Month",
            first_screening_date=REFERENCE_DATE + timedelta(days=25),
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie_today, movie_week, movie_next_week, movie_month],
        )

        digest.categorize_movies()

        assert len(digest.showing_today) == 1
        assert len(digest.this_week) == 1
        assert len(digest.next_week) == 1
        assert len(digest.this_month) == 1


class TestGetMoviesByCategory:
    """Test get_movies_by_category() method"""

    def test_get_movies_by_category_must_see(self):
        """Test getting must_see movies"""
        movie_must = create_movie(
            id="must",
            title="Must See",
            first_screening_date=REFERENCE_DATE,
            taste_score=9.0,
            category=MovieCategory.MUST_SEE,
        )
        movie_recommended = create_movie(
            id="rec",
            title="Recommended",
            first_screening_date=REFERENCE_DATE,
            taste_score=7.0,
            category=MovieCategory.RECOMMENDED,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie_must, movie_recommended],
        )

        must_see_movies = digest.get_movies_by_category(MovieCategory.MUST_SEE)

        assert len(must_see_movies) == 1
        assert must_see_movies[0].id == "must"

    def test_get_movies_by_category_empty(self):
        """Test getting movies by category when none match"""
        movie = create_movie(
            id="test",
            title="Test",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.RECOMMENDED,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie],
        )

        must_see_movies = digest.get_movies_by_category(MovieCategory.MUST_SEE)

        assert must_see_movies == []

    def test_get_movies_by_category_multiple(self):
        """Test getting multiple movies in same category"""
        movie1 = create_movie(
            id="rec1",
            title="Rec 1",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.RECOMMENDED,
        )
        movie2 = create_movie(
            id="rec2",
            title="Rec 2",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.RECOMMENDED,
        )
        movie3 = create_movie(
            id="maybe",
            title="Maybe",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.MAYBE,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie1, movie2, movie3],
        )

        recommended = digest.get_movies_by_category(MovieCategory.RECOMMENDED)

        assert len(recommended) == 2


class TestStatsCalculation:
    """Test stats calculation"""

    def test_stats_calculation_basic(self):
        """Test basic stats calculation"""
        movie1 = create_movie(
            id="must",
            title="Must See",
            first_screening_date=REFERENCE_DATE,
            taste_score=9.0,
            category=MovieCategory.MUST_SEE,
            is_premiere=True,
        )
        movie2 = create_movie(
            id="rec",
            title="Recommended",
            first_screening_date=REFERENCE_DATE + timedelta(days=3),
            taste_score=7.0,
            category=MovieCategory.RECOMMENDED,
        )
        movie3 = create_movie(
            id="high-future",
            title="High Interest Future",
            first_screening_date=REFERENCE_DATE + timedelta(days=40),
            taste_score=8.5,
            category=MovieCategory.MUST_SEE,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie1, movie2, movie3],
        )

        digest.categorize_movies()
        digest.calculate_stats()

        assert digest.stats["total_movies"] == 3
        assert digest.stats["showing_today_count"] == 1
        assert digest.stats["this_week_count"] == 1
        assert digest.stats["must_see_count"] == 2
        assert digest.stats["premieres_count"] == 1

    def test_stats_calculation_empty(self):
        """Test stats with no movies"""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[],
        )

        digest.calculate_stats()

        assert digest.stats["total_movies"] == 0
        assert digest.stats["showing_today_count"] == 0
        assert digest.stats["must_see_count"] == 0

    def test_stats_high_interest_filtering(self):
        """Test that future_high_interest only includes score >= 8"""
        movie_high = create_movie(
            id="high",
            title="High Interest",
            first_screening_date=REFERENCE_DATE + timedelta(days=40),
            taste_score=9.0,
        )
        movie_medium = create_movie(
            id="medium",
            title="Medium Interest",
            first_screening_date=REFERENCE_DATE + timedelta(days=40),
            taste_score=7.5,
        )
        movie_low = create_movie(
            id="low",
            title="Low Interest",
            first_screening_date=REFERENCE_DATE + timedelta(days=40),
            taste_score=5.0,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie_high, movie_medium, movie_low],
        )

        digest.categorize_movies()
        digest.calculate_stats()

        # Only high interest movie (score >= 8) should be in future_high_interest
        assert len(digest.future_high_interest) == 1
        assert digest.future_high_interest[0].id == "high"

    def test_stats_category_breakdown(self):
        """Test stats include category breakdown"""
        movie_must = create_movie(
            id="must",
            title="Must",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.MUST_SEE,
        )
        movie_rec = create_movie(
            id="rec",
            title="Rec",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.RECOMMENDED,
        )
        movie_maybe = create_movie(
            id="maybe",
            title="Maybe",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.MAYBE,
        )
        movie_avoid = create_movie(
            id="avoid",
            title="Avoid",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.AVOID,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie_must, movie_rec, movie_maybe, movie_avoid],
        )

        digest.calculate_stats()

        assert digest.stats["category_breakdown"]["must_see"] == 1
        assert digest.stats["category_breakdown"]["recommended"] == 1
        assert digest.stats["category_breakdown"]["maybe"] == 1
        assert digest.stats["category_breakdown"]["avoid"] == 1
