"""
Tests for JSON schemas for AI output validation.

TDD approach: Tests written FIRST, then implementation.
These schemas ensure AI-parseable output from domain models.
"""

import pytest
from datetime import date
from typing import Dict, Any

from cinetaste_v2.domain.movie import (
    Movie,
    Showtime,
    MovieCategory,
)
from cinetaste_v2.domain.taste_profile import TasteProfile, Rating
from cinetaste_v2.domain.digest import DailyDigest
from cinetaste_v2.formatting.json_schemas import (
    JSON_SCHEMA_MOVIE,
    JSON_SCHEMA_TASTE_PROFILE,
    JSON_SCHEMA_SCORING_RESULT,
    JSON_SCHEMA_DIGEST,
    validate_json,
    validate_movie_json,
    validate_profile_json,
    validate_scoring_result_json,
    validate_digest_json,
)

from tests.factories import (
    MovieFactory,
    TasteProfileFactory,
    REFERENCE_DATE,
)


class TestMovieSchema:
    """Test JSON schema for Movie.to_json() output."""

    def test_movie_schema_valid(self):
        """Movie.to_json() output must validate against JSON_SCHEMA_MOVIE."""
        movie = Movie(
            id="test-movie-123",
            title="Test Movie",
            original_title="Original Title",
            year=2024,
            genres=["drama", "thriller"],
            duration=120,
            age_rating="16+",
            directors=["Director Name"],
            actors=["Actor One", "Actor Two"],
            description="A test movie description.",
            short_description="Short desc",
            poster_url="https://example.com/poster.jpg",
            trailer_url="https://example.com/trailer.mp4",
            source="test_cinema",
            source_url="https://example.com/movie",
            first_screening_date=REFERENCE_DATE,
            last_screening_date=REFERENCE_DATE,
            available_dates=[REFERENCE_DATE],
            showtimes=[
                Showtime(time="18:30", price=350, format="2D"),
            ],
            is_premiere=True,
            is_preview=False,
            tags=["tag1", "tag2"],
            taste_score=8.5,
            category=MovieCategory.MUST_SEE,
            why_recommended="Perfect match for your taste",
        )

        movie_json = movie.to_json()

        # Validate against schema
        assert validate_movie_json(movie_json), f"Movie JSON failed validation: {movie_json}"

    def test_movie_schema_minimal(self):
        """Minimal movie with only required fields must validate."""
        movie = Movie(
            id="minimal-movie",
            title="Minimal Movie",
        )

        movie_json = movie.to_json()

        assert validate_movie_json(movie_json), f"Minimal movie JSON failed validation: {movie_json}"

    def test_movie_schema_with_null_fields(self):
        """Movie with None/null fields must validate."""
        movie = Movie(
            id="null-fields-movie",
            title="Movie with Nulls",
            year=None,
            duration=None,
            description=None,
            taste_score=None,
            category=None,
        )

        movie_json = movie.to_json()

        assert validate_movie_json(movie_json)

    def test_movie_schema_has_required_fields(self):
        """JSON_SCHEMA_MOVIE must require 'id' and 'title' fields."""
        assert "id" in JSON_SCHEMA_MOVIE.get("required", [])
        assert "title" in JSON_SCHEMA_MOVIE.get("required", [])


class TestTasteProfileSchema:
    """Test JSON schema for TasteProfile.to_json() output."""

    def test_taste_profile_schema_valid(self):
        """TasteProfile.to_json() output must validate against schema."""
        profile = TasteProfile(
            ratings={
                "movie-1": Rating(
                    movie_id="movie-1",
                    score=8,
                    comment="Great film",
                    date="2026-02-20",
                    tags=["indie"],
                ),
            },
            genre_preferences={
                "drama": {"affinity": 5, "note": "Neutral"},
                "indie": {"affinity": 9, "note": "Love it"},
            },
            director_preferences={
                "canon_directors": {
                    "Андрей Тарковский": {"affinity": 10, "note": "Master"},
                },
                "indie_directors": {
                    "Джим Джармуш": {"affinity": 9, "note": "Favorite"},
                },
            },
            actor_preferences={
                "Actor Name": {"affinity": 7},
            },
            context_rules=[
                {"condition": "weekend", "modifier": 1.5},
            ],
            watchlist=["movie-to-watch"],
            avoidlist=["movie-to-avoid"],
        )

        profile_json = profile.to_json()

        assert validate_profile_json(profile_json), f"Profile JSON failed validation: {profile_json}"

    def test_taste_profile_schema_minimal(self):
        """Minimal profile with defaults must validate."""
        profile = TasteProfile()

        profile_json = profile.to_json()

        assert validate_profile_json(profile_json)

    def test_taste_profile_schema_has_required_fields(self):
        """JSON_SCHEMA_TASTE_PROFILE must have required fields."""
        # All main profile sections should be present
        properties = JSON_SCHEMA_TASTE_PROFILE.get("properties", {})
        assert "ratings" in properties
        assert "genre_preferences" in properties
        assert "director_preferences" in properties


class TestScoringResultSchema:
    """Test JSON schema for ScoringResult output."""

    def test_scoring_result_schema_valid(self):
        """Valid ScoringResult JSON must validate against schema."""
        scoring_result = {
            "score": 8.5,
            "explanation": "High score due to genre affinity and director preference",
            "breakdown": {
                "genre": 2.5,
                "director": 1.5,
                "actor": 0.5,
                "watchlist": 2.0,
                "base": 5.0,
            },
            "category": "must_see",
            "movie_id": "test-movie",
        }

        assert validate_scoring_result_json(scoring_result)

    def test_scoring_result_schema_minimal(self):
        """Minimal scoring result with required fields must validate."""
        scoring_result = {
            "score": 5.0,
            "explanation": "Neutral score",
            "breakdown": {},
        }

        assert validate_scoring_result_json(scoring_result)

    def test_scoring_result_schema_score_range(self):
        """Score must be a number between 0 and 10."""
        # Valid scores
        for score in [0.0, 5.5, 10.0]:
            result = {"score": score, "explanation": "Test", "breakdown": {}}
            assert validate_scoring_result_json(result), f"Score {score} should be valid"

    def test_scoring_result_schema_has_required_fields(self):
        """JSON_SCHEMA_SCORING_RESULT must require score, explanation, breakdown."""
        required = JSON_SCHEMA_SCORING_RESULT.get("required", [])
        assert "score" in required
        assert "explanation" in required
        assert "breakdown" in required


class TestDigestSchema:
    """Test JSON schema for DailyDigest.to_json() output."""

    def test_digest_schema_valid(self):
        """DailyDigest.to_json() output must validate against schema."""
        movie = Movie(
            id="digest-movie",
            title="Digest Test Movie",
            genres=["drama"],
            first_screening_date=REFERENCE_DATE,
            taste_score=7.5,
            category=MovieCategory.RECOMMENDED,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Moscow",
            source="test_cinema",
            all_movies=[movie],
            showing_today=[movie],
            stats={
                "total_movies": 1,
                "showing_today_count": 1,
                "must_see_count": 0,
            },
        )

        digest_json = digest.to_json()

        assert validate_digest_json(digest_json), f"Digest JSON failed validation: {digest_json}"

    def test_digest_schema_minimal(self):
        """Minimal digest must validate."""
        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test City",
            source="test",
            all_movies=[],
        )

        digest_json = digest.to_json()

        assert validate_digest_json(digest_json)

    def test_digest_schema_with_multiple_categories(self):
        """Digest with movies in multiple categories must validate."""
        movie_today = Movie(
            id="today",
            title="Today Movie",
            first_screening_date=REFERENCE_DATE,
        )
        movie_week = Movie(
            id="week",
            title="Week Movie",
            first_screening_date=REFERENCE_DATE,
        )

        digest = DailyDigest(
            current_date=REFERENCE_DATE,
            city="Test",
            source="test",
            all_movies=[movie_today, movie_week],
            showing_today=[movie_today],
            this_week=[movie_week],
        )

        digest_json = digest.to_json()

        assert validate_digest_json(digest_json)

    def test_digest_schema_has_required_fields(self):
        """JSON_SCHEMA_DIGEST must require core fields."""
        required = JSON_SCHEMA_DIGEST.get("required", [])
        assert "current_date" in required
        assert "city" in required
        assert "source" in required


class TestSchemasHaveRequiredFields:
    """Test that all schemas define required fields properly."""

    def test_movie_schema_structure(self):
        """JSON_SCHEMA_MOVIE must have proper structure."""
        assert JSON_SCHEMA_MOVIE.get("type") == "object"
        properties = JSON_SCHEMA_MOVIE.get("properties", {})
        assert len(properties) > 0, "Schema must have properties defined"

        # Must have key movie fields
        expected_fields = ["id", "title", "genres", "duration", "taste_score", "category"]
        for field in expected_fields:
            assert field in properties, f"Movie schema missing field: {field}"

    def test_taste_profile_schema_structure(self):
        """JSON_SCHEMA_TASTE_PROFILE must have proper structure."""
        assert JSON_SCHEMA_TASTE_PROFILE.get("type") == "object"
        properties = JSON_SCHEMA_TASTE_PROFILE.get("properties", {})
        assert len(properties) > 0, "Schema must have properties defined"

    def test_scoring_result_schema_structure(self):
        """JSON_SCHEMA_SCORING_RESULT must have proper structure."""
        assert JSON_SCHEMA_SCORING_RESULT.get("type") == "object"
        properties = JSON_SCHEMA_SCORING_RESULT.get("properties", {})
        assert len(properties) > 0, "Schema must have properties defined"

        # Must have score field as number
        score_prop = properties.get("score", {})
        assert score_prop.get("type") == "number"

    def test_digest_schema_structure(self):
        """JSON_SCHEMA_DIGEST must have proper structure."""
        assert JSON_SCHEMA_DIGEST.get("type") == "object"
        properties = JSON_SCHEMA_DIGEST.get("properties", {})
        assert len(properties) > 0, "Schema must have properties defined"


class TestValidateJsonFunction:
    """Test the generic validate_json function."""

    def test_validate_json_with_valid_data(self):
        """validate_json must return True for valid data."""
        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        }
        data = {"name": "test"}

        assert validate_json(data, schema) is True

    def test_validate_json_with_invalid_data(self):
        """validate_json must return False for invalid data."""
        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        }
        data = {"name": 123}  # Wrong type

        assert validate_json(data, schema) is False

    def test_validate_json_missing_required(self):
        """validate_json must return False when required field missing."""
        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        }
        data = {}  # Missing required

        assert validate_json(data, schema) is False
