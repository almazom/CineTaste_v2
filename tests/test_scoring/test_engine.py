"""
Tests for TasteEngine scoring logic.

TDD approach: Tests written FIRST, then implementation.
CRITICAL: All scoring MUST be deterministic - same inputs produce same outputs.
"""

import pytest
from datetime import date, datetime
from typing import Dict, Any

from cinetaste_v2.domain.movie import Movie, MovieCategory, Showtime
from cinetaste_v2.domain.taste_profile import TasteProfile, Rating
from cinetaste_v2.scoring.engine import TasteEngine, ScoringResult

from tests.factories import (
    MovieFactory,
    TasteProfileFactory,
    ScoringSettingsFactory,
    ScoringContextFactory,
    REFERENCE_DATE,
)


class TestScoringDeterminism:
    """Critical: Scoring must be 100% deterministic."""

    def test_scoring_determinism(self):
        """
        100 calls with same inputs must produce identical scores.
        This is CRITICAL for AI-first design.
        """
        # Create deterministic test data
        movie_data = MovieFactory.create(
            id="determinism-test",
            title="Test Movie",
            genres=["drama", "indie"],
            directors=["Джим Джармуш"],
        )
        movie = Movie(**movie_data)

        profile_data = TasteProfileFactory.create()
        profile = TasteProfile(**profile_data)

        settings = ScoringSettingsFactory.create()
        context = ScoringContextFactory.create()

        engine = TasteEngine(profile, settings)

        # Run 100 times and collect all scores
        scores = []
        explanations = []
        for _ in range(100):
            result = engine.score_movie(movie, context)
            scores.append(result.score)
            explanations.append(result.explanation)

        # All scores must be identical
        assert len(set(scores)) == 1, f"Scores vary: min={min(scores)}, max={max(scores)}"
        assert len(set(explanations)) == 1, "Explanations vary"

        # Verify the single value
        assert scores[0] >= 0.0
        assert scores[0] <= 10.0


class TestBasicScoring:
    """Basic scoring functionality tests."""

    def test_score_movie_basic(self):
        """Basic scoring with neutral preferences."""
        movie = Movie(
            id="basic-movie",
            title="Basic Test Movie",
            genres=["drama"],  # Neutral genre
            directors=["Unknown Director"],
            actors=["Unknown Actor"],
        )

        profile = TasteProfile(
            genre_preferences={"drama": {"affinity": 0}},  # Neutral
            director_preferences={},
            actor_preferences={},
        )

        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        result = engine.score_movie(movie, {})

        # Should start at 5.0 (neutral) with minimal adjustments
        assert isinstance(result, ScoringResult)
        assert 0.0 <= result.score <= 10.0
        assert result.explanation is not None
        assert isinstance(result.breakdown, dict)

    def test_score_movie_with_genre_affinity(self):
        """Genre affinity should boost score."""
        movie = Movie(
            id="indie-movie",
            title="Indie Film",
            genres=["indie", "art_house"],  # High affinity genres
        )

        profile = TasteProfile(
            genre_preferences={
                "indie": {"affinity": 9},
                "art_house": {"affinity": 9},
            },
        )

        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        result = engine.score_movie(movie, {})

        # Should be significantly higher than neutral
        assert result.score > 6.0, f"Expected higher score for liked genres, got {result.score}"
        assert "genre" in result.breakdown

    def test_score_movie_with_director_affinity(self):
        """Director affinity should boost score."""
        movie = Movie(
            id="tarkovsky-movie",
            title="Stalker",
            genres=["drama", "sci_fi"],
            directors=["Андрей Тарковский"],
        )

        profile = TasteProfile(
            genre_preferences={"drama": {"affinity": 5}},
            director_preferences={
                "canon_directors": {
                    "Андрей Тарковский": {"affinity": 10},
                }
            },
        )

        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        result = engine.score_movie(movie, {})

        # Should get boost from canon director
        assert result.score > 5.5, f"Expected boost for canon director, got {result.score}"

    def test_score_movie_with_watchlist(self):
        """Watchlisted movies should get +2.0 boost."""
        movie = Movie(
            id="watchlist-movie",
            title="Must Watch",
            genres=["drama"],
        )

        profile = TasteProfile(
            genre_preferences={"drama": {"affinity": 0}},  # Neutral
            watchlist=["watchlist-movie"],  # This movie is in watchlist
        )

        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        result = engine.score_movie(movie, {})

        # Should get +2.0 from watchlist
        assert result.score >= 6.8, f"Expected +2 boost from watchlist, got {result.score}"
        assert "watchlist" in result.explanation.lower() or "списке" in result.explanation.lower()

    def test_score_movie_with_avoidlist(self):
        """Avoidlisted movies should get -5.0 penalty."""
        movie = Movie(
            id="avoid-movie",
            title="Must Avoid",
            genres=["drama"],
        )

        profile = TasteProfile(
            genre_preferences={"drama": {"affinity": 0}},  # Neutral
            avoidlist=["avoid-movie"],  # This movie is in avoidlist
        )

        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        result = engine.score_movie(movie, {})

        # Should get -5.0 from avoidlist
        assert result.score <= 1.0, f"Expected -5 penalty from avoidlist, got {result.score}"

    def test_score_movie_with_hated_genre(self):
        """Hated genre (affinity <= -8) should give -3.0 penalty."""
        movie = Movie(
            id="horror-movie",
            title="Scary Movie",
            genres=["horror", "thriller"],
        )

        profile = TasteProfile(
            genre_preferences={
                "horror": {"affinity": -8},  # Hated
                "thriller": {"affinity": 0},
            },
        )

        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        result = engine.score_movie(movie, {})

        # Should get -3.0 penalty for hated genre
        assert result.score < 3.0, f"Expected penalty for hated genre, got {result.score}"


class TestMovieCategorization:
    """Test movie categorization based on score."""

    def test_categorize_movie_must_see(self):
        """Score >= 8 should be MUST_SEE."""
        profile = TasteProfile()
        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        category = engine.categorize_movie(8.0)
        assert category == MovieCategory.MUST_SEE

        category = engine.categorize_movie(9.5)
        assert category == MovieCategory.MUST_SEE

        category = engine.categorize_movie(10.0)
        assert category == MovieCategory.MUST_SEE

    def test_categorize_movie_recommended(self):
        """Score >= 6 and < 8 should be RECOMMENDED."""
        profile = TasteProfile()
        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        category = engine.categorize_movie(6.0)
        assert category == MovieCategory.RECOMMENDED

        category = engine.categorize_movie(7.0)
        assert category == MovieCategory.RECOMMENDED

        category = engine.categorize_movie(7.99)
        assert category == MovieCategory.RECOMMENDED

    def test_categorize_movie_maybe(self):
        """Score >= 4 and < 6 should be MAYBE."""
        profile = TasteProfile()
        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        category = engine.categorize_movie(4.0)
        assert category == MovieCategory.MAYBE

        category = engine.categorize_movie(5.0)
        assert category == MovieCategory.MAYBE

        category = engine.categorize_movie(5.99)
        assert category == MovieCategory.MAYBE

    def test_categorize_movie_avoid(self):
        """Score < 4 should be AVOID."""
        profile = TasteProfile()
        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        category = engine.categorize_movie(0.0)
        assert category == MovieCategory.AVOID

        category = engine.categorize_movie(2.0)
        assert category == MovieCategory.AVOID

        category = engine.categorize_movie(3.99)
        assert category == MovieCategory.AVOID


class TestScoringResultOutput:
    """Test ScoringResult output format."""

    def test_output_is_json(self):
        """ScoringResult.to_json() must produce valid JSON-serializable dict."""
        movie = Movie(
            id="json-test",
            title="JSON Test",
            genres=["drama"],
        )

        profile = TasteProfile(
            genre_preferences={"drama": {"affinity": 5}},
        )

        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        result = engine.score_movie(movie, {})
        json_output = result.to_json()

        # Must be a dict
        assert isinstance(json_output, dict)

        # Must have required keys
        assert "score" in json_output
        assert "explanation" in json_output
        assert "breakdown" in json_output

        # Values must be JSON-serializable types
        assert isinstance(json_output["score"], (int, float))
        assert isinstance(json_output["explanation"], str)
        assert isinstance(json_output["breakdown"], dict)

        # Score must be clamped to 0-10
        assert 0.0 <= json_output["score"] <= 10.0


class TestScoringWeights:
    """Test that scoring weights are correctly applied."""

    def test_genre_weight_applied(self):
        """Genre affinity weight (0.30) should be applied correctly."""
        movie = Movie(
            id="weight-test",
            title="Weight Test",
            genres=["indie"],  # affinity 9
        )

        profile = TasteProfile(
            genre_preferences={"indie": {"affinity": 10}},
        )

        settings = ScoringSettingsFactory.create(genre_weight=0.30)
        engine = TasteEngine(profile, settings)

        result = engine.score_movie(movie, {})

        # Genre score: avg_affinity * 0.5 = 10 * 0.5 = 5.0
        # Applied weight: 5.0 * 0.30 = 1.5
        # Base: 5.0 + 1.5 = 6.5 (approximately)
        assert result.score > 5.0

    def test_clamp_to_range(self):
        """Scores must be clamped to 0-10 range."""
        # Create a movie that would score very high
        movie = Movie(
            id="super-movie",
            title="Super Movie",
            genres=["indie", "art_house"],  # Both loved
            directors=["Андрей Тарковский"],  # Canon director
        )
        movie.is_preview = True

        # Add to watchlist for extra boost
        profile = TasteProfile(
            genre_preferences={
                "indie": {"affinity": 10},
                "art_house": {"affinity": 10},
            },
            director_preferences={
                "canon_directors": {
                    "Андрей Тарковский": {"affinity": 10},
                }
            },
            watchlist=["super-movie"],
        )

        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        result = engine.score_movie(movie, {})

        # Even with all boosts, must be <= 10
        assert result.score <= 10.0, f"Score {result.score} exceeds maximum"

        # Test lower bound with avoidlist + hated genre
        bad_movie = Movie(
            id="terrible-movie",
            title="Terrible Movie",
            genres=["horror"],  # Hated
        )

        profile_bad = TasteProfile(
            genre_preferences={"horror": {"affinity": -10}},
            avoidlist=["terrible-movie"],
        )

        engine_bad = TasteEngine(profile_bad, settings)
        result_bad = engine_bad.score_movie(bad_movie, {})

        # Must be >= 0
        assert result_bad.score >= 0.0, f"Score {result_bad.score} below minimum"


class TestScoringBreakdown:
    """Test that breakdown provides detailed scoring information."""

    def test_breakdown_contains_components(self):
        """Breakdown should contain individual scoring components."""
        movie = Movie(
            id="breakdown-test",
            title="Breakdown Test",
            genres=["indie"],
            directors=["Джим Джармуш"],
            actors=["Some Actor"],
        )

        profile = TasteProfile(
            genre_preferences={"indie": {"affinity": 8}},
            director_preferences={
                "indie_directors": {
                    "Джим Джармуш": {"affinity": 9},
                }
            },
            actor_preferences={"Some Actor": {"affinity": 5}},
        )

        settings = ScoringSettingsFactory.create()
        engine = TasteEngine(profile, settings)

        result = engine.score_movie(movie, {})

        # Breakdown should have genre component
        assert "genre" in result.breakdown

        # All values should be numeric
        for key, value in result.breakdown.items():
            assert isinstance(value, (int, float)), f"Breakdown[{key}] is not numeric"
