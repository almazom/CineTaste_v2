"""
CineTaste v2 Database Persistence Layer

SQLite-based persistence for movies and digests.
Uses standard library sqlite3 with JSON serialization for complex fields.
"""

import json
import os
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from cinetaste_v2.domain.digest import DailyDigest
from cinetaste_v2.domain.movie import (
    Movie,
    MovieCategory,
    Showtime,
)


class Database:
    """
    SQLite database persistence for CineTaste data.

    Provides storage and retrieval for:
    - Movies (with showtimes)
    - Daily Digests

    Uses graceful degradation - handles missing/corrupt data without crashing.
    """

    DEFAULT_DB_PATH = "data/db/cinetaste.db"

    def __init__(self, db_path: str = None):
        """
        Initialize database connection and create tables if needed.

        Args:
            db_path: Path to SQLite database file.
                     Defaults to data/db/cinetaste.db
        """
        self.db_path = db_path or self.DEFAULT_DB_PATH

        # Ensure directory exists
        db_dir = os.path.dirname(self.db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

        # Create tables
        self._create_tables()

    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection with row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _create_tables(self) -> None:
        """Create database tables if they don't exist."""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Movies table - stores movie data as JSON for flexibility
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS movies (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                first_screening_date TEXT,
                last_screening_date TEXT,
                source TEXT,
                category TEXT,
                taste_score REAL,
                data TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Showtimes table - separate for querying
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS showtimes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                movie_id TEXT NOT NULL,
                time TEXT NOT NULL,
                price INTEGER,
                format TEXT DEFAULT '2D',
                hall_type TEXT DEFAULT 'standard',
                pushkin_card INTEGER DEFAULT 0,
                showtime_date TEXT,
                FOREIGN KEY (movie_id) REFERENCES movies(id) ON DELETE CASCADE
            )
        """)

        # Digests table - stores daily digests
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS digests (
                date TEXT PRIMARY KEY,
                city TEXT NOT NULL,
                source TEXT NOT NULL,
                movie_ids TEXT NOT NULL,
                stats TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Create indexes for common queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_movies_first_screening_date
            ON movies(first_screening_date)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_movies_category
            ON movies(category)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_movies_source
            ON movies(source)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_showtimes_movie_id
            ON showtimes(movie_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_showtimes_date
            ON showtimes(showtime_date)
        """)

        conn.commit()
        conn.close()

    def save_movie(self, movie: Movie) -> None:
        """
        Save a movie to the database.

        If movie with same ID exists, it will be updated.

        Args:
            movie: Movie object to save
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # Serialize movie data to JSON
        movie_json = json.dumps(movie.to_json(), ensure_ascii=False)

        # Upsert movie
        cursor.execute(
            """
            INSERT INTO movies (
                id, title, first_screening_date, last_screening_date,
                source, category, taste_score, data, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                first_screening_date = excluded.first_screening_date,
                last_screening_date = excluded.last_screening_date,
                source = excluded.source,
                category = excluded.category,
                taste_score = excluded.taste_score,
                data = excluded.data,
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                movie.id,
                movie.title,
                (
                    movie.first_screening_date.isoformat()
                    if movie.first_screening_date
                    else None
                ),
                (
                    movie.last_screening_date.isoformat()
                    if movie.last_screening_date
                    else None
                ),
                movie.source,
                movie.category.value if movie.category else None,
                movie.taste_score,
                movie_json,
            ),
        )

        # Delete existing showtimes for this movie
        cursor.execute("DELETE FROM showtimes WHERE movie_id = ?", (movie.id,))

        # Insert showtimes
        for showtime in movie.showtimes:
            cursor.execute(
                """
                INSERT INTO showtimes (
                    movie_id, time, price, format, hall_type,
                    pushkin_card, showtime_date
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    movie.id,
                    showtime.time,
                    showtime.price,
                    showtime.format,
                    showtime.hall_type,
                    1 if showtime.pushkin_card else 0,
                    (
                        showtime.date.isoformat()
                        if showtime.date
                        else None
                    ),
                ),
            )

        conn.commit()
        conn.close()

    def load_movie(self, id: str) -> Optional[Movie]:
        """
        Load a movie from the database by ID.

        Args:
            id: Movie ID to load

        Returns:
            Movie object if found, None otherwise
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT data FROM movies WHERE id = ?", (id,))
        row = cursor.fetchone()

        if row is None:
            conn.close()
            return None

        try:
            movie_data = json.loads(row["data"])

            # Load showtimes
            cursor.execute(
                """
                SELECT time, price, format, hall_type, pushkin_card, showtime_date
                FROM showtimes WHERE movie_id = ?
                ORDER BY time
                """,
                (id,),
            )
            showtime_rows = cursor.fetchall()

            showtimes = []
            for st_row in showtime_rows:
                showtimes.append(
                    Showtime(
                        time=st_row["time"],
                        price=st_row["price"],
                        format=st_row["format"],
                        hall_type=st_row["hall_type"],
                        pushkin_card=bool(st_row["pushkin_card"]),
                        date=(
                            date.fromisoformat(st_row["showtime_date"])
                            if st_row["showtime_date"]
                            else None
                        ),
                    )
                )

            movie_data["showtimes"] = showtimes
            movie = self._dict_to_movie(movie_data)
            conn.close()
            return movie

        except (json.JSONDecodeError, KeyError, ValueError):
            # Graceful degradation - return None for corrupt data
            conn.close()
            return None

    def _dict_to_movie(self, data: Dict[str, Any]) -> Movie:
        """Convert dictionary to Movie object."""
        # Convert date strings back to date objects
        first_screening_date = None
        if data.get("first_screening_date"):
            first_screening_date = date.fromisoformat(data["first_screening_date"])

        last_screening_date = None
        if data.get("last_screening_date"):
            last_screening_date = date.fromisoformat(data["last_screening_date"])

        available_dates = []
        for d in data.get("available_dates", []):
            if isinstance(d, str):
                available_dates.append(date.fromisoformat(d))
            elif isinstance(d, date):
                available_dates.append(d)

        # Convert category string to enum
        category = None
        if data.get("category"):
            category = MovieCategory(data["category"])

        return Movie(
            id=data["id"],
            title=data["title"],
            original_title=data.get("original_title"),
            year=data.get("year"),
            genres=data.get("genres", []),
            duration=data.get("duration"),
            age_rating=data.get("age_rating"),
            directors=data.get("directors", []),
            actors=data.get("actors", []),
            description=data.get("description"),
            short_description=data.get("short_description"),
            poster_url=data.get("poster_url"),
            trailer_url=data.get("trailer_url"),
            source=data.get("source", "unknown"),
            source_url=data.get("source_url"),
            first_screening_date=first_screening_date,
            last_screening_date=last_screening_date,
            available_dates=available_dates,
            showtimes=data.get("showtimes", []),
            is_premiere=data.get("is_premiere", False),
            is_preview=data.get("is_preview", False),
            tags=data.get("tags", []),
            taste_score=data.get("taste_score"),
            category=category,
            why_recommended=data.get("why_recommended"),
        )

    def save_digest(self, digest: DailyDigest) -> None:
        """
        Save a daily digest to the database.

        Args:
            digest: DailyDigest object to save
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # Store movie IDs as JSON array
        movie_ids = json.dumps([m.id for m in digest.all_movies])

        # Store stats as JSON
        stats_json = json.dumps(digest.stats, ensure_ascii=False)

        cursor.execute(
            """
            INSERT INTO digests (date, city, source, movie_ids, stats)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(date) DO UPDATE SET
                city = excluded.city,
                source = excluded.source,
                movie_ids = excluded.movie_ids,
                stats = excluded.stats
            """,
            (
                digest.current_date.isoformat(),
                digest.city,
                digest.source,
                movie_ids,
                stats_json,
            ),
        )

        conn.commit()
        conn.close()

    def load_digest(self, date_val: date) -> Optional[DailyDigest]:
        """
        Load a daily digest from the database by date.

        Args:
            date_val: Date of the digest to load

        Returns:
            DailyDigest object if found, None otherwise
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT date, city, source, movie_ids, stats FROM digests WHERE date = ?",
            (date_val.isoformat(),),
        )
        row = cursor.fetchone()

        if row is None:
            conn.close()
            return None

        try:
            movie_ids = json.loads(row["movie_ids"])
            stats = json.loads(row["stats"]) if row["stats"] else {}

            # Load all movies for this digest
            all_movies = []
            for movie_id in movie_ids:
                movie = self.load_movie(movie_id)
                if movie:
                    all_movies.append(movie)

            digest = DailyDigest(
                current_date=date_val,
                city=row["city"],
                source=row["source"],
                all_movies=all_movies,
                stats=stats,
            )

            conn.close()
            return digest

        except (json.JSONDecodeError, KeyError, ValueError):
            # Graceful degradation
            conn.close()
            return None

    def query_movies(self, criteria: Dict[str, Any]) -> List[Movie]:
        """
        Query movies based on criteria.

        Supported criteria:
        - start_date: Filter movies with first_screening_date >= start_date
        - end_date: Filter movies with first_screening_date <= end_date
        - category: Filter by MovieCategory
        - source: Filter by source/cinema
        - is_premiere: Filter premiere status

        Args:
            criteria: Dictionary of filter criteria

        Returns:
            List of matching Movie objects
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # Build query dynamically
        query = "SELECT id, data FROM movies WHERE 1=1"
        params = []

        if "start_date" in criteria:
            query += " AND first_screening_date >= ?"
            params.append(criteria["start_date"].isoformat())

        if "end_date" in criteria:
            query += " AND first_screening_date <= ?"
            params.append(criteria["end_date"].isoformat())

        if "category" in criteria:
            category = criteria["category"]
            category_value = category.value if isinstance(category, MovieCategory) else category
            query += " AND category = ?"
            params.append(category_value)

        if "source" in criteria:
            query += " AND source = ?"
            params.append(criteria["source"])

        if "is_premiere" in criteria:
            # Check in JSON data for is_premiere
            query += " AND json_extract(data, '$.is_premiere') = ?"
            params.append(1 if criteria["is_premiere"] else 0)

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        movies = []
        for row in rows:
            try:
                movie_data = json.loads(row["data"])
                movie = self._dict_to_movie(movie_data)
                movies.append(movie)
            except (json.JSONDecodeError, KeyError, ValueError):
                # Skip corrupt data
                continue

        return movies
