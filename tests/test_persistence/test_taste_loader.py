"""
Tests for TasteLoader - YAML taste profile loader (TDD approach)

Tests written FIRST, then implementation follows.
"""

import pytest
import yaml
from pathlib import Path
from typing import Dict, Any

from cinetaste_v2.domain.taste_profile import TasteProfile, Rating


class TestLoadTasteProfile:
    """Tests for TasteLoader.load() - loading from YAML file."""

    @pytest.fixture
    def sample_yaml_content(self) -> str:
        """Sample YAML content for testing."""
        return """
metadata:
  owner: "test_user"
  version: "2.0"

canon_directors:
  "Андрей Тарковский":
    affinity: 10
    note: "Canon director"
    examples: ["Сталкер", "Солярис"]

indie_directors:
  "Джим Джармуш":
    affinity: 9
    note: "Favorite indie"

genre_preferences:
  indie:
    affinity: 9
    note: "Love indie"
  horror:
    affinity: -7
    note: "Dislike horror"

training_ratings:
  "test-movie-1":
    score: 10
    date: "2026-02-26"
    tags: ["classic"]

context_rules:
  - rule: "Evening for complex cinema"
    condition: "time > 19:00"
    modifier: 1.0

watchlist:
  - "upcoming-film"

avoidlist:
  - "bad-horror"
"""

    @pytest.fixture
    def sample_yaml_file(self, tmp_path: Path, sample_yaml_content: str) -> Path:
        """Create a sample YAML file for testing."""
        yaml_file = tmp_path / "taste.yaml"
        yaml_file.write_text(sample_yaml_content, encoding="utf-8")
        return yaml_file

    def test_load_taste_profile_from_valid_file(self, sample_yaml_file: Path):
        """TasteLoader.load() returns TasteProfile from valid YAML file."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        profile = loader.load(str(sample_yaml_file))

        assert isinstance(profile, TasteProfile)
        assert len(profile.genre_preferences) > 0
        assert "canon_directors" in profile.director_preferences

    def test_load_taste_profile_populates_genre_preferences(self, sample_yaml_file: Path):
        """Loaded profile has correct genre preferences."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        profile = loader.load(str(sample_yaml_file))

        assert profile.get_genre_affinity("indie") == 9
        assert profile.get_genre_affinity("horror") == -7

    def test_load_taste_profile_populates_director_preferences(self, sample_yaml_file: Path):
        """Loaded profile has correct director preferences."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        profile = loader.load(str(sample_yaml_file))

        assert profile.get_director_affinity("Андрей Тарковский") == 10
        assert profile.get_director_affinity("Джим Джармуш") == 9

    def test_load_taste_profile_populates_ratings(self, sample_yaml_file: Path):
        """Loaded profile has correct ratings."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        profile = loader.load(str(sample_yaml_file))

        assert "test-movie-1" in profile.ratings
        assert profile.ratings["test-movie-1"].score == 10

    def test_load_taste_profile_populates_context_rules(self, sample_yaml_file: Path):
        """Loaded profile has context rules."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        profile = loader.load(str(sample_yaml_file))

        assert len(profile.context_rules) == 1
        assert profile.context_rules[0]["rule"] == "Evening for complex cinema"

    def test_load_taste_profile_populates_lists(self, sample_yaml_file: Path):
        """Loaded profile has watchlist and avoidlist."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        profile = loader.load(str(sample_yaml_file))

        assert "upcoming-film" in profile.watchlist
        assert "bad-horror" in profile.avoidlist


class TestParseGenrePreferences:
    """Tests for TasteLoader._parse_genre_preferences()."""

    def test_parse_genre_preferences_returns_dict(self):
        """_parse_genre_preferences returns a dictionary."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {
            "genre_preferences": {
                "indie": {"affinity": 9, "note": "Love indie"},
                "horror": {"affinity": -7, "note": "Dislike"},
            }
        }

        result = loader._parse_genre_preferences(data)

        assert isinstance(result, dict)
        assert "indie" in result
        assert "horror" in result

    def test_parse_genre_preferences_handles_missing_section(self):
        """_parse_genre_preferences handles missing genre_preferences section."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {"other_section": {}}

        result = loader._parse_genre_preferences(data)

        assert result == {}

    def test_parse_genre_preferences_preserves_affinity_values(self):
        """_parse_genre_preferences preserves affinity values."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {
            "genre_preferences": {
                "indie": {"affinity": 9},
                "art_house": {"affinity": 8},
                "horror": {"affinity": -9},
            }
        }

        result = loader._parse_genre_preferences(data)

        assert result["indie"]["affinity"] == 9
        assert result["art_house"]["affinity"] == 8
        assert result["horror"]["affinity"] == -9


class TestParseDirectorPreferences:
    """Tests for TasteLoader._parse_director_preferences()."""

    def test_parse_director_preferences_returns_dict(self):
        """_parse_director_preferences returns a dictionary with canon and indie."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {
            "canon_directors": {
                "Tarkovsky": {"affinity": 10, "note": "Master"}
            },
            "indie_directors": {
                "Jarmusch": {"affinity": 9, "note": "Favorite"}
            }
        }

        result = loader._parse_director_preferences(data)

        assert "canon_directors" in result
        assert "indie_directors" in result

    def test_parse_director_preferences_handles_missing_canon(self):
        """_parse_director_preferences handles missing canon_directors section."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {
            "indie_directors": {
                "Jarmusch": {"affinity": 9}
            }
        }

        result = loader._parse_director_preferences(data)

        assert result["canon_directors"] == {}
        assert "indie_directors" in result

    def test_parse_director_preferences_handles_missing_indie(self):
        """_parse_director_preferences handles missing indie_directors section."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {
            "canon_directors": {
                "Tarkovsky": {"affinity": 10}
            }
        }

        result = loader._parse_director_preferences(data)

        assert "canon_directors" in result
        assert result["indie_directors"] == {}

    def test_parse_director_preferences_handles_empty_data(self):
        """_parse_director_preferences handles empty data."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {}

        result = loader._parse_director_preferences(data)

        assert result["canon_directors"] == {}
        assert result["indie_directors"] == {}


class TestParseContextRules:
    """Tests for parsing context rules from YAML."""

    def test_parse_context_rules_returns_list(self):
        """Context rules are parsed as a list."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {
            "context_rules": [
                {"rule": "Evening for complex cinema", "condition": "time > 19:00", "modifier": 1.0},
                {"rule": "No horror at night", "condition": "time > 22:00 AND genre = horror", "modifier": -5.0},
            ]
        }

        result = loader._parse_context_rules(data)

        assert isinstance(result, list)
        assert len(result) == 2

    def test_parse_context_rules_handles_missing_section(self):
        """_parse_context_rules handles missing context_rules section."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {"other_section": {}}

        result = loader._parse_context_rules(data)

        assert result == []


class TestHandleMissingFile:
    """Tests for graceful error handling when file is missing."""

    def test_handle_missing_file_returns_empty_profile(self, tmp_path: Path):
        """Loading a missing file returns an empty TasteProfile instead of crashing."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        missing_file = tmp_path / "nonexistent.yaml"

        profile = loader.load(str(missing_file))

        assert isinstance(profile, TasteProfile)
        assert profile.ratings == {}
        assert profile.genre_preferences == {}
        assert profile.director_preferences == {}

    def test_handle_missing_file_does_not_raise(self, tmp_path: Path):
        """Loading a missing file does not raise an exception."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        missing_file = tmp_path / "nonexistent.yaml"

        # Should not raise
        profile = loader.load(str(missing_file))
        assert profile is not None


class TestHandleInvalidYaml:
    """Tests for graceful error handling when YAML is invalid."""

    @pytest.fixture
    def invalid_yaml_file(self, tmp_path: Path) -> Path:
        """Create a file with invalid YAML content."""
        yaml_file = tmp_path / "invalid.yaml"
        yaml_file.write_text("""
invalid_yaml: [
  unclosed bracket
  """, encoding="utf-8")
        return yaml_file

    def test_handle_invalid_yaml_returns_empty_profile(self, invalid_yaml_file: Path):
        """Loading invalid YAML returns an empty TasteProfile instead of crashing."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        profile = loader.load(str(invalid_yaml_file))

        assert isinstance(profile, TasteProfile)
        assert profile.ratings == {}
        assert profile.genre_preferences == {}

    def test_handle_invalid_yaml_does_not_raise(self, invalid_yaml_file: Path):
        """Loading invalid YAML does not raise an exception."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()

        # Should not raise
        profile = loader.load(str(invalid_yaml_file))
        assert profile is not None


class TestParseRatings:
    """Tests for TasteLoader._parse_ratings()."""

    def test_parse_ratings_returns_dict_of_ratings(self):
        """_parse_ratings returns a dict mapping movie_id to Rating objects."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {
            "training_ratings": {
                "apocalypse-now": {
                    "score": 10,
                    "date": "2026-02-26",
                    "tags": ["coppola", "war"],
                    "note": "Masterpiece"
                },
                "indie-film": {
                    "score": 8,
                    "date": "2026-02-20",
                    "tags": ["indie"]
                }
            }
        }

        result = loader._parse_ratings(data)

        assert isinstance(result, dict)
        assert "apocalypse-now" in result
        assert isinstance(result["apocalypse-now"], Rating)
        assert result["apocalypse-now"].score == 10

    def test_parse_ratings_handles_missing_section(self):
        """_parse_ratings handles missing training_ratings section."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {"other_section": {}}

        result = loader._parse_ratings(data)

        assert result == {}

    def test_parse_ratings_handles_rating_without_score(self):
        """_parse_ratings handles ratings without score field."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {
            "training_ratings": {
                "unscored-movie": {
                    "date": "2026-02-26",
                    "note": "Seen but not rated"
                }
            }
        }

        result = loader._parse_ratings(data)

        assert "unscored-movie" in result
        assert result["unscored-movie"].score is None

    def test_parse_ratings_sets_movie_id_from_key(self):
        """_parse_ratings uses the dict key as movie_id."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        loader = TasteLoader()
        data = {
            "training_ratings": {
                "my-favorite-film": {
                    "score": 9
                }
            }
        }

        result = loader._parse_ratings(data)

        assert result["my-favorite-film"].movie_id == "my-favorite-film"


class TestLoadRealTasteYaml:
    """Integration tests using the real taste.yaml file."""

    def test_load_real_taste_yaml_if_exists(self):
        """Load the real taste.yaml file from project root if it exists."""
        from cinetaste_v2.persistence.taste_loader import TasteLoader

        # Check if the real taste.yaml exists
        real_yaml = Path("/home/pets/zoo/CineTaste_v2/taste.yaml")

        if not real_yaml.exists():
            pytest.skip("Real taste.yaml not yet copied to v2")

        loader = TasteLoader()
        profile = loader.load(str(real_yaml))

        assert isinstance(profile, TasteProfile)

        # Verify known content from the real YAML
        assert profile.get_director_affinity("Андрей Тарковский") == 10
        assert profile.get_director_affinity("Федерико Феллини") == 10
        assert profile.get_director_affinity("Джим Джармуш") == 9

        # Genre preferences
        assert profile.get_genre_affinity("indie") == 9
        assert profile.get_genre_affinity("horror") == -7

        # Ratings
        assert "Апокалипсис сегодня" in profile.ratings
        assert profile.ratings["Апокалипсис сегодня"].score == 10
