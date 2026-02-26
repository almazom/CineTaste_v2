"""Tests for Movie domain model - TDD approach"""

from datetime import date, timedelta
from dataclasses import asdict

import pytest

from cinetaste_v2.domain.movie import (
    Movie,
    Showtime,
    MovieCategory,
    AvailabilityStatus,
)


class TestMovieCreation:
    """Test basic Movie creation with all fields"""

    def test_movie_creation_minimal(self):
        """Test creating a movie with only required fields"""
        movie = Movie(id="test-movie", title="Test Movie")
        assert movie.id == "test-movie"
        assert movie.title == "Test Movie"
        assert movie.original_title is None
        assert movie.year is None
        assert movie.genres == []
        assert movie.duration is None
        assert movie.age_rating is None
        assert movie.directors == []
        assert movie.actors == []
        assert movie.description is None
        assert movie.short_description is None
        assert movie.poster_url is None
        assert movie.trailer_url is None
        assert movie.source == "unknown"
        assert movie.source_url is None
        assert movie.first_screening_date is None
        assert movie.last_screening_date is None
        assert movie.available_dates == []
        assert movie.showtimes == []
        assert movie.is_premiere is False
        assert movie.is_preview is False
        assert movie.tags == []
        assert movie.taste_score is None
        assert movie.category is None
        assert movie.why_recommended is None

    def test_movie_creation_all_fields(self):
        """Test creating a movie with all fields populated"""
        showtime = Showtime(
            time="18:30",
            price=350,
            format="3D",
            hall_type="VIP",
            pushkin_card=True,
            date=date(2026, 2, 26),
        )
        movie = Movie(
            id="dune-part-two",
            title="Dune: Part Two",
            original_title="Dune: Part Two",
            year=2024,
            genres=["Sci-Fi", "Adventure", "Drama"],
            duration=166,
            age_rating="PG-13",
            directors=["Denis Villeneuve"],
            actors=["Timothee Chalamet", "Zendaya"],
            description="Paul Atreides unites with Chani and the Fremen...",
            short_description="Epic sci-fi sequel",
            poster_url="https://example.com/poster.jpg",
            trailer_url="https://example.com/trailer.mp4",
            source="kinopoisk",
            source_url="https://kinopoisk.ru/film/123",
            first_screening_date=date(2026, 2, 26),
            last_screening_date=date(2026, 3, 26),
            available_dates=[date(2026, 2, 26), date(2026, 2, 27)],
            showtimes=[showtime],
            is_premiere=True,
            is_preview=False,
            tags=["epic", "sequel"],
            taste_score=9.5,
            category=MovieCategory.MUST_SEE,
            why_recommended="Epic continuation of a masterpiece",
        )
        assert movie.id == "dune-part-two"
        assert movie.title == "Dune: Part Two"
        assert movie.original_title == "Dune: Part Two"
        assert movie.year == 2024
        assert movie.genres == ["Sci-Fi", "Adventure", "Drama"]
        assert movie.duration == 166
        assert movie.age_rating == "PG-13"
        assert movie.directors == ["Denis Villeneuve"]
        assert movie.actors == ["Timothee Chalamet", "Zendaya"]
        assert movie.description == "Paul Atreides unites with Chani and the Fremen..."
        assert movie.short_description == "Epic sci-fi sequel"
        assert movie.poster_url == "https://example.com/poster.jpg"
        assert movie.trailer_url == "https://example.com/trailer.mp4"
        assert movie.source == "kinopoisk"
        assert movie.source_url == "https://kinopoisk.ru/film/123"
        assert movie.first_screening_date == date(2026, 2, 26)
        assert movie.last_screening_date == date(2026, 3, 26)
        assert movie.available_dates == [date(2026, 2, 26), date(2026, 2, 27)]
        assert len(movie.showtimes) == 1
        assert movie.showtimes[0].time == "18:30"
        assert movie.is_premiere is True
        assert movie.is_preview is False
        assert movie.tags == ["epic", "sequel"]
        assert movie.taste_score == 9.5
        assert movie.category == MovieCategory.MUST_SEE
        assert movie.why_recommended == "Epic continuation of a masterpiece"

    def test_showtime_creation(self):
        """Test Showtime creation"""
        showtime = Showtime(
            time="20:00",
            price=400,
            format="IMAX",
            hall_type="standard",
            pushkin_card=False,
            date=date(2026, 2, 26),
        )
        assert showtime.time == "20:00"
        assert showtime.price == 400
        assert showtime.format == "IMAX"
        assert showtime.hall_type == "standard"
        assert showtime.pushkin_card is False
        assert showtime.date == date(2026, 2, 26)


class TestMovieToJson:
    """Test Movie.to_json() for AI-first JSON output"""

    def test_movie_to_json_basic(self):
        """Test to_json with basic movie"""
        movie = Movie(id="test", title="Test Movie", year=2024)
        result = movie.to_json()
        assert isinstance(result, dict)
        assert result["id"] == "test"
        assert result["title"] == "Test Movie"
        assert result["year"] == 2024

    def test_movie_to_json_with_dates(self):
        """Test to_json properly serializes dates"""
        movie = Movie(
            id="test",
            title="Test",
            first_screening_date=date(2026, 2, 26),
            last_screening_date=date(2026, 3, 15),
            available_dates=[date(2026, 2, 26), date(2026, 2, 27)],
        )
        result = movie.to_json()
        assert result["first_screening_date"] == "2026-02-26"
        assert result["last_screening_date"] == "2026-03-15"
        assert result["available_dates"] == ["2026-02-26", "2026-02-27"]

    def test_movie_to_json_with_showtimes(self):
        """Test to_json properly serializes showtimes"""
        showtime = Showtime(
            time="18:00",
            price=300,
            format="2D",
            hall_type="VIP",
            pushkin_card=True,
            date=date(2026, 2, 26),
        )
        movie = Movie(id="test", title="Test", showtimes=[showtime])
        result = movie.to_json()
        assert "showtimes" in result
        assert len(result["showtimes"]) == 1
        assert result["showtimes"][0]["time"] == "18:00"
        assert result["showtimes"][0]["price"] == 300
        assert result["showtimes"][0]["format"] == "2D"
        assert result["showtimes"][0]["hall_type"] == "VIP"
        assert result["showtimes"][0]["pushkin_card"] is True
        assert result["showtimes"][0]["date"] == "2026-02-26"

    def test_movie_to_json_with_category(self):
        """Test to_json properly serializes category enum"""
        movie = Movie(
            id="test", title="Test", category=MovieCategory.MUST_SEE
        )
        result = movie.to_json()
        assert result["category"] == "must_see"

    def test_movie_to_json_null_fields(self):
        """Test to_json handles null/None fields properly"""
        movie = Movie(id="test", title="Test")
        result = movie.to_json()
        assert result["original_title"] is None
        assert result["year"] is None
        assert result["description"] is None
        assert result["first_screening_date"] is None
        assert result["taste_score"] is None


class TestAvailabilityStatusDeterminism:
    """Test that availability_status is deterministic"""

    def test_availability_status_determinism(self):
        """Run 100 times - same reference_date must produce identical status"""
        movie = Movie(
            id="test",
            title="Test",
            first_screening_date=date(2026, 3, 5),  # 7 days from reference
        )
        reference = date(2026, 2, 26)

        results = []
        for _ in range(100):
            status = movie.availability_status(reference)
            results.append(status)

        # All 100 results must be identical
        assert all(s == results[0] for s in results)
        assert results[0] == AvailabilityStatus.THIS_WEEK

    def test_availability_status_today(self):
        """Test availability status when screening is today"""
        reference = date(2026, 2, 26)
        movie = Movie(
            id="test",
            title="Test",
            first_screening_date=reference,
        )
        assert movie.availability_status(reference) == AvailabilityStatus.TODAY

    def test_availability_status_tomorrow(self):
        """Test availability status when screening is tomorrow"""
        reference = date(2026, 2, 26)
        movie = Movie(
            id="test",
            title="Test",
            first_screening_date=reference + timedelta(days=1),
        )
        assert movie.availability_status(reference) == AvailabilityStatus.TOMORROW

    def test_availability_status_this_week(self):
        """Test availability status when screening is this week (2-7 days)"""
        reference = date(2026, 2, 26)
        # Day 2 of this week
        movie = Movie(
            id="test",
            title="Test",
            first_screening_date=reference + timedelta(days=2),
        )
        assert movie.availability_status(reference) == AvailabilityStatus.THIS_WEEK

        # Day 7 of this week
        movie2 = Movie(
            id="test2",
            title="Test 2",
            first_screening_date=reference + timedelta(days=7),
        )
        assert movie2.availability_status(reference) == AvailabilityStatus.THIS_WEEK

    def test_availability_status_next_week(self):
        """Test availability status when screening is next week (8-14 days)"""
        reference = date(2026, 2, 26)
        # Day 8
        movie = Movie(
            id="test",
            title="Test",
            first_screening_date=reference + timedelta(days=8),
        )
        assert movie.availability_status(reference) == AvailabilityStatus.NEXT_WEEK

        # Day 14
        movie2 = Movie(
            id="test2",
            title="Test 2",
            first_screening_date=reference + timedelta(days=14),
        )
        assert movie2.availability_status(reference) == AvailabilityStatus.NEXT_WEEK

    def test_availability_status_this_month(self):
        """Test availability status when screening is this month (15-30 days)"""
        reference = date(2026, 2, 26)
        # Day 15
        movie = Movie(
            id="test",
            title="Test",
            first_screening_date=reference + timedelta(days=15),
        )
        assert movie.availability_status(reference) == AvailabilityStatus.THIS_MONTH

        # Day 30
        movie2 = Movie(
            id="test2",
            title="Test 2",
            first_screening_date=reference + timedelta(days=30),
        )
        assert movie2.availability_status(reference) == AvailabilityStatus.THIS_MONTH

    def test_availability_status_future(self):
        """Test availability status when screening is in the future (>30 days)"""
        reference = date(2026, 2, 26)
        movie = Movie(
            id="test",
            title="Test",
            first_screening_date=reference + timedelta(days=31),
        )
        assert movie.availability_status(reference) == AvailabilityStatus.FUTURE

        # Far future
        movie2 = Movie(
            id="test2",
            title="Test 2",
            first_screening_date=reference + timedelta(days=100),
        )
        assert movie2.availability_status(reference) == AvailabilityStatus.FUTURE

    def test_availability_status_unknown(self):
        """Test availability status when no screening date is set"""
        reference = date(2026, 2, 26)
        movie = Movie(id="test", title="Test")
        assert movie.availability_status(reference) == AvailabilityStatus.UNKNOWN

    def test_availability_status_past_date(self):
        """Test availability status when screening date is in the past"""
        reference = date(2026, 2, 26)
        movie = Movie(
            id="test",
            title="Test",
            first_screening_date=reference - timedelta(days=5),
        )
        # Past dates should be FUTURE or handled gracefully
        # Based on v1 logic, negative days_until goes to FUTURE
        assert movie.availability_status(reference) == AvailabilityStatus.FUTURE


class TestDurationFormatted:
    """Test duration_formatted property"""

    def test_duration_formatted_no_duration(self):
        """Test formatted duration when duration is None"""
        movie = Movie(id="test", title="Test", duration=None)
        assert movie.duration_formatted == "?"

    def test_duration_formatted_minutes_only(self):
        """Test formatted duration under an hour"""
        movie = Movie(id="test", title="Test", duration=45)
        assert movie.duration_formatted == "45м"

    def test_duration_formatted_one_hour(self):
        """Test formatted duration at exactly one hour"""
        movie = Movie(id="test", title="Test", duration=60)
        assert movie.duration_formatted == "1ч 0м"

    def test_duration_formatted_over_one_hour(self):
        """Test formatted duration over one hour"""
        movie = Movie(id="test", title="Test", duration=166)
        assert movie.duration_formatted == "2ч 46м"

    def test_duration_formatted_two_hours(self):
        """Test formatted duration at exactly two hours"""
        movie = Movie(id="test", title="Test", duration=120)
        assert movie.duration_formatted == "2ч 0м"


class TestGenresStr:
    """Test genres_str property"""

    def test_genres_str_no_genres(self):
        """Test genres string when no genres are set"""
        movie = Movie(id="test", title="Test", genres=[])
        assert movie.genres_str == "Жанр не указан"

    def test_genres_str_single_genre(self):
        """Test genres string with a single genre"""
        movie = Movie(id="test", title="Test", genres=["Drama"])
        assert movie.genres_str == "Drama"

    def test_genres_str_multiple_genres(self):
        """Test genres string with multiple genres"""
        movie = Movie(
            id="test",
            title="Test",
            genres=["Sci-Fi", "Adventure", "Drama"],
        )
        assert movie.genres_str == "Sci-Fi, Adventure, Drama"


class TestEnums:
    """Test enum values"""

    def test_availability_status_enum_values(self):
        """Test AvailabilityStatus enum values"""
        assert AvailabilityStatus.TODAY.value == "today"
        assert AvailabilityStatus.TOMORROW.value == "tomorrow"
        assert AvailabilityStatus.THIS_WEEK.value == "this_week"
        assert AvailabilityStatus.NEXT_WEEK.value == "next_week"
        assert AvailabilityStatus.THIS_MONTH.value == "this_month"
        assert AvailabilityStatus.FUTURE.value == "future"
        assert AvailabilityStatus.UNKNOWN.value == "unknown"

    def test_movie_category_enum_values(self):
        """Test MovieCategory enum values"""
        assert MovieCategory.MUST_SEE.value == "must_see"
        assert MovieCategory.RECOMMENDED.value == "recommended"
        assert MovieCategory.MAYBE.value == "maybe"
        assert MovieCategory.AVOID.value == "avoid"
