"""
Tests for Database persistence layer - TDD approach

Tests are written FIRST, then implementation follows.
"""

import os
import tempfile
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, Any

import pytest

from cinetaste_v2.domain.movie import (
    Movie,
    Showtime,
    MovieCategory,
)
from cinetaste_v2.domain.digest import DailyDigest


# Reference date for tests
REFERENCE_DATE = date(2026, 2, 26)


def create_movie(
    id: str,
    title: str,
    first_screening_date: date,
    taste_score: float = None,
    category: MovieCategory = None,
    **kwargs,
) -> Movie:
    """Helper to create Movie instances for tests"""
    return Movie(
        id=id,
        title=title,
        first_screening_date=first_screening_date,
        taste_score=taste_score,
        category=category,
        **kwargs,
    )


@pytest.fixture
def temp_db_path():
    """Create a temporary database file for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_dir = Path(tmpdir) / "data" / "db"
        db_dir.mkdir(parents=True, exist_ok=True)
        db_path = db_dir / "test_cinetaste.db"
        yield str(db_path)


@pytest.fixture
def sample_movie() -> Movie:
    """Create a sample movie for testing."""
    return create_movie(
        id="test-movie-123",
        title="Test Movie",
        original_title="Le Film Test",
        year=2024,
        genres=["drama", "thriller"],
        duration=120,
        age_rating="16+",
        directors=["Test Director"],
        actors=["Actor One", "Actor Two"],
        description="A test movie for unit testing.",
        source="test_cinema",
        source_url="/film/test-movie-123",
        first_screening_date=REFERENCE_DATE,
        last_screening_date=REFERENCE_DATE + timedelta(days=7),
        available_dates=[REFERENCE_DATE, REFERENCE_DATE + timedelta(days=1)],
        showtimes=[
            Showtime(
                time="18:30",
                price=350,
                format="2D",
                hall_type="standard",
                pushkin_card=True,
                date=REFERENCE_DATE,
            )
        ],
        is_premiere=False,
        is_preview=False,
        tags=["test"],
        taste_score=8.5,
        category=MovieCategory.MUST_SEE,
        why_recommended="Great test movie",
    )


@pytest.fixture
def sample_digest(sample_movie) -> DailyDigest:
    """Create a sample digest for testing."""
    movie2 = create_movie(
        id="test-movie-456",
        title="Another Movie",
        first_screening_date=REFERENCE_DATE + timedelta(days=3),
        taste_score=7.0,
        category=MovieCategory.RECOMMENDED,
    )

    digest = DailyDigest(
        current_date=REFERENCE_DATE,
        city="Moscow",
        source="test_cinema",
        all_movies=[sample_movie, movie2],
    )
    digest.categorize_movies()
    digest.calculate_stats()
    return digest


class TestDatabaseInit:
    """Test database initialization and table creation."""

    def test_database_init_creates_tables(self, temp_db_path):
        """Test that database initialization creates required tables."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # Verify database file exists
        assert os.path.exists(temp_db_path)

        # Verify tables were created by checking we can query them
        import sqlite3

        conn = sqlite3.connect(temp_db_path)
        cursor = conn.cursor()

        # Check movies table exists
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='movies'"
        )
        assert cursor.fetchone() is not None, "movies table should exist"

        # Check digests table exists
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='digests'"
        )
        assert cursor.fetchone() is not None, "digests table should exist"

        # Check showtimes table exists (for movie showtimes)
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='showtimes'"
        )
        assert cursor.fetchone() is not None, "showtimes table should exist"

        conn.close()

    def test_database_init_creates_data_directory(self):
        """Test that database initialization creates data/db directory if needed."""
        from cinetaste_v2.persistence.database import Database

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "data", "db", "cinetaste.db")

            # Directory shouldn't exist yet
            assert not os.path.exists(os.path.dirname(db_path))

            db = Database(db_path=db_path)

            # Now directory and file should exist
            assert os.path.exists(os.path.dirname(db_path))
            assert os.path.exists(db_path)


class TestSaveLoadMovie:
    """Test saving and loading movies."""

    def test_save_movie(self, temp_db_path, sample_movie):
        """Test saving a movie to the database."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # Should not raise any exception
        db.save_movie(sample_movie)

        # Verify movie was saved
        import sqlite3

        conn = sqlite3.connect(temp_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT id, title FROM movies WHERE id = ?", (sample_movie.id,))
        row = cursor.fetchone()
        conn.close()

        assert row is not None
        assert row[0] == sample_movie.id
        assert row[1] == sample_movie.title

    def test_load_movie(self, temp_db_path, sample_movie):
        """Test loading a movie from the database."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # Save first
        db.save_movie(sample_movie)

        # Then load
        loaded = db.load_movie(sample_movie.id)

        assert loaded is not None
        assert loaded.id == sample_movie.id
        assert loaded.title == sample_movie.title
        assert loaded.original_title == sample_movie.original_title
        assert loaded.year == sample_movie.year
        assert loaded.genres == sample_movie.genres
        assert loaded.duration == sample_movie.duration
        assert loaded.age_rating == sample_movie.age_rating
        assert loaded.directors == sample_movie.directors
        assert loaded.actors == sample_movie.actors
        assert loaded.description == sample_movie.description
        assert loaded.source == sample_movie.source
        assert loaded.source_url == sample_movie.source_url
        assert loaded.first_screening_date == sample_movie.first_screening_date
        assert loaded.last_screening_date == sample_movie.last_screening_date
        assert loaded.available_dates == sample_movie.available_dates
        assert loaded.is_premiere == sample_movie.is_premiere
        assert loaded.is_preview == sample_movie.is_preview
        assert loaded.tags == sample_movie.tags
        assert loaded.taste_score == sample_movie.taste_score
        assert loaded.category == sample_movie.category
        assert loaded.why_recommended == sample_movie.why_recommended

    def test_load_movie_not_found(self, temp_db_path):
        """Test loading a movie that doesn't exist returns None."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        loaded = db.load_movie("nonexistent-movie-id")

        assert loaded is None

    def test_save_movie_updates_existing(self, temp_db_path, sample_movie):
        """Test that saving a movie with existing ID updates it."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # Save original
        db.save_movie(sample_movie)

        # Modify and save again
        modified_movie = Movie(
            id=sample_movie.id,
            title="Updated Title",
            first_screening_date=REFERENCE_DATE,
            taste_score=9.5,  # Changed
            category=MovieCategory.MUST_SEE,
        )
        db.save_movie(modified_movie)

        # Load and verify it was updated
        loaded = db.load_movie(sample_movie.id)
        assert loaded is not None
        assert loaded.title == "Updated Title"
        assert loaded.taste_score == 9.5

    def test_save_movie_with_showtimes(self, temp_db_path):
        """Test saving a movie with showtimes."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        movie = create_movie(
            id="movie-with-showtimes",
            title="Showtime Movie",
            first_screening_date=REFERENCE_DATE,
            showtimes=[
                Showtime(time="10:00", price=250, date=REFERENCE_DATE),
                Showtime(time="14:30", price=300, format="3D", date=REFERENCE_DATE),
                Showtime(time="19:00", price=400, hall_type="VIP", date=REFERENCE_DATE),
            ],
        )

        db.save_movie(movie)

        # Load and verify showtimes
        loaded = db.load_movie(movie.id)
        assert loaded is not None
        assert len(loaded.showtimes) == 3
        assert loaded.showtimes[0].time == "10:00"
        assert loaded.showtimes[0].price == 250
        assert loaded.showtimes[1].format == "3D"
        assert loaded.showtimes[2].hall_type == "VIP"


class TestSaveLoadDigest:
    """Test saving and loading digests."""

    def test_save_digest(self, temp_db_path, sample_digest):
        """Test saving a digest to the database."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # First save the movies (digest references them)
        for movie in sample_digest.all_movies:
            db.save_movie(movie)

        # Save the digest
        db.save_digest(sample_digest)

        # Verify digest was saved
        import sqlite3

        conn = sqlite3.connect(temp_db_path)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT date, city, source FROM digests WHERE date = ?",
            (sample_digest.current_date.isoformat(),),
        )
        row = cursor.fetchone()
        conn.close()

        assert row is not None
        assert row[0] == sample_digest.current_date.isoformat()
        assert row[1] == sample_digest.city
        assert row[2] == sample_digest.source

    def test_load_digest(self, temp_db_path, sample_digest):
        """Test loading a digest from the database."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # Save movies first
        for movie in sample_digest.all_movies:
            db.save_movie(movie)

        # Save digest
        db.save_digest(sample_digest)

        # Load digest
        loaded = db.load_digest(sample_digest.current_date)

        assert loaded is not None
        assert loaded.current_date == sample_digest.current_date
        assert loaded.city == sample_digest.city
        assert loaded.source == sample_digest.source
        assert len(loaded.all_movies) == len(sample_digest.all_movies)

    def test_load_digest_not_found(self, temp_db_path):
        """Test loading a digest that doesn't exist returns None."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        loaded = db.load_digest(date(2020, 1, 1))

        assert loaded is None


class TestQueryMovies:
    """Test querying movies with criteria."""

    def test_query_movies_by_date(self, temp_db_path):
        """Test querying movies by date range."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # Create movies with different dates
        movie_today = create_movie(
            id="today",
            title="Today Movie",
            first_screening_date=REFERENCE_DATE,
        )
        movie_week = create_movie(
            id="week",
            title="Week Movie",
            first_screening_date=REFERENCE_DATE + timedelta(days=5),
        )
        movie_month = create_movie(
            id="month",
            title="Month Movie",
            first_screening_date=REFERENCE_DATE + timedelta(days=20),
        )

        db.save_movie(movie_today)
        db.save_movie(movie_week)
        db.save_movie(movie_month)

        # Query for movies showing this week
        results = db.query_movies(
            {"start_date": REFERENCE_DATE, "end_date": REFERENCE_DATE + timedelta(days=7)}
        )

        assert len(results) == 2
        ids = [m.id for m in results]
        assert "today" in ids
        assert "week" in ids
        assert "month" not in ids

    def test_query_movies_by_category(self, temp_db_path):
        """Test querying movies by category."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # Create movies with different categories
        movie_must = create_movie(
            id="must-see",
            title="Must See",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.MUST_SEE,
        )
        movie_rec = create_movie(
            id="recommended",
            title="Recommended",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.RECOMMENDED,
        )
        movie_maybe = create_movie(
            id="maybe",
            title="Maybe",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.MAYBE,
        )

        db.save_movie(movie_must)
        db.save_movie(movie_rec)
        db.save_movie(movie_maybe)

        # Query for MUST_SEE movies
        results = db.query_movies({"category": MovieCategory.MUST_SEE})

        assert len(results) == 1
        assert results[0].id == "must-see"

    def test_query_movies_by_source(self, temp_db_path):
        """Test querying movies by source."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # Create movies from different sources
        movie1 = create_movie(
            id="source1",
            title="Source 1 Movie",
            first_screening_date=REFERENCE_DATE,
            source="cinema_a",
        )
        movie2 = create_movie(
            id="source2",
            title="Source 2 Movie",
            first_screening_date=REFERENCE_DATE,
            source="cinema_b",
        )

        db.save_movie(movie1)
        db.save_movie(movie2)

        # Query for cinema_a movies
        results = db.query_movies({"source": "cinema_a"})

        assert len(results) == 1
        assert results[0].id == "source1"

    def test_query_movies_combined_criteria(self, temp_db_path):
        """Test querying movies with multiple criteria."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # Create movies with different attributes
        movie1 = create_movie(
            id="match1",
            title="Match 1",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.MUST_SEE,
            source="cinema_a",
        )
        movie2 = create_movie(
            id="match2",
            title="Match 2",
            first_screening_date=REFERENCE_DATE + timedelta(days=2),
            category=MovieCategory.MUST_SEE,
            source="cinema_a",
        )
        movie3 = create_movie(
            id="no-match-category",
            title="No Match Category",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.RECOMMENDED,
            source="cinema_a",
        )
        movie4 = create_movie(
            id="no-match-source",
            title="No Match Source",
            first_screening_date=REFERENCE_DATE,
            category=MovieCategory.MUST_SEE,
            source="cinema_b",
        )

        for m in [movie1, movie2, movie3, movie4]:
            db.save_movie(m)

        # Query for MUST_SEE from cinema_a
        results = db.query_movies(
            {"category": MovieCategory.MUST_SEE, "source": "cinema_a"}
        )

        assert len(results) == 2
        ids = [m.id for m in results]
        assert "match1" in ids
        assert "match2" in ids

    def test_query_movies_empty_criteria(self, temp_db_path):
        """Test querying movies with empty criteria returns all."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # Create a few movies
        for i in range(3):
            movie = create_movie(
                id=f"movie-{i}",
                title=f"Movie {i}",
                first_screening_date=REFERENCE_DATE,
            )
            db.save_movie(movie)

        # Query with no criteria
        results = db.query_movies({})

        assert len(results) == 3


class TestGracefulDegradation:
    """Test graceful degradation when database is unavailable."""

    def test_init_with_invalid_path_creates_directory(self):
        """Test that database handles missing directory gracefully."""
        from cinetaste_v2.persistence.database import Database

        with tempfile.TemporaryDirectory() as tmpdir:
            # Use a path where parent directory doesn't exist
            db_path = os.path.join(tmpdir, "nested", "deep", "db", "test.db")

            # Should create directories and succeed
            db = Database(db_path=db_path)
            assert os.path.exists(db_path)

    def test_load_handles_corrupt_data_gracefully(self, temp_db_path):
        """Test that loading corrupt data returns None rather than raising."""
        from cinetaste_v2.persistence.database import Database

        db = Database(db_path=temp_db_path)

        # Insert corrupt data directly
        import sqlite3

        conn = sqlite3.connect(temp_db_path)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO movies (id, title, data) VALUES (?, ?, ?)",
            ("corrupt-id", "Corrupt Movie", "not valid json"),
        )
        conn.commit()
        conn.close()

        # Loading should return None rather than raise
        result = db.load_movie("corrupt-id")
        assert result is None
