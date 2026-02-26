"""
TasteLoader - YAML taste profile loader.

Loads user taste preferences from YAML files with graceful error handling.
Implements graceful degradation: returns empty profile on errors instead of crashing.
"""

from pathlib import Path
from typing import Dict, Any

import yaml

from cinetaste_v2.domain.taste_profile import TasteProfile, Rating


class TasteLoader:
    """
    Load TasteProfile from YAML files.

    Features:
    - Graceful error handling: returns empty profile on missing/invalid files
    - Parses genre_preferences, director_preferences, ratings, context_rules
    - Supports both canon_directors and indie_directors sections

    Usage:
        loader = TasteLoader()
        profile = loader.load("taste.yaml")
    """

    def load(self, path: str) -> TasteProfile:
        """
        Load a TasteProfile from a YAML file.

        Args:
            path: Path to the YAML file

        Returns:
            TasteProfile with loaded data, or empty profile on error
        """
        try:
            yaml_path = Path(path)

            if not yaml_path.exists():
                return TasteProfile()

            with open(yaml_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)

            if data is None:
                return TasteProfile()

            return TasteProfile(
                ratings=self._parse_ratings(data),
                genre_preferences=self._parse_genre_preferences(data),
                director_preferences=self._parse_director_preferences(data),
                actor_preferences=self._parse_actor_preferences(data),
                context_rules=self._parse_context_rules(data),
                watchlist=self._parse_watchlist(data),
                avoidlist=self._parse_avoidlist(data),
            )

        except yaml.YAMLError:
            return TasteProfile()
        except Exception:
            return TasteProfile()

    def _parse_genre_preferences(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse genre preferences from YAML data.

        Args:
            data: Parsed YAML data

        Returns:
            Dictionary of genre preferences, empty if not found
        """
        return data.get("genre_preferences", {})

    def _parse_director_preferences(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse director preferences from YAML data.

        Handles both canon_directors and indie_directors sections.

        Args:
            data: Parsed YAML data

        Returns:
            Dictionary with 'canon_directors' and 'indie_directors' keys
        """
        return {
            "canon_directors": data.get("canon_directors", {}),
            "indie_directors": data.get("indie_directors", {}),
        }

    def _parse_ratings(self, data: Dict[str, Any]) -> Dict[str, Rating]:
        """
        Parse training ratings from YAML data.

        Args:
            data: Parsed YAML data

        Returns:
            Dictionary mapping movie_id to Rating objects
        """
        ratings_data = data.get("training_ratings", {})
        ratings = {}

        for movie_id, rating_data in ratings_data.items():
            if isinstance(rating_data, dict):
                ratings[movie_id] = Rating(
                    movie_id=movie_id,
                    score=rating_data.get("score"),
                    comment=rating_data.get("note", ""),
                    date=rating_data.get("date", ""),
                    tags=rating_data.get("tags", []),
                )

        return ratings

    def _parse_actor_preferences(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse actor preferences from YAML data."""
        return data.get("actor_preferences", {})

    def _parse_context_rules(self, data: Dict[str, Any]) -> list:
        """Parse context rules from YAML data."""
        return data.get("context_rules", [])

    def _parse_watchlist(self, data: Dict[str, Any]) -> list:
        """Parse watchlist from YAML data."""
        watchlist = data.get("watchlist", [])
        if isinstance(watchlist, dict):
            # Handle empty dict case (YAML with just comments)
            return []
        return watchlist if isinstance(watchlist, list) else []

    def _parse_avoidlist(self, data: Dict[str, Any]) -> list:
        """Parse avoidlist from YAML data."""
        avoidlist = data.get("avoidlist", [])
        if isinstance(avoidlist, dict):
            return []
        return avoidlist if isinstance(avoidlist, list) else []
