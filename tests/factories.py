"""
CineTaste v2 - Test Data Factories

Factory pattern for creating test data.
Ensures consistent test data across all tests.
"""

from datetime import date, datetime, timedelta
from typing import Dict, Any, List, Optional
import uuid


# Fixed reference date for determinism
REFERENCE_DATE = date(2026, 2, 26)


class ShowtimeFactory:
    """Factory for creating Showtime test data."""

    @staticmethod
    def create(
        time: str = "18:30",
        price: Optional[int] = 350,
        format: str = "2D",
        hall_type: str = "standard",
        pushkin_card: bool = False,
        showtime_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Create a showtime dictionary."""
        return {
            "time": time,
            "price": price,
            "format": format,
            "hall_type": hall_type,
            "pushkin_card": pushkin_card,
            "date": showtime_date or REFERENCE_DATE,
        }

    @staticmethod
    def create_batch(count: int, **kwargs) -> List[Dict[str, Any]]:
        """Create multiple showtimes."""
        times = ["10:00", "12:30", "15:00", "17:30", "20:00", "22:30"]
        return [
            ShowtimeFactory.create(time=times[i % len(times)], **kwargs)
            for i in range(count)
        ]

    @staticmethod
    def create_with_pushkin(**kwargs) -> Dict[str, Any]:
        """Create a showtime with Pushkin card support."""
        return ShowtimeFactory.create(pushkin_card=True, **kwargs)


class MovieFactory:
    """Factory for creating Movie test data."""

    @staticmethod
    def create(
        id: Optional[str] = None,
        title: str = "Test Movie",
        original_title: Optional[str] = None,
        year: Optional[int] = 2024,
        genres: Optional[List[str]] = None,
        duration: Optional[int] = 120,
        age_rating: Optional[str] = "16+",
        directors: Optional[List[str]] = None,
        actors: Optional[List[str]] = None,
        description: Optional[str] = None,
        source: str = "test_cinema",
        source_url: Optional[str] = None,
        first_screening_date: Optional[date] = None,
        last_screening_date: Optional[date] = None,
        available_dates: Optional[List[date]] = None,
        showtimes: Optional[List[Dict]] = None,
        is_premiere: bool = False,
        is_preview: bool = False,
        tags: Optional[List[str]] = None,
        taste_score: Optional[float] = None,
        category: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a movie dictionary."""
        movie_id = id or f"movie-{uuid.uuid4().hex[:8]}"
        first_date = first_screening_date or REFERENCE_DATE

        return {
            "id": movie_id,
            "title": title,
            "original_title": original_title,
            "year": year,
            "genres": genres or ["drama"],
            "duration": duration,
            "age_rating": age_rating,
            "directors": directors or [],
            "actors": actors or [],
            "description": description,
            "poster_url": None,
            "trailer_url": None,
            "source": source,
            "source_url": source_url or f"/film/{movie_id}",
            "first_screening_date": first_date,
            "last_screening_date": last_screening_date or (first_date + timedelta(days=7)),
            "available_dates": available_dates or [first_date],
            "showtimes": showtimes or [],
            "is_premiere": is_premiere,
            "is_preview": is_preview,
            "tags": tags or [],
            "taste_score": taste_score,
            "category": category,
        }

    @staticmethod
    def create_indie(**kwargs) -> Dict[str, Any]:
        """Create an indie movie."""
        return MovieFactory.create(
            genres=["indie", "drama"],
            directors=["Джим Джармуш"],
            tags=["indie", "art_house"],
            **kwargs,
        )

    @staticmethod
    def create_canon(**kwargs) -> Dict[str, Any]:
        """Create a canon director movie."""
        return MovieFactory.create(
            genres=["drama", "art_house"],
            directors=["Андрей Тарковский"],
            year=1979,
            tags=["canon", "classic"],
            **kwargs,
        )

    @staticmethod
    def create_horror(**kwargs) -> Dict[str, Any]:
        """Create a horror movie."""
        return MovieFactory.create(
            genres=["horror", "thriller"],
            tags=["horror"],
            **kwargs,
        )

    @staticmethod
    def create_premiere(**kwargs) -> Dict[str, Any]:
        """Create a premiere movie."""
        return MovieFactory.create(
            is_premiere=True,
            tags=["premiere"],
            **kwargs,
        )

    @staticmethod
    def create_with_showtimes(showtime_count: int = 3, **kwargs) -> Dict[str, Any]:
        """Create a movie with showtimes."""
        showtimes = ShowtimeFactory.create_batch(showtime_count)
        return MovieFactory.create(showtimes=showtimes, **kwargs)

    @staticmethod
    def create_available_today(**kwargs) -> Dict[str, Any]:
        """Create a movie available today."""
        return MovieFactory.create(
            first_screening_date=REFERENCE_DATE,
            available_dates=[REFERENCE_DATE],
            **kwargs,
        )

    @staticmethod
    def create_available_tomorrow(**kwargs) -> Dict[str, Any]:
        """Create a movie available tomorrow."""
        tomorrow = REFERENCE_DATE + timedelta(days=1)
        return MovieFactory.create(
            first_screening_date=tomorrow,
            available_dates=[tomorrow],
            **kwargs,
        )

    @staticmethod
    def create_available_this_week(**kwargs) -> Dict[str, Any]:
        """Create a movie available later this week."""
        in_3_days = REFERENCE_DATE + timedelta(days=3)
        return MovieFactory.create(
            first_screening_date=in_3_days,
            available_dates=[in_3_days],
            **kwargs,
        )


class RatingFactory:
    """Factory for creating Rating test data."""

    @staticmethod
    def create(
        movie_id: Optional[str] = None,
        score: Optional[int] = 7,
        comment: str = "",
        rating_date: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Create a rating dictionary."""
        return {
            "movie_id": movie_id or f"rated-{uuid.uuid4().hex[:8]}",
            "score": score,
            "comment": comment,
            "date": rating_date or "2026-02-20",
            "tags": tags or [],
        }

    @staticmethod
    def create_must_see(movie_id: str, **kwargs) -> Dict[str, Any]:
        """Create a 10/10 rating."""
        return RatingFactory.create(
            movie_id=movie_id,
            score=10,
            tags=["canon", "masterpiece"],
            **kwargs,
        )

    @staticmethod
    def create_avoid(movie_id: str, **kwargs) -> Dict[str, Any]:
        """Create a 1/10 rating."""
        return RatingFactory.create(
            movie_id=movie_id,
            score=1,
            tags=["hated"],
            **kwargs,
        )


class TasteProfileFactory:
    """Factory for creating TasteProfile test data."""

    @staticmethod
    def create(
        ratings: Optional[Dict[str, Dict]] = None,
        genre_preferences: Optional[Dict[str, Dict]] = None,
        director_preferences: Optional[Dict[str, Dict]] = None,
        actor_preferences: Optional[Dict[str, Dict]] = None,
        context_rules: Optional[List[Dict]] = None,
        watchlist: Optional[List[str]] = None,
        avoidlist: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Create a taste profile dictionary."""
        return {
            "ratings": ratings or {},
            "genre_preferences": genre_preferences or TasteProfileFactory.default_genre_preferences(),
            "director_preferences": director_preferences or TasteProfileFactory.default_director_preferences(),
            "actor_preferences": actor_preferences or {},
            "context_rules": context_rules or [],
            "watchlist": watchlist or [],
            "avoidlist": avoidlist or [],
        }

    @staticmethod
    def default_genre_preferences() -> Dict[str, Dict]:
        """Default genre preferences."""
        return {
            "indie": {"affinity": 9, "note": "Love indie films"},
            "art_house": {"affinity": 9, "note": "Arthouse fan"},
            "drama": {"affinity": 5, "note": "Neutral"},
            "horror": {"affinity": -7, "note": "Dislike horror"},
            "blockbuster": {"affinity": 2, "note": "Not my thing"},
        }

    @staticmethod
    def default_director_preferences() -> Dict[str, Dict]:
        """Default director preferences."""
        return {
            "canon_directors": {
                "Андрей Тарковский": {"affinity": 10, "note": "Canon"},
                "Федерико Феллини": {"affinity": 10, "note": "Canon"},
                "Ингмар Бергман": {"affinity": 10, "note": "Canon"},
            },
            "indie_directors": {
                "Джим Джармуш": {"affinity": 9, "note": "Favorite indie"},
                "Дэвид Линч": {"affinity": 8, "note": "Surrealism"},
            },
        }

    @staticmethod
    def create_with_ratings(movie_ids: List[str], scores: List[int]) -> Dict[str, Any]:
        """Create a profile with ratings for specific movies."""
        ratings = {
            mid: RatingFactory.create(movie_id=mid, score=score)
            for mid, score in zip(movie_ids, scores)
        }
        return TasteProfileFactory.create(ratings=ratings)

    @staticmethod
    def create_with_watchlist(movie_ids: List[str]) -> Dict[str, Any]:
        """Create a profile with movies in watchlist."""
        return TasteProfileFactory.create(watchlist=movie_ids)

    @staticmethod
    def create_with_avoidlist(movie_ids: List[str]) -> Dict[str, Any]:
        """Create a profile with movies to avoid."""
        return TasteProfileFactory.create(avoidlist=movie_ids)


class ScoringContextFactory:
    """Factory for creating scoring context."""

    @staticmethod
    def create(
        current_time: Optional[datetime] = None,
        is_weekend: bool = False,
        reference_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """Create a scoring context dictionary."""
        return {
            "current_time": current_time or datetime(2026, 2, 26, 14, 30, 0),
            "is_weekend": is_weekend,
            "reference_date": reference_date or REFERENCE_DATE,
        }

    @staticmethod
    def create_evening() -> Dict[str, Any]:
        """Create evening context."""
        return ScoringContextFactory.create(
            current_time=datetime(2026, 2, 26, 20, 0, 0),
        )

    @staticmethod
    def create_weekend() -> Dict[str, Any]:
        """Create weekend context."""
        return ScoringContextFactory.create(
            is_weekend=True,
            reference_date=date(2026, 2, 28),  # Saturday
        )


class ScoringSettingsFactory:
    """Factory for creating scoring settings."""

    @staticmethod
    def create(
        genre_weight: float = 0.30,
        director_weight: float = 0.15,
        actor_weight: float = 0.10,
        historical_weight: float = 0.25,
        context_weight: float = 0.05,
        pattern_weight: float = 0.15,
        must_see_threshold: float = 8.0,
        recommended_threshold: float = 6.0,
        maybe_threshold: float = 4.0,
    ) -> Dict[str, Any]:
        """Create scoring settings dictionary."""
        return {
            "taste": {
                "scoring_weights": {
                    "genre_affinity": genre_weight,
                    "director_affinity": director_weight,
                    "actor_affinity": actor_weight,
                    "historical_ratings": historical_weight,
                    "context_rules": context_weight,
                    "inferred_patterns": pattern_weight,
                }
            },
            "recommendations": {
                "thresholds": {
                    "must_see": must_see_threshold,
                    "recommended": recommended_threshold,
                    "maybe": maybe_threshold,
                }
            },
        }
