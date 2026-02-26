"""
CineTaste v2 - Shared Test Fixtures

TDD fixtures for deterministic testing.
All dates are fixed for reproducibility.
"""

import pytest
from datetime import date, datetime, timedelta
from typing import Dict, Any, List

# Fixed reference date for all determinism tests
REFERENCE_DATE = date(2026, 2, 26)


@pytest.fixture
def reference_date() -> date:
    """Fixed reference date for determinism tests."""
    return REFERENCE_DATE


@pytest.fixture
def reference_datetime() -> datetime:
    """Fixed reference datetime for determinism tests."""
    return datetime(2026, 2, 26, 14, 30, 0)


@pytest.fixture
def sample_showtime_data() -> Dict[str, Any]:
    """Sample showtime data for tests."""
    return {
        "time": "18:30",
        "price": 350,
        "format": "2D",
        "hall_type": "standard",
        "pushkin_card": True,
        "date": REFERENCE_DATE,
    }


@pytest.fixture
def sample_movie_data() -> Dict[str, Any]:
    """Sample movie data for tests."""
    return {
        "id": "test-movie-123",
        "title": "Test Movie",
        "original_title": "Le Film Test",
        "year": 2024,
        "genres": ["drama", "thriller"],
        "duration": 120,
        "age_rating": "16+",
        "directors": ["Test Director"],
        "actors": ["Actor One", "Actor Two"],
        "description": "A test movie for unit testing.",
        "source": "test_cinema",
        "source_url": "/film/test-movie-123",
        "first_screening_date": REFERENCE_DATE,
        "last_screening_date": REFERENCE_DATE + timedelta(days=7),
        "available_dates": [REFERENCE_DATE, REFERENCE_DATE + timedelta(days=1)],
        "is_premiere": False,
        "is_preview": False,
        "tags": ["test"],
    }


@pytest.fixture
def sample_rating_data() -> Dict[str, Any]:
    """Sample rating data for tests."""
    return {
        "movie_id": "rated-movie-456",
        "score": 8,
        "comment": "Great film!",
        "date": "2026-02-20",
        "tags": ["drama", "indie"],
    }


@pytest.fixture
def sample_taste_profile_data() -> Dict[str, Any]:
    """Sample taste profile data for tests."""
    return {
        "ratings": {
            "apocalypse-now": {
                "movie_id": "apocalypse-now",
                "score": 10,
                "comment": "Masterpiece",
                "date": "2026-02-15",
                "tags": ["coppola", "1970s", "war", "classic"],
            },
            "indie-film-x": {
                "movie_id": "indie-film-x",
                "score": 8,
                "comment": "Good indie",
                "date": "2026-02-10",
                "tags": ["indie", "drama"],
            },
        },
        "genre_preferences": {
            "indie": {"affinity": 9, "note": "Love indie films"},
            "art_house": {"affinity": 9, "note": "Arthouse fan"},
            "horror": {"affinity": -7, "note": "Dislike horror"},
        },
        "director_preferences": {
            "canon_directors": {
                "Андрей Тарковский": {"affinity": 10, "note": "Canon"},
                "Федерико Феллини": {"affinity": 10, "note": "Canon"},
            },
            "indie_directors": {
                "Джим Джармуш": {"affinity": 9, "note": "Favorite indie"},
            },
        },
        "actor_preferences": {},
        "context_rules": [
            {
                "rule": "Evening for complex cinema",
                "condition": "time > 19:00",
                "modifier": 1.0,
            }
        ],
        "watchlist": ["upcoming-indie-film"],
        "avoidlist": ["horror-movie-x"],
    }


@pytest.fixture
def sample_context() -> Dict[str, Any]:
    """Sample context for scoring tests."""
    return {
        "current_time": datetime(2026, 2, 26, 19, 0, 0),
        "is_weekend": False,
        "reference_date": REFERENCE_DATE,
    }


@pytest.fixture
def sample_scoring_settings() -> Dict[str, Any]:
    """Sample scoring settings for TasteEngine."""
    return {
        "taste": {
            "scoring_weights": {
                "genre_affinity": 0.30,
                "director_affinity": 0.15,
                "actor_affinity": 0.10,
                "historical_ratings": 0.25,
                "context_rules": 0.05,
                "inferred_patterns": 0.15,
            }
        },
        "recommendations": {
            "thresholds": {
                "must_see": 8.0,
                "recommended": 6.0,
                "maybe": 4.0,
            }
        },
    }


# Determinism test helper
@pytest.fixture
def determinism_test_runner():
    """
    Helper to run determinism tests.
    Usage: determinism_test_runner(function, *args, iterations=100)
    """
    def run_determinism_test(func, *args, iterations=100, **kwargs):
        """Run function multiple times and verify same result each time."""
        results = [func(*args, **kwargs) for _ in range(iterations)]
        unique_results = set()
        for r in results:
            # Convert to hashable for set comparison
            if isinstance(r, dict):
                unique_results.add(tuple(sorted(r.items())))
            elif isinstance(r, list):
                unique_results.add(tuple(r))
            else:
                unique_results.add(r)

        assert len(unique_results) == 1, (
            f"Non-deterministic: got {len(unique_results)} different results "
            f"from {iterations} calls"
        )
        return results[0]

    return run_determinism_test


# AI-first test helper
@pytest.fixture
def json_output_validator():
    """
    Helper to validate JSON output is AI-parseable.
    """
    import json

    def validate_json_output(obj, required_fields: List[str] = None) -> Dict[str, Any]:
        """Validate that object can be serialized to JSON and has required fields."""
        # Try to serialize
        if hasattr(obj, 'to_json'):
            json_dict = obj.to_json()
        elif hasattr(obj, 'model_dump'):
            json_dict = obj.model_dump()
        elif isinstance(obj, dict):
            json_dict = obj
        else:
            json_dict = obj.__dict__

        # Verify it's JSON serializable
        json_str = json.dumps(json_dict, ensure_ascii=False, default=str)
        parsed = json.loads(json_str)

        # Check required fields
        if required_fields:
            missing = set(required_fields) - set(parsed.keys())
            assert not missing, f"Missing required fields: {missing}"

        return parsed

    return validate_json_output


# Test data directory
@pytest.fixture
def test_data_dir(tmp_path):
    """Temporary directory for test data."""
    data_dir = tmp_path / "test_data"
    data_dir.mkdir(exist_ok=True)
    return data_dir


@pytest.fixture
def test_log_dir(tmp_path):
    """Temporary directory for test logs."""
    log_dir = tmp_path / "logs"
    log_dir.mkdir(exist_ok=True)
    return log_dir
