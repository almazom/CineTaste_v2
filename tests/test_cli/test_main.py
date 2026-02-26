"""
CineTaste v2 CLI Tests

Tests for the command-line interface entry point.
Uses TDD approach - tests written first.
"""

import pytest
import sys
from io import StringIO
from unittest.mock import patch, MagicMock

from cinetaste_v2.cli.main import main, create_parser


class TestCLIHelp:
    """Tests for --help functionality."""

    def test_cli_help(self, capsys):
        """Test that --help works and shows usage information."""
        with pytest.raises(SystemExit) as exc_info:
            main(["--help"])

        # --help exits with 0
        assert exc_info.value.code == 0

        captured = capsys.readouterr()
        assert "usage:" in captured.out.lower() or "cinetaste" in captured.out.lower()

    def test_cli_help_shows_commands(self, capsys):
        """Test that --help shows available commands."""
        with pytest.raises(SystemExit):
            main(["--help"])

        captured = capsys.readouterr()
        # Should show commands
        assert "fetch" in captured.out or "score" in captured.out or "digest" in captured.out


class TestCLIVersion:
    """Tests for --version functionality."""

    def test_cli_version(self, capsys):
        """Test that --version works and shows version info."""
        with pytest.raises(SystemExit) as exc_info:
            main(["--version"])

        # --version exits with 0
        assert exc_info.value.code == 0

        captured = capsys.readouterr()
        assert "2.0.0" in captured.out


class TestCLIFetchCommand:
    """Tests for the fetch command."""

    def test_cli_fetch_dry_run(self, capsys, tmp_path):
        """Test fetch command with --dry-run flag."""
        # Create a minimal config file
        config_file = tmp_path / "config.yaml"
        config_file.write_text("city: Moscow\n")

        # Should not raise, should complete successfully
        # Note: global --config must come before subcommand
        result = main(["--config", str(config_file), "fetch", "--dry-run"])

        # dry-run should succeed
        assert result == 0

        captured = capsys.readouterr()
        # Should indicate dry run mode
        assert "dry" in captured.out.lower() or "dry" in captured.err.lower() or "fetch" in captured.out.lower()

    def test_cli_fetch_with_verbose(self, capsys, tmp_path):
        """Test fetch command with verbose output."""
        config_file = tmp_path / "config.yaml"
        config_file.write_text("city: Moscow\n")

        # Note: global options --verbose and --config must come before subcommand
        result = main(["--verbose", "--config", str(config_file), "fetch", "--dry-run"])

        assert result == 0

    def test_cli_fetch_missing_config(self, capsys):
        """Test fetch command gracefully handles missing config."""
        # Note: global --config must come before subcommand
        # Without --dry-run, missing config should return error
        result = main(["--config", "/nonexistent/config.yaml", "fetch"])

        # Should handle gracefully, not crash
        assert result != 0  # Non-zero exit for error


class TestCLIScoreCommand:
    """Tests for the score command."""

    def test_cli_score_movie(self, capsys, tmp_path):
        """Test scoring a single movie."""
        # Create taste profile
        taste_file = tmp_path / "taste.yaml"
        taste_file.write_text("""
genre_preferences:
  drama:
    affinity: 5
""")

        result = main([
            "score",
            "--title", "Test Movie",
            "--genres", "drama",
            "--taste-file", str(taste_file),
        ])

        assert result == 0

        captured = capsys.readouterr()
        # Should show score output
        assert "score" in captured.out.lower() or "test movie" in captured.out.lower()

    def test_cli_score_with_director(self, capsys, tmp_path):
        """Test scoring a movie with director info."""
        taste_file = tmp_path / "taste.yaml"
        taste_file.write_text("""
canon_directors:
  Christopher Nolan:
    affinity: 10
genre_preferences:
  sci-fi:
    affinity: 8
""")

        result = main([
            "score",
            "--title", "Inception",
            "--genres", "sci-fi",
            "--directors", "Christopher Nolan",
            "--taste-file", str(taste_file),
        ])

        assert result == 0


class TestCLIDigestCommand:
    """Tests for the digest command."""

    def test_cli_digest(self, capsys, tmp_path):
        """Test generating a daily digest."""
        # Create config and taste files
        config_file = tmp_path / "config.yaml"
        config_file.write_text("city: Moscow\n")

        taste_file = tmp_path / "taste.yaml"
        taste_file.write_text("""
genre_preferences:
  drama:
    affinity: 5
""")

        # Note: global --config must come before subcommand
        result = main([
            "--config", str(config_file),
            "digest",
            "--taste-file", str(taste_file),
            "--dry-run",
        ])

        assert result == 0

    def test_cli_digest_dry_run_no_send(self, capsys, tmp_path):
        """Test that --dry-run doesn't send notifications."""
        config_file = tmp_path / "config.yaml"
        config_file.write_text("city: Moscow\n")

        taste_file = tmp_path / "taste.yaml"
        taste_file.write_text("")

        with patch("cinetaste_v2.cli.main.send_notification") as mock_send:
            # Note: global --config must come before subcommand
            result = main([
                "--config", str(config_file),
                "digest",
                "--taste-file", str(taste_file),
                "--dry-run",
            ])

            # Should not call send_notification in dry-run mode
            if mock_send.called:
                assert False, "send_notification should not be called in dry-run mode"

        assert result == 0


class TestCLIInvalidCommand:
    """Tests for invalid command handling."""

    def test_cli_invalid_command(self, capsys):
        """Test that invalid commands are handled gracefully."""
        with pytest.raises(SystemExit) as exc_info:
            main(["invalid-command"])

        # Should exit with non-zero code
        assert exc_info.value.code != 0

        captured = capsys.readouterr()
        # Should show error message
        assert "invalid" in captured.err.lower() or "error" in captured.err.lower() or "usage" in captured.err.lower()

    def test_cli_no_command(self, capsys):
        """Test that running without command shows help or error."""
        result = main([])

        # No command should return non-zero (error)
        assert result != 0


class TestCLIParser:
    """Tests for argument parser."""

    def test_create_parser_exists(self):
        """Test that create_parser function exists and works."""
        parser = create_parser()
        assert parser is not None

    def test_parser_has_fetch_command(self):
        """Test that parser has fetch subcommand."""
        parser = create_parser()
        # Parse fetch command
        args = parser.parse_args(["fetch", "--dry-run"])
        assert args.command == "fetch"
        assert args.dry_run is True

    def test_parser_has_score_command(self):
        """Test that parser has score subcommand."""
        parser = create_parser()
        args = parser.parse_args(["score", "--title", "Test"])
        assert args.command == "score"
        assert args.title == "Test"

    def test_parser_has_digest_command(self):
        """Test that parser has digest subcommand."""
        parser = create_parser()
        args = parser.parse_args(["digest", "--dry-run"])
        assert args.command == "digest"
        assert args.dry_run is True

    def test_parser_verbose_flag(self):
        """Test that --verbose flag works."""
        parser = create_parser()
        args = parser.parse_args(["--verbose", "fetch", "--dry-run"])
        assert args.verbose is True

    def test_parser_config_option(self):
        """Test that --config option works."""
        parser = create_parser()
        args = parser.parse_args(["--config", "/path/to/config.yaml", "fetch"])
        assert args.config == "/path/to/config.yaml"


class TestCLIGracefulErrorHandling:
    """Tests for graceful error handling."""

    def test_cli_handles_corrupt_taste_file(self, capsys, tmp_path):
        """Test that corrupt taste file is handled gracefully."""
        taste_file = tmp_path / "taste.yaml"
        taste_file.write_text(":::invalid yaml:::")

        result = main([
            "score",
            "--title", "Test Movie",
            "--taste-file", str(taste_file),
        ])

        # Should handle gracefully
        # Either succeed with empty profile or fail with clear error
        assert result is not None

    def test_cli_handles_missing_taste_file(self, capsys, tmp_path):
        """Test that missing taste file is handled gracefully."""
        result = main([
            "score",
            "--title", "Test Movie",
            "--taste-file", str(tmp_path / "nonexistent.yaml"),
        ])

        # Should handle gracefully
        assert result is not None
