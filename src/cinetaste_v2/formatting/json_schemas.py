"""
JSON Schemas for AI-parseable output validation.

These schemas ensure all domain model outputs are valid JSON
and can be consumed by LLMs and other AI systems.

Colony Values:
- AI-first (9%): All outputs structured JSON
- Testability (7%): Every schema has test coverage
"""

from typing import Dict, Any, Optional


# JSON Schema for Movie.to_json() output
JSON_SCHEMA_MOVIE: Dict[str, Any] = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "properties": {
        "id": {"type": "string"},
        "title": {"type": "string"},
        "original_title": {"type": ["string", "null"]},
        "year": {"type": ["integer", "null"]},
        "genres": {
            "type": "array",
            "items": {"type": "string"},
        },
        "duration": {"type": ["integer", "null"]},
        "age_rating": {"type": ["string", "null"]},
        "directors": {
            "type": "array",
            "items": {"type": "string"},
        },
        "actors": {
            "type": "array",
            "items": {"type": "string"},
        },
        "description": {"type": ["string", "null"]},
        "short_description": {"type": ["string", "null"]},
        "poster_url": {"type": ["string", "null"]},
        "trailer_url": {"type": ["string", "null"]},
        "source": {"type": "string"},
        "source_url": {"type": ["string", "null"]},
        "first_screening_date": {"type": ["string", "null"]},
        "last_screening_date": {"type": ["string", "null"]},
        "available_dates": {
            "type": "array",
            "items": {"type": "string"},
        },
        "showtimes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "time": {"type": "string"},
                    "price": {"type": ["integer", "null"]},
                    "format": {"type": "string"},
                    "hall_type": {"type": "string"},
                    "pushkin_card": {"type": "boolean"},
                    "date": {"type": ["string", "null"]},
                },
            },
        },
        "is_premiere": {"type": "boolean"},
        "is_preview": {"type": "boolean"},
        "tags": {
            "type": "array",
            "items": {"type": "string"},
        },
        "taste_score": {"type": ["number", "null"]},
        "category": {"type": ["string", "null"]},
        "why_recommended": {"type": ["string", "null"]},
    },
    "required": ["id", "title"],
}


# JSON Schema for TasteProfile.to_json() output
JSON_SCHEMA_TASTE_PROFILE: Dict[str, Any] = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "required": ["ratings", "genre_preferences", "director_preferences"],
    "properties": {
        "ratings": {
            "type": "object",
            "additionalProperties": {
                "type": "object",
                "properties": {
                    "movie_id": {"type": "string"},
                    "score": {"type": ["integer", "null"]},
                    "comment": {"type": "string"},
                    "date": {"type": "string"},
                    "tags": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                },
            },
        },
        "genre_preferences": {"type": "object"},
        "director_preferences": {"type": "object"},
        "actor_preferences": {"type": "object"},
        "context_rules": {
            "type": "array",
            "items": {"type": "object"},
        },
        "watchlist": {
            "type": "array",
            "items": {"type": "string"},
        },
        "avoidlist": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
}


# JSON Schema for ScoringResult output
JSON_SCHEMA_SCORING_RESULT: Dict[str, Any] = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "properties": {
        "score": {
            "type": "number",
            "minimum": 0,
            "maximum": 10,
        },
        "explanation": {"type": "string"},
        "breakdown": {"type": "object"},
        "category": {"type": ["string", "null"]},
        "movie_id": {"type": ["string", "null"]},
    },
    "required": ["score", "explanation", "breakdown"],
}


# JSON Schema for DailyDigest.to_json() output
JSON_SCHEMA_DIGEST: Dict[str, Any] = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "type": "object",
    "properties": {
        "current_date": {"type": "string"},
        "city": {"type": "string"},
        "source": {"type": "string"},
        "showing_today": {
            "type": "array",
            "items": {"type": "object"},
        },
        "this_week": {
            "type": "array",
            "items": {"type": "object"},
        },
        "next_week": {
            "type": "array",
            "items": {"type": "object"},
        },
        "this_month": {
            "type": "array",
            "items": {"type": "object"},
        },
        "future_high_interest": {
            "type": "array",
            "items": {"type": "object"},
        },
        "all_movies": {
            "type": "array",
            "items": {"type": "object"},
        },
        "stats": {"type": "object"},
    },
    "required": ["current_date", "city", "source"],
}


def validate_json(data: Dict[str, Any], schema: Dict[str, Any]) -> bool:
    """
    Validate data against a JSON schema.

    Args:
        data: The data to validate
        schema: The JSON schema to validate against

    Returns:
        True if valid, False otherwise
    """
    try:
        # Check required fields
        required = schema.get("required", [])
        for field in required:
            if field not in data:
                return False

        # Check property types
        properties = schema.get("properties", {})
        for key, value in data.items():
            if key in properties:
                prop_schema = properties[key]
                if not _validate_type(value, prop_schema):
                    return False

        return True
    except Exception:
        return False


def _validate_type(value: Any, schema: Dict[str, Any]) -> bool:
    """Validate a value against a property schema."""
    schema_type = schema.get("type")

    if schema_type is None:
        return True

    # Handle union types (e.g., ["string", "null"])
    if isinstance(schema_type, list):
        return any(_check_type(value, t) for t in schema_type)

    return _check_type(value, schema_type)


def _check_type(value: Any, type_name: str) -> bool:
    """Check if value matches the given type name."""
    if value is None:
        return type_name == "null"

    type_checks = {
        "string": lambda v: isinstance(v, str),
        "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
        "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
        "boolean": lambda v: isinstance(v, bool),
        "array": lambda v: isinstance(v, list),
        "object": lambda v: isinstance(v, dict),
        "null": lambda v: v is None,
    }

    check = type_checks.get(type_name)
    if check is None:
        return True  # Unknown type, pass validation

    return check(value)


def validate_movie_json(movie_dict: Dict[str, Any]) -> bool:
    """Validate a movie dictionary against JSON_SCHEMA_MOVIE."""
    return validate_json(movie_dict, JSON_SCHEMA_MOVIE)


def validate_profile_json(profile_dict: Dict[str, Any]) -> bool:
    """Validate a taste profile dictionary against JSON_SCHEMA_TASTE_PROFILE."""
    return validate_json(profile_dict, JSON_SCHEMA_TASTE_PROFILE)


def validate_scoring_result_json(result_dict: Dict[str, Any]) -> bool:
    """Validate a scoring result dictionary against JSON_SCHEMA_SCORING_RESULT."""
    return validate_json(result_dict, JSON_SCHEMA_SCORING_RESULT)


def validate_digest_json(digest_dict: Dict[str, Any]) -> bool:
    """Validate a digest dictionary against JSON_SCHEMA_DIGEST."""
    return validate_json(digest_dict, JSON_SCHEMA_DIGEST)
