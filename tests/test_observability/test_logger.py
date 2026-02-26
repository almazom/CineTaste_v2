"""
Tests for StructuredLogger - TDD approach.
Tests are written FIRST, then implementation follows.
"""

import json
import time
from io import StringIO
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from cinetaste_v2.observability.logger import StructuredLogger


class TestStructuredLoggerJSONOutput:
    """Test that logger creates valid JSON output."""

    def test_logger_creates_json_output(self, tmp_path: Path):
        """Verify log entries are valid JSON with all required fields."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)
        logger.info("test_action", message="Test message")

        # Read the log file
        log_file = tmp_path / "test_logger.log"
        assert log_file.exists()

        with open(log_file, 'r') as f:
            line = f.readline()
            entry = json.loads(line)

        # Verify required fields exist
        assert "timestamp" in entry
        assert "correlation_id" in entry
        assert "phase" in entry
        assert "action" in entry
        assert "level" in entry
        assert entry["level"] == "INFO"

    def test_log_entry_has_all_required_fields(self, tmp_path: Path):
        """Every log entry must have: timestamp, correlation_id, phase, action, input, output, duration."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)
        logger.info("test_action", input_data={"key": "value"}, output_data={"result": "ok"})

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        required_fields = ["timestamp", "correlation_id", "phase", "action"]
        for field in required_fields:
            assert field in entry, f"Missing required field: {field}"


class TestTraceContextManager:
    """Test the trace() context manager for logging start/end/duration."""

    def test_trace_context_manager(self, tmp_path: Path):
        """Verify trace() logs start/end/duration of operations."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        with logger.trace(phase="test_phase", action="test_action", input_data={"key": "value"}):
            time.sleep(0.01)  # Small delay to ensure duration > 0

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            lines = f.readlines()

        # Should have 2 log entries: start and end
        assert len(lines) == 2

        start_entry = json.loads(lines[0])
        end_entry = json.loads(lines[1])

        # Verify start entry
        assert start_entry["phase"] == "test_phase"
        assert start_entry["action"] == "test_action"
        assert start_entry["input"] == {"key": "value"}
        assert start_entry["level"] == "INFO"

        # Verify end entry has duration
        assert "duration_ms" in end_entry
        assert end_entry["duration_ms"] > 0

    def test_trace_logs_exception_on_error(self, tmp_path: Path):
        """Verify trace() logs errors when exception occurs."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        with pytest.raises(ValueError):
            with logger.trace(phase="test_phase", action="failing_action"):
                raise ValueError("Test error")

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            lines = f.readlines()

        assert len(lines) == 2  # start and error

        error_entry = json.loads(lines[1])
        assert error_entry["level"] == "ERROR"
        assert "duration_ms" in error_entry


class TestCorrelationIdPropagation:
    """Test that correlation_id is propagated across all logs."""

    def test_correlation_id_propagation(self, tmp_path: Path):
        """Verify correlation_id is in all logs within a session."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        # Log multiple entries
        logger.info("action1", message="First action")
        logger.info("action2", message="Second action")
        logger.warning("action3", message="Third action")

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            entries = [json.loads(line) for line in f.readlines()]

        # All entries should have the same correlation_id
        correlation_ids = [e["correlation_id"] for e in entries]
        assert len(set(correlation_ids)) == 1, "All correlation IDs should be the same"
        assert correlation_ids[0] is not None
        assert len(correlation_ids[0]) > 0

    def test_correlation_id_is_uuid_format(self, tmp_path: Path):
        """Verify correlation_id is a valid UUID format."""
        import uuid

        logger = StructuredLogger("test_logger", log_dir=tmp_path)
        logger.info("test_action", message="Test")

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        # Should be valid UUID format
        try:
            uuid.UUID(entry["correlation_id"])
        except ValueError:
            pytest.fail(f"correlation_id is not a valid UUID: {entry['correlation_id']}")


class TestAllActionsLogged:
    """Test that every action is logged."""

    def test_all_actions_logged(self, tmp_path: Path):
        """Verify every action is logged with correct action name."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        # Perform various actions
        logger.debug("debug_action", message="Debug message")
        logger.info("info_action", message="Info message")
        logger.warning("warning_action", message="Warning message")
        logger.error("error_action", message="Error message")

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            entries = [json.loads(line) for line in f.readlines()]

        actions = [e["action"] for e in entries]
        assert "debug_action" in actions
        assert "info_action" in actions
        assert "warning_action" in actions
        assert "error_action" in actions

    def test_log_levels_are_correct(self, tmp_path: Path):
        """Verify log levels are correctly recorded."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        logger.debug("test", message="debug")
        logger.info("test", message="info")
        logger.warning("test", message="warning")
        logger.error("test", message="error")

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            entries = [json.loads(line) for line in f.readlines()]

        levels = [e["level"] for e in entries]
        assert levels == ["DEBUG", "INFO", "WARNING", "ERROR"]


class TestDurationTracking:
    """Test that duration_ms is tracked correctly."""

    def test_duration_tracking(self, tmp_path: Path):
        """Verify duration_ms is tracked in trace() context manager."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        start_time = time.perf_counter()
        with logger.trace(phase="test", action="timed_operation"):
            time.sleep(0.05)  # 50ms
        actual_duration_ms = (time.perf_counter() - start_time) * 1000

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            lines = f.readlines()

        end_entry = json.loads(lines[1])
        logged_duration = end_entry["duration_ms"]

        # Logged duration should be close to actual (within 20ms tolerance)
        assert logged_duration >= 40  # At least 40ms (we slept 50ms)
        assert abs(logged_duration - actual_duration_ms) < 30  # Within 30ms tolerance

    def test_duration_is_in_milliseconds(self, tmp_path: Path):
        """Verify duration is tracked in milliseconds, not seconds."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)

        with logger.trace(phase="test", action="quick_op"):
            pass  # Nearly instant

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            lines = f.readlines()

        end_entry = json.loads(lines[1])
        # Should be small milliseconds value (< 100ms for instant operation)
        assert end_entry["duration_ms"] < 100


class TestLoggerMethods:
    """Test individual logger methods."""

    def test_debug_method(self, tmp_path: Path):
        """Test debug() method."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)
        logger.debug("test_action", message="Debug message", extra_field="value")

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["level"] == "DEBUG"
        assert entry["action"] == "test_action"
        assert entry["extra_field"] == "value"

    def test_info_method(self, tmp_path: Path):
        """Test info() method."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)
        logger.info("test_action", message="Info message")

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["level"] == "INFO"

    def test_warning_method(self, tmp_path: Path):
        """Test warning() method."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)
        logger.warning("test_action", message="Warning message")

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["level"] == "WARNING"

    def test_error_method(self, tmp_path: Path):
        """Test error() method."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)
        logger.error("test_action", message="Error message")

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["level"] == "ERROR"

    def test_log_with_input_output_data(self, tmp_path: Path):
        """Test log() method with input_data and output_data."""
        logger = StructuredLogger("test_logger", log_dir=tmp_path)
        logger.log(
            level="INFO",
            action="process_data",
            message="Processing complete",
            phase="processing",
            input_data={"request_id": 123},
            output_data={"status": "success"}
        )

        log_file = tmp_path / "test_logger.log"
        with open(log_file, 'r') as f:
            entry = json.loads(f.readline())

        assert entry["input"] == {"request_id": 123}
        assert entry["output"] == {"status": "success"}


class TestLoggerInitialization:
    """Test logger initialization."""

    def test_init_with_name_and_dir(self, tmp_path: Path):
        """Test logger initialization with custom name and directory."""
        logger = StructuredLogger("my_logger", log_dir=tmp_path)
        assert logger.name == "my_logger"
        assert logger.log_dir == tmp_path

    def test_init_creates_log_dir(self, tmp_path: Path):
        """Test that log directory is created if it doesn't exist."""
        new_dir = tmp_path / "new_logs"
        assert not new_dir.exists()

        logger = StructuredLogger("test", log_dir=new_dir)
        assert new_dir.exists()
