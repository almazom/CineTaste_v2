"""
Tests for StateReconstructor - TDD approach.
Tests are written FIRST, then implementation follows.
"""

import json
import time
from pathlib import Path
from typing import Dict, Any, List

import pytest

from cinetaste_v2.observability.logger import StructuredLogger


class TestReplayLogs:
    """Test replay_logs() method - load all logs for a correlation_id."""

    def test_replay_logs_returns_all_entries_for_correlation_id(self, tmp_path: Path):
        """Verify replay_logs returns all log entries for a given correlation_id."""
        # Create logs with known correlation_id
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        # Log several entries
        logger.info("action1", message="First", phase="phase1")
        logger.info("action2", message="Second", phase="phase2")
        logger.info("action3", message="Third", phase="phase3")

        # Get the correlation_id from the first log entry
        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            first_entry = json.loads(f.readline())
        correlation_id = first_entry["correlation_id"]

        # Import and use StateReconstructor
        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        logs = reconstructor.replay_logs(correlation_id)

        # Verify we got all 3 entries
        assert len(logs) == 3
        assert all(log["correlation_id"] == correlation_id for log in logs)

    def test_replay_logs_returns_empty_list_for_unknown_correlation_id(self, tmp_path: Path):
        """Verify replay_logs returns empty list when correlation_id not found."""
        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        logs = reconstructor.replay_logs("unknown-correlation-id-12345")

        assert logs == []

    def test_replay_logs_loads_from_multiple_log_files(self, tmp_path: Path):
        """Verify replay_logs can find entries across multiple log files."""
        # Create two loggers (simulating different modules)
        logger1 = StructuredLogger("module1", log_dir=tmp_path)
        logger2 = StructuredLogger("module2", log_dir=tmp_path)

        # Get correlation_id from logger1
        logger1.info("action1", message="From module1")
        correlation_id = logger1._get_correlation_id()

        # Logger2 needs to use same correlation_id - simulate by setting it
        logger2._correlation_id = correlation_id
        logger2.info("action2", message="From module2")

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        logs = reconstructor.replay_logs(correlation_id)

        # Should find entries from both log files
        assert len(logs) == 2
        sources = {log.get("source_file") for log in logs}
        # Note: implementation should track source file
        assert len(sources) == 2 or len(logs) == 2  # Flexible on source tracking

    def test_replay_logs_preserves_chronological_order(self, tmp_path: Path):
        """Verify replay_logs returns logs in chronological order."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        # Log entries with small delays
        logger.info("action1", message="First", phase="phase1")
        time.sleep(0.01)
        logger.info("action2", message="Second", phase="phase2")
        time.sleep(0.01)
        logger.info("action3", message="Third", phase="phase3")

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            correlation_id = json.loads(f.readline())["correlation_id"]

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        logs = reconstructor.replay_logs(correlation_id)

        # Verify chronological order by timestamp
        timestamps = [log["timestamp"] for log in logs]
        assert timestamps == sorted(timestamps)


class TestGetPhaseTrace:
    """Test get_phase_trace() method - reconstruct phase execution."""

    def test_get_phase_trace_returns_phases_with_durations(self, tmp_path: Path):
        """Verify get_phase_trace returns phases with their durations."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        # Use trace to log phases with durations
        with logger.trace(phase="scraping", action="fetch_data", input_data={"url": "test"}):
            time.sleep(0.01)

        with logger.trace(phase="scoring", action="calculate_score", input_data={"movie_id": "123"}):
            time.sleep(0.01)

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            correlation_id = json.loads(f.readline())["correlation_id"]

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        phase_trace = reconstructor.get_phase_trace(correlation_id)

        # Verify structure
        assert "correlation_id" in phase_trace
        assert "phases" in phase_trace
        assert len(phase_trace["phases"]) >= 2

        # Each phase should have action and duration
        for phase in phase_trace["phases"]:
            assert "phase" in phase
            assert "action" in phase
            assert "duration_ms" in phase

    def test_get_phase_trace_groups_by_phase_name(self, tmp_path: Path):
        """Verify get_phase_trace groups actions by phase name."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        # Multiple actions in same phase
        with logger.trace(phase="scraping", action="fetch_movies"):
            pass

        with logger.trace(phase="scraping", action="parse_html"):
            pass

        with logger.trace(phase="scoring", action="calculate"):
            pass

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            correlation_id = json.loads(f.readline())["correlation_id"]

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        phase_trace = reconstructor.get_phase_trace(correlation_id)

        phases = phase_trace["phases"]
        phase_names = [p["phase"] for p in phases]

        # Should have entries for scraping and scoring
        assert "scraping" in phase_names
        assert "scoring" in phase_names

    def test_get_phase_trace_returns_empty_for_unknown_correlation_id(self, tmp_path: Path):
        """Verify get_phase_trace returns empty structure for unknown correlation_id."""
        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        phase_trace = reconstructor.get_phase_trace("unknown-id-12345")

        assert phase_trace["correlation_id"] == "unknown-id-12345"
        assert phase_trace["phases"] == []


class TestGenerateAIReport:
    """Test generate_ai_report() method - AI-parseable execution report."""

    def test_generate_ai_report_returns_required_structure(self, tmp_path: Path):
        """Verify generate_ai_report returns the required AI-parseable structure."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        # Create a complete execution trace
        with logger.trace(phase="scraping", action="fetch_data", input_data={"url": "test"}):
            time.sleep(0.01)

        with logger.trace(phase="scoring", action="calculate", input_data={"movie_id": "123"}):
            time.sleep(0.01)

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            correlation_id = json.loads(f.readline())["correlation_id"]

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        report = reconstructor.generate_ai_report(correlation_id)

        # Verify required fields
        assert "correlation_id" in report
        assert "phases" in report
        assert "total_duration_ms" in report
        assert "status" in report
        assert "errors" in report

        # Verify types
        assert isinstance(report["correlation_id"], str)
        assert isinstance(report["phases"], list)
        assert isinstance(report["total_duration_ms"], (int, float))
        assert report["status"] in ("success", "failed")
        assert isinstance(report["errors"], list)

    def test_generate_ai_report_status_success_when_no_errors(self, tmp_path: Path):
        """Verify status is 'success' when no errors in logs."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        with logger.trace(phase="test", action="action1"):
            pass

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            correlation_id = json.loads(f.readline())["correlation_id"]

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        report = reconstructor.generate_ai_report(correlation_id)

        assert report["status"] == "success"
        assert report["errors"] == []

    def test_generate_ai_report_status_failed_when_errors_present(self, tmp_path: Path):
        """Verify status is 'failed' when errors are in logs."""
        from cinetaste_v2.observability.reconstruction import StateReconstructor

        # Create logger and log an error using trace context manager
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        # Use pytest.raises to properly catch the exception
        with pytest.raises(ValueError):
            with logger.trace(phase="test", action="will_fail"):
                raise ValueError("Test error message")

        correlation_id = logger._get_correlation_id()

        reconstructor = StateReconstructor(log_dir=tmp_path)
        report = reconstructor.generate_ai_report(correlation_id)

        assert report["status"] == "failed"
        assert len(report["errors"]) > 0
        assert "Test error message" in report["errors"][0]

    def test_generate_ai_report_calculates_total_duration(self, tmp_path: Path):
        """Verify total_duration_ms is sum of all phase durations."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        with logger.trace(phase="phase1", action="action1"):
            time.sleep(0.02)  # ~20ms

        with logger.trace(phase="phase2", action="action2"):
            time.sleep(0.02)  # ~20ms

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            correlation_id = json.loads(f.readline())["correlation_id"]

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        report = reconstructor.generate_ai_report(correlation_id)

        # Total should be at least 35ms (two ~20ms operations, allowing some variance)
        assert report["total_duration_ms"] >= 35

    def test_generate_ai_report_is_json_serializable(self, tmp_path: Path):
        """Verify the report can be serialized to JSON."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        with logger.trace(phase="test", action="action"):
            pass

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            correlation_id = json.loads(f.readline())["correlation_id"]

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        report = reconstructor.generate_ai_report(correlation_id)

        # Should be JSON serializable
        json_str = json.dumps(report, ensure_ascii=False)
        parsed = json.loads(json_str)

        assert parsed["correlation_id"] == correlation_id

    def test_generate_ai_report_returns_empty_for_unknown_correlation_id(self, tmp_path: Path):
        """Verify generate_ai_report handles unknown correlation_id gracefully."""
        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        report = reconstructor.generate_ai_report("unknown-id-99999")

        assert report["correlation_id"] == "unknown-id-99999"
        assert report["phases"] == []
        assert report["total_duration_ms"] == 0
        assert report["status"] == "success"
        assert report["errors"] == []


class TestReconstructFromFile:
    """Test reconstruct_from_file() method - load logs from specific file."""

    def test_reconstruct_from_file_loads_logs(self, tmp_path: Path):
        """Verify reconstruct_from_file loads logs from a specific file."""
        logger = StructuredLogger("specific_logger", log_dir=tmp_path)

        logger.info("action1", message="First")
        logger.info("action2", message="Second")

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        log_file = tmp_path / "specific_logger.log"
        logs = reconstructor.reconstruct_from_file(log_file)

        assert len(logs) == 2
        assert logs[0]["message"] == "First"
        assert logs[1]["message"] == "Second"

    def test_reconstruct_from_file_returns_empty_for_nonexistent_file(self, tmp_path: Path):
        """Verify reconstruct_from_file returns empty list for missing file."""
        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        logs = reconstructor.reconstruct_from_file(tmp_path / "nonexistent.log")

        assert logs == []

    def test_reconstruct_from_file_handles_malformed_json(self, tmp_path: Path):
        """Verify reconstruct_from_file handles malformed JSON gracefully."""
        # Create a file with some valid and some invalid JSON
        log_file = tmp_path / "mixed.log"
        with open(log_file, 'w') as f:
            f.write('{"valid": "entry1"}\n')
            f.write('invalid json line\n')
            f.write('{"valid": "entry2"}\n')

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        logs = reconstructor.reconstruct_from_file(log_file)

        # Should only return valid entries
        assert len(logs) == 2
        assert logs[0]["valid"] == "entry1"
        assert logs[1]["valid"] == "entry2"


class TestStateReconstructorInit:
    """Test StateReconstructor initialization."""

    def test_init_with_log_dir(self, tmp_path: Path):
        """Verify initialization with log directory."""
        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)

        assert reconstructor.log_dir == tmp_path

    def test_init_creates_log_dir_if_not_exists(self, tmp_path: Path):
        """Verify log_dir is created if it doesn't exist."""
        new_dir = tmp_path / "new_logs"
        assert not new_dir.exists()

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=new_dir)

        assert new_dir.exists()
        assert reconstructor.log_dir == new_dir


class TestPhaseStructure:
    """Test the structure of phase entries in reports."""

    def test_phase_entries_have_required_fields(self, tmp_path: Path):
        """Verify each phase entry has all required fields."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        with logger.trace(
            phase="scraping",
            action="fetch_movies",
            input_data={"cinema": "test"}
        ):
            time.sleep(0.01)

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            correlation_id = json.loads(f.readline())["correlation_id"]

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        report = reconstructor.generate_ai_report(correlation_id)

        # Each phase should have required fields
        for phase in report["phases"]:
            assert "phase" in phase
            assert "action" in phase
            assert "duration_ms" in phase
            assert "timestamp" in phase

    def test_phase_entries_include_input_data(self, tmp_path: Path):
        """Verify phase entries include input data when available."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        with logger.trace(
            phase="scoring",
            action="calculate",
            input_data={"movie_id": "movie-123", "algorithm": "v2"}
        ):
            pass

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            correlation_id = json.loads(f.readline())["correlation_id"]

        from cinetaste_v2.observability.reconstruction import StateReconstructor

        reconstructor = StateReconstructor(log_dir=tmp_path)
        report = reconstructor.generate_ai_report(correlation_id)

        # Find the scoring phase
        scoring_phase = next(
            (p for p in report["phases"] if p["phase"] == "scoring"),
            None
        )
        assert scoring_phase is not None
        assert "input" in scoring_phase
        assert scoring_phase["input"]["movie_id"] == "movie-123"
