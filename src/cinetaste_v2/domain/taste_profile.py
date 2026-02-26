"""
TasteProfile domain model - user taste preferences and ratings.

Pure domain model with NO external dependencies.
AI-first JSON output for LLM consumption.
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Dict, Any, List


@dataclass
class Rating:
    """User rating for a movie."""
    movie_id: str
    score: Optional[int] = None
    comment: str = ""
    date: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    tags: List[str] = field(default_factory=list)

    def __str__(self) -> str:
        if self.score is not None:
            return f"{self.movie_id}: {self.score}/10"
        return f"{self.movie_id}: (no score)"

    def to_dict(self) -> Dict[str, Any]:
        """Convert Rating to dictionary for JSON serialization."""
        return {
            "movie_id": self.movie_id,
            "score": self.score,
            "comment": self.comment,
            "date": self.date,
            "tags": self.tags,
        }


@dataclass
class TasteProfile:
    """
    Complete user taste profile.

    Attributes:
        ratings: Dict mapping movie_id to Rating
        genre_preferences: Dict with genre affinity scores
        director_preferences: Dict with canon_directors and indie_directors
        actor_preferences: Dict with actor affinity scores
        context_rules: List of context-based modifiers
        watchlist: List of movie IDs to watch
        avoidlist: List of movie IDs to avoid
    """
    ratings: Dict[str, Rating] = field(default_factory=dict)
    genre_preferences: Dict[str, Any] = field(default_factory=dict)
    director_preferences: Dict[str, Any] = field(default_factory=dict)
    actor_preferences: Dict[str, Any] = field(default_factory=dict)
    context_rules: List[Dict] = field(default_factory=list)
    watchlist: List[str] = field(default_factory=list)
    avoidlist: List[str] = field(default_factory=list)

    def get_genre_affinity(self, genre: str) -> int:
        """
        Get affinity score for a genre.

        Args:
            genre: Genre name (case-insensitive)

        Returns:
            Affinity score (positive = like, negative = dislike, 0 = unknown)
        """
        pref = self.genre_preferences.get(genre.lower())
        if isinstance(pref, dict):
            return pref.get("affinity", 0)
        return 0

    def get_director_affinity(self, director: str) -> int:
        """
        Get affinity score for a director.

        Checks canon_directors first, then indie_directors.

        Args:
            director: Director name

        Returns:
            Affinity score (positive = like, negative = dislike, 0 = unknown)
        """
        # Check in canon directors first
        canon_directors = self.director_preferences.get("canon_directors", {})
        if director in canon_directors:
            canon_entry = canon_directors[director]
            if isinstance(canon_entry, dict):
                return canon_entry.get("affinity", 10)
            return 10

        # Then check indie directors
        indie_directors = self.director_preferences.get("indie_directors", {})
        if director in indie_directors:
            indie_entry = indie_directors[director]
            if isinstance(indie_entry, dict):
                return indie_entry.get("affinity", 8)
            return 8

        return 0

    def get_actor_affinity(self, actor: str) -> int:
        """
        Get affinity score for an actor.

        Args:
            actor: Actor name

        Returns:
            Affinity score (positive = like, negative = dislike, 0 = unknown)
        """
        pref = self.actor_preferences.get(actor)
        if isinstance(pref, dict):
            return pref.get("affinity", 0)
        return 0

    def to_json(self) -> Dict[str, Any]:
        """
        Convert TasteProfile to JSON-serializable dictionary.

        AI-first output format for LLM consumption.
        Converts Rating objects to dictionaries for proper serialization.

        Returns:
            Dictionary with all profile data ready for JSON serialization
        """
        # Convert Rating objects to dictionaries
        ratings_dict = {
            movie_id: rating.to_dict() if hasattr(rating, "to_dict") else rating
            for movie_id, rating in self.ratings.items()
        }

        return {
            "ratings": ratings_dict,
            "genre_preferences": self.genre_preferences,
            "director_preferences": self.director_preferences,
            "actor_preferences": self.actor_preferences,
            "context_rules": self.context_rules,
            "watchlist": self.watchlist,
            "avoidlist": self.avoidlist,
        }
