"""
Tests for TasteProfile domain model (TDD approach)

Tests written FIRST, then implementation follows.
"""

import pytest
from datetime import date
from dataclasses import fields

from cinetaste_v2.domain.taste_profile import Rating, TasteProfile


class TestRatingCreation:
    """Tests for Rating dataclass creation."""

    def test_rating_creation_with_all_fields(self):
        """Rating can be created with all fields."""
        rating = Rating(
            movie_id="test-movie-123",
            score=8,
            comment="Great film!",
            date="2026-02-20",
            tags=["drama", "indie"],
        )
        assert rating.movie_id == "test-movie-123"
        assert rating.score == 8
        assert rating.comment == "Great film!"
        assert rating.date == "2026-02-20"
        assert rating.tags == ["drama", "indie"]

    def test_rating_creation_minimal(self):
        """Rating can be created with just movie_id."""
        rating = Rating(movie_id="minimal-movie")
        assert rating.movie_id == "minimal-movie"
        assert rating.score is None
        assert rating.comment == ""
        assert rating.tags == []

    def test_rating_creation_with_sample_data(self, sample_rating_data):
        """Rating can be created from sample fixture data."""
        rating = Rating(**sample_rating_data)
        assert rating.movie_id == "rated-movie-456"
        assert rating.score == 8
        assert rating.comment == "Great film!"

    def test_rating_str_with_score(self):
        """Rating string representation includes score."""
        rating = Rating(movie_id="test-movie", score=7)
        assert str(rating) == "test-movie: 7/10"

    def test_rating_str_without_score(self):
        """Rating string representation shows no score when missing."""
        rating = Rating(movie_id="test-movie")
        assert str(rating) == "test-movie: (no score)"


class TestTasteProfileCreation:
    """Tests for TasteProfile dataclass creation."""

    def test_taste_profile_creation_empty(self):
        """TasteProfile can be created with no data."""
        profile = TasteProfile()
        assert profile.ratings == {}
        assert profile.genre_preferences == {}
        assert profile.director_preferences == {}
        assert profile.actor_preferences == {}
        assert profile.context_rules == []
        assert profile.watchlist == []
        assert profile.avoidlist == []

    def test_taste_profile_creation_with_sample_data(self, sample_taste_profile_data):
        """TasteProfile can be created from sample fixture data."""
        # Convert rating dicts to Rating objects
        ratings = {
            movie_id: Rating(**rating_data)
            for movie_id, rating_data in sample_taste_profile_data["ratings"].items()
        }

        profile = TasteProfile(
            ratings=ratings,
            genre_preferences=sample_taste_profile_data["genre_preferences"],
            director_preferences=sample_taste_profile_data["director_preferences"],
            actor_preferences=sample_taste_profile_data["actor_preferences"],
            context_rules=sample_taste_profile_data["context_rules"],
            watchlist=sample_taste_profile_data["watchlist"],
            avoidlist=sample_taste_profile_data["avoidlist"],
        )

        assert len(profile.ratings) == 2
        assert "apocalypse-now" in profile.ratings
        assert profile.genre_preferences["indie"]["affinity"] == 9
        assert "canon_directors" in profile.director_preferences
        assert "indie_directors" in profile.director_preferences

    def test_taste_profile_has_required_fields(self):
        """TasteProfile has all required fields per spec."""
        profile = TasteProfile()
        field_names = {f.name for f in fields(profile)}

        required_fields = {
            "ratings",
            "genre_preferences",
            "director_preferences",
            "actor_preferences",
            "context_rules",
            "watchlist",
            "avoidlist",
        }

        assert required_fields.issubset(field_names)


class TestTasteProfileToJson:
    """Tests for TasteProfile.to_json() - AI-first output."""

    def test_taste_profile_to_json_returns_dict(self):
        """to_json() returns a dictionary."""
        profile = TasteProfile()
        result = profile.to_json()
        assert isinstance(result, dict)

    def test_taste_profile_to_json_has_required_keys(self):
        """to_json() output has all required keys for AI parsing."""
        profile = TasteProfile()
        result = profile.to_json()

        required_keys = {
            "ratings",
            "genre_preferences",
            "director_preferences",
            "actor_preferences",
            "context_rules",
            "watchlist",
            "avoidlist",
        }

        assert required_keys.issubset(result.keys())

    def test_taste_profile_to_json_is_serializable(self, json_output_validator):
        """to_json() output is JSON serializable."""
        rating = Rating(movie_id="test", score=8, comment="Good", date="2026-02-20", tags=["drama"])
        profile = TasteProfile(
            ratings={"test": rating},
            genre_preferences={"drama": {"affinity": 8}},
            director_preferences={
                "canon_directors": {"Director A": {"affinity": 10}},
                "indie_directors": {"Director B": {"affinity": 7}},
            },
        )

        # This should not raise
        parsed = json_output_validator(profile)
        assert parsed["ratings"]["test"]["score"] == 8

    def test_taste_profile_to_json_converts_ratings_to_dict(self):
        """to_json() converts Rating objects to dictionaries."""
        rating = Rating(
            movie_id="movie-1",
            score=9,
            comment="Excellent",
            date="2026-02-15",
            tags=["classic"],
        )
        profile = TasteProfile(ratings={"movie-1": rating})

        result = profile.to_json()

        assert isinstance(result["ratings"], dict)
        assert result["ratings"]["movie-1"]["movie_id"] == "movie-1"
        assert result["ratings"]["movie-1"]["score"] == 9
        assert result["ratings"]["movie-1"]["comment"] == "Excellent"


class TestGetGenreAffinity:
    """Tests for TasteProfile.get_genre_affinity() method."""

    def test_get_genre_affinity_positive(self):
        """get_genre_affinity returns positive affinity for liked genre."""
        profile = TasteProfile(
            genre_preferences={
                "indie": {"affinity": 9, "note": "Love indie films"},
                "drama": {"affinity": 7, "note": "Good genre"},
            }
        )

        assert profile.get_genre_affinity("indie") == 9
        assert profile.get_genre_affinity("drama") == 7

    def test_get_genre_affinity_negative(self):
        """get_genre_affinity returns negative affinity for disliked genre."""
        profile = TasteProfile(
            genre_preferences={
                "horror": {"affinity": -7, "note": "Dislike horror"},
                "action": {"affinity": -3, "note": "Not my thing"},
            }
        )

        assert profile.get_genre_affinity("horror") == -7
        assert profile.get_genre_affinity("action") == -3

    def test_get_genre_affinity_unknown(self):
        """get_genre_affinity returns 0 for unknown genre."""
        profile = TasteProfile(
            genre_preferences={
                "drama": {"affinity": 8},
            }
        )

        assert profile.get_genre_affinity("unknown") == 0
        assert profile.get_genre_affinity("comedy") == 0

    def test_get_genre_affinity_case_insensitive(self):
        """get_genre_affinity is case insensitive."""
        profile = TasteProfile(
            genre_preferences={
                "drama": {"affinity": 8},
            }
        )

        assert profile.get_genre_affinity("Drama") == 8
        assert profile.get_genre_affinity("DRAMA") == 8
        assert profile.get_genre_affinity("Drama".lower()) == 8


class TestGetDirectorAffinity:
    """Tests for TasteProfile.get_director_affinity() method."""

    def test_get_director_affinity_canon(self):
        """get_director_affinity returns high affinity for canon directors."""
        profile = TasteProfile(
            director_preferences={
                "canon_directors": {
                    "Andrei Tarkovsky": {"affinity": 10, "note": "Master"},
                    "Federico Fellini": {"affinity": 10, "note": "Italian genius"},
                },
                "indie_directors": {},
            }
        )

        assert profile.get_director_affinity("Andrei Tarkovsky") == 10
        assert profile.get_director_affinity("Federico Fellini") == 10

    def test_get_director_affinity_indie(self):
        """get_director_affinity returns affinity for indie directors."""
        profile = TasteProfile(
            director_preferences={
                "canon_directors": {},
                "indie_directors": {
                    "Jim Jarmusch": {"affinity": 9, "note": "Favorite indie"},
                    "Lars von Trier": {"affinity": 7, "note": "Interesting"},
                },
            }
        )

        assert profile.get_director_affinity("Jim Jarmusch") == 9
        assert profile.get_director_affinity("Lars von Trier") == 7

    def test_get_director_affinity_unknown(self):
        """get_director_affinity returns 0 for unknown director."""
        profile = TasteProfile(
            director_preferences={
                "canon_directors": {"Some Director": {"affinity": 10}},
                "indie_directors": {"Another Director": {"affinity": 8}},
            }
        )

        assert profile.get_director_affinity("Unknown Director") == 0
        assert profile.get_director_affinity("New Filmmaker") == 0

    def test_get_director_affinity_canon_takes_precedence(self):
        """get_director_affinity checks canon before indie."""
        profile = TasteProfile(
            director_preferences={
                "canon_directors": {"Director X": {"affinity": 10}},
                "indie_directors": {"Director X": {"affinity": 5}},
            }
        )

        # Canon should be checked first
        assert profile.get_director_affinity("Director X") == 10

    def test_get_director_affinity_handles_missing_preferences(self):
        """get_director_affinity handles missing director_preferences structure."""
        profile = TasteProfile(director_preferences={})

        assert profile.get_director_affinity("Any Director") == 0


class TestGetActorAffinity:
    """Tests for TasteProfile.get_actor_affinity() method."""

    def test_get_actor_affinity_positive(self):
        """get_actor_affinity returns positive affinity for liked actor."""
        profile = TasteProfile(
            actor_preferences={
                "Timothee Chalamet": {"affinity": 9, "note": "Great actor"},
                "Saoirse Ronan": {"affinity": 8, "note": "Excellent"},
            }
        )

        assert profile.get_actor_affinity("Timothee Chalamet") == 9
        assert profile.get_actor_affinity("Saoirse Ronan") == 8

    def test_get_actor_affinity_negative(self):
        """get_actor_affinity returns negative affinity for disliked actor."""
        profile = TasteProfile(
            actor_preferences={
                "Some Actor": {"affinity": -5, "note": "Not a fan"},
            }
        )

        assert profile.get_actor_affinity("Some Actor") == -5

    def test_get_actor_affinity_unknown(self):
        """get_actor_affinity returns 0 for unknown actor."""
        profile = TasteProfile(
            actor_preferences={
                "Known Actor": {"affinity": 7},
            }
        )

        assert profile.get_actor_affinity("Unknown Actor") == 0

    def test_get_actor_affinity_empty_preferences(self):
        """get_actor_affinity handles empty actor_preferences."""
        profile = TasteProfile(actor_preferences={})

        assert profile.get_actor_affinity("Any Actor") == 0
