"""
CineTaste v2 TasteEngine - Scoring Engine

Deterministic scoring engine that calculates taste scores for movies.
CRITICAL: Same inputs MUST always produce same outputs.

Scoring algorithm (from v1):
- Start at 5.0 (neutral)
- genre_affinity weight: 0.30
- director_affinity weight: 0.15
- actor_affinity weight: 0.10
- historical_ratings weight: 0.25
- context_rules weight: 0.05
- inferred_patterns weight: 0.15
- Watchlist: +2.0
- Avoidlist: -5.0
- Hated genre (affinity <= -8): -3.0
- Clamp to 0-10
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional

from cinetaste_v2.domain.movie import Movie, MovieCategory
from cinetaste_v2.domain.taste_profile import TasteProfile


@dataclass
class ScoringResult:
    """
    Result of scoring a movie.

    Attributes:
        score: Final score (0-10, clamped)
        explanation: Human-readable explanation
        breakdown: Detailed breakdown of scoring components
    """
    score: float
    explanation: str
    breakdown: Dict[str, float] = field(default_factory=dict)

    def to_json(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary for AI-first output."""
        return {
            "score": round(self.score, 2),
            "explanation": self.explanation,
            "breakdown": {k: round(v, 2) for k, v in self.breakdown.items()},
        }


class TasteEngine:
    """
    Calculates taste scores and generates recommendations.

    DETERMINISM GUARANTEE: Same inputs always produce same outputs.
    No random elements, no external calls, no timestamps.
    """

    # Default weights (can be overridden via settings)
    DEFAULT_WEIGHTS = {
        "genre_affinity": 0.30,
        "director_affinity": 0.15,
        "actor_affinity": 0.10,
        "historical_ratings": 0.25,
        "context_rules": 0.05,
        "inferred_patterns": 0.15,
    }

    # Default thresholds for categorization
    DEFAULT_THRESHOLDS = {
        "must_see": 8.0,
        "recommended": 6.0,
        "maybe": 4.0,
    }

    # Special adjustments
    WATCHLIST_BONUS = 2.0
    AVOIDLIST_PENALTY = -5.0
    HATED_GENRE_PENALTY = -3.0
    HATED_GENRE_THRESHOLD = -8
    PREVIEW_BONUS = 0.5
    PUSHKIN_CARD_BONUS = 0.3

    def __init__(self, profile: TasteProfile, settings: Dict[str, Any]):
        """
        Initialize the scoring engine.

        Args:
            profile: User's taste profile
            settings: Configuration settings with weights and thresholds
        """
        self.profile = profile
        self.settings = settings

        # Extract weights from settings
        taste_settings = settings.get("taste", {})
        self.weights = {
            **self.DEFAULT_WEIGHTS,
            **taste_settings.get("scoring_weights", {}),
        }

        # Extract thresholds from settings
        rec_settings = settings.get("recommendations", {})
        self.thresholds = {
            **self.DEFAULT_THRESHOLDS,
            **rec_settings.get("thresholds", {}),
        }

    def score_movie(self, movie: Movie, context: Dict[str, Any]) -> ScoringResult:
        """
        Calculate taste score for a movie.

        DETERMINISTIC: Same movie + same profile + same context = same score.

        Args:
            movie: Movie to score
            context: Scoring context (time, weekend, etc.)

        Returns:
            ScoringResult with score, explanation, and breakdown
        """
        # Start at neutral
        score = 5.0
        reasons: List[str] = []
        breakdown: Dict[str, float] = {}

        # 1. Genre affinity (weight: genre_affinity)
        genre_score = self._calculate_genre_score(movie)
        genre_contribution = genre_score * self.weights["genre_affinity"]
        score += genre_contribution
        breakdown["genre"] = genre_contribution
        if abs(genre_score) > 1:
            direction = "+" if genre_score > 0 else "-"
            reasons.append(f"Genres ({direction}{abs(genre_score):.1f})")

        # 2. Director affinity (weight: director_affinity)
        director_score = self._calculate_director_score(movie)
        director_contribution = director_score * self.weights["director_affinity"]
        score += director_contribution
        breakdown["director"] = director_contribution
        if abs(director_score) > 0.5:
            reasons.append(f"Director ({'+' if director_score > 0 else ''}{director_score:.1f})")

        # 3. Actor affinity (weight: actor_affinity)
        actor_score = self._calculate_actor_score(movie)
        actor_contribution = actor_score * self.weights["actor_affinity"]
        score += actor_contribution
        breakdown["actor"] = actor_contribution

        # 4. Historical ratings (weight: historical_ratings)
        history_score = self._calculate_historical_score(movie)
        history_contribution = history_score * self.weights["historical_ratings"]
        score += history_contribution
        breakdown["historical"] = history_contribution

        # 5. Context rules (weight: context_rules)
        context_score = self._calculate_context_score(movie, context)
        context_contribution = context_score * self.weights["context_rules"]
        score += context_contribution
        breakdown["context"] = context_contribution

        # 6. Inferred patterns (weight: inferred_patterns)
        pattern_score = self._calculate_pattern_score(movie)
        pattern_contribution = pattern_score * self.weights["inferred_patterns"]
        score += pattern_contribution
        breakdown["patterns"] = pattern_contribution

        # Special adjustments (not weighted)
        score, special_reasons = self._apply_special_adjustments(movie, score)
        breakdown["special"] = score - sum(breakdown.values()) - 5.0
        reasons.extend(special_reasons)

        # Clamp to 0-10
        score = max(0.0, min(10.0, score))
        breakdown["final"] = score

        # Generate explanation
        explanation = self._generate_explanation(score, reasons)

        return ScoringResult(
            score=score,
            explanation=explanation,
            breakdown=breakdown,
        )

    def _calculate_genre_score(self, movie: Movie) -> float:
        """Calculate score based on genre preferences."""
        if not movie.genres:
            return 0.0

        total_affinity = 0
        for genre in movie.genres:
            affinity = self.profile.get_genre_affinity(genre.lower())
            total_affinity += affinity

        # Average and scale to reasonable range (-5 to +5)
        avg_affinity = total_affinity / len(movie.genres)
        return avg_affinity * 0.5

    def _calculate_director_score(self, movie: Movie) -> float:
        """Calculate score based on director preferences."""
        if not movie.directors:
            return 0.0

        total_affinity = 0
        for director in movie.directors:
            affinity = self.profile.get_director_affinity(director)
            total_affinity += affinity

        avg_affinity = total_affinity / len(movie.directors)
        return avg_affinity * 0.3

    def _calculate_actor_score(self, movie: Movie) -> float:
        """Calculate score based on actor preferences."""
        if not movie.actors:
            return 0.0

        total_affinity = 0
        count = 0
        for actor in movie.actors[:5]:  # Top 5 actors only
            affinity = self.profile.get_actor_affinity(actor)
            total_affinity += affinity
            count += 1

        if count == 0:
            return 0.0

        avg_affinity = total_affinity / count
        return avg_affinity * 0.2

    def _calculate_historical_score(self, movie: Movie) -> float:
        """
        Calculate score based on similar movies you've rated.
        Uses genre matching from rating tags.
        """
        if not self.profile.ratings:
            return 0.0

        similar_scores = []

        for rated_id, rating in self.profile.ratings.items():
            if rating.score is None:
                continue

            # Check genre overlap via rating tags
            similarity = 0.0
            if rating.tags:
                movie_genres = set(g.lower() for g in movie.genres)
                rating_tags = set(t.lower() for t in rating.tags)
                overlap = movie_genres & rating_tags
                if overlap:
                    similarity = len(overlap) / max(len(movie_genres), 1)

            if similarity > 0:
                # Weight by how much you liked it
                weighted_score = (rating.score - 5) * similarity
                similar_scores.append(weighted_score)

        if not similar_scores:
            return 0.0

        # Average the influence
        return sum(similar_scores) / len(similar_scores) * 0.8

    def _calculate_context_score(self, movie: Movie, context: Dict[str, Any]) -> float:
        """Apply context rules (time, day, etc.)."""
        score_adjustment = 0.0

        for rule in self.profile.context_rules:
            if self._evaluate_rule(rule, movie, context):
                modifier = rule.get("modifier", 0)
                score_adjustment += modifier

        return score_adjustment

    def _evaluate_rule(self, rule: Dict, movie: Movie, context: Dict) -> bool:
        """Evaluate if a context rule applies."""
        condition = rule.get("condition", "")

        # Parse simple conditions - MUST be deterministic
        if "time >" in condition:
            try:
                hour = int(condition.split(">")[1].strip().split(":")[0])
                current_time = context.get("current_time")
                if current_time is None:
                    return False
                current_hour = current_time.hour
                return current_hour >= hour
            except (ValueError, IndexError, AttributeError):
                pass

        if "time <" in condition:
            try:
                hour = int(condition.split("<")[1].strip().split(":")[0])
                current_time = context.get("current_time")
                if current_time is None:
                    return False
                current_hour = current_time.hour
                return current_hour < hour
            except (ValueError, IndexError, AttributeError):
                pass

        if "weekend" in condition.lower():
            is_weekend = context.get("is_weekend", False)
            if "not weekend" in condition.lower():
                return not is_weekend
            return is_weekend

        if "has_pushkin_card" in condition:
            return any(s.pushkin_card for s in movie.showtimes)

        if "genre =" in condition:
            genre = condition.split("=")[1].strip().strip("\"'")
            return genre.lower() in [g.lower() for g in movie.genres]

        return False

    def _calculate_pattern_score(self, movie: Movie) -> float:
        """
        Apply inferred patterns from system learning.
        Currently returns 0.0 - placeholder for future ML integration.
        """
        return 0.0

    def _apply_special_adjustments(
        self, movie: Movie, score: float
    ) -> tuple[float, List[str]]:
        """Apply special-case adjustments. Returns (adjusted_score, reasons)."""
        reasons: List[str] = []

        # Watchlist boost
        if movie.id in self.profile.watchlist:
            score += self.WATCHLIST_BONUS
            reasons.append("In your watchlist")

        # Avoidlist penalty
        if movie.id in self.profile.avoidlist:
            score += self.AVOIDLIST_PENALTY
            reasons.append("In your avoid list")

        # Premiere/Preview bonus
        if movie.is_preview:
            score += self.PREVIEW_BONUS
            reasons.append("Preview screening")

        # Pushkin card bonus (free/cheap) - only if score is already decent
        if any(s.pushkin_card for s in movie.showtimes):
            if score > 6:
                score += self.PUSHKIN_CARD_BONUS
                reasons.append("Pushkin card accepted")

        # Hated genre check - strong penalty for hated genres
        for genre in movie.genres:
            affinity = self.profile.get_genre_affinity(genre.lower())
            if affinity <= self.HATED_GENRE_THRESHOLD:
                score += self.HATED_GENRE_PENALTY
                reasons.append(f"Hated genre: {genre}")
                break  # Only apply once

        return score, reasons

    def _generate_explanation(self, score: float, reasons: List[str]) -> str:
        """Generate human-readable explanation for the score."""
        if score >= 8:
            base = "Excellent choice for you!"
        elif score >= 6:
            base = "Likely to enjoy"
        elif score >= 4:
            base = "On the fence"
        else:
            base = "Not recommended"

        if reasons:
            return f"{base} | {' | '.join(reasons[:3])}"

        return base

    def categorize_movie(self, score: float) -> MovieCategory:
        """
        Categorize movie based on score.

        Args:
            score: Taste score (0-10)

        Returns:
            MovieCategory enum value
        """
        if score >= self.thresholds["must_see"]:
            return MovieCategory.MUST_SEE
        elif score >= self.thresholds["recommended"]:
            return MovieCategory.RECOMMENDED
        elif score >= self.thresholds["maybe"]:
            return MovieCategory.MAYBE
        else:
            return MovieCategory.AVOID
