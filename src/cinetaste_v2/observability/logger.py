"""
CineTaste V2 Structured Logger Module

Provides structured JSON logging with trace context management
for full observability of the system.
"""

import json
import time
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Optional


class StructuredLogger:
    """
    Structured logger that outputs JSON entries with full observability context.

    Every log entry includes:
    - timestamp: ISO format timestamp
    - correlation_id: UUID for tracking requests across the system
    - phase: The processing phase (e.g., 'scraping', 'scoring', 'formatting')
    - action: The specific action being performed
    - level: Log level (DEBUG, INFO, WARNING, ERROR)
    - input: Input data for the operation
    - output: Output data from the operation
    - duration_ms: Duration in milliseconds (for trace operations)
    """

    def __init__(self, name: str, log_dir: Optional[Path] = None):
        """
        Initialize the structured logger.

        Args:
            name: Logger name (used for log file name)
            log_dir: Directory for log files (default: data/logs)
        """
        self.name = name
        self.log_dir = log_dir or Path("data/logs")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self._correlation_id: Optional[str] = None

    def _get_correlation_id(self) -> str:
        """Get or create correlation ID for this session."""
        if self._correlation_id is None:
            self._correlation_id = str(uuid.uuid4())
        return self._correlation_id

    def _write(self, entry: dict) -> None:
        """Write a log entry to file."""
        log_file = self.log_dir / f"{self.name}.log"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _create_entry(
        self,
        level: str,
        action: str,
        message: str = "",
        phase: str = "",
        input_data: Optional[dict] = None,
        output_data: Optional[dict] = None,
        duration_ms: Optional[float] = None,
    ) -> dict:
        """Create a structured log entry."""
        entry = {
            "timestamp": datetime.now().isoformat(),
            "correlation_id": self._get_correlation_id(),
            "phase": phase,
            "action": action,
            "level": level,
            "message": message,
            "input": input_data or {},
            "output": output_data or {},
        }

        if duration_ms is not None:
            entry["duration_ms"] = round(duration_ms, 2)

        return entry

    def log(
        self,
        level: str,
        action: str,
        message: str = "",
        phase: str = "",
        input_data: Optional[dict] = None,
        output_data: Optional[dict] = None,
        duration_ms: Optional[float] = None,
        **kwargs: Any,
    ) -> None:
        """
        Log a structured entry.

        Args:
            level: Log level (DEBUG, INFO, WARNING, ERROR)
            action: The action being logged
            message: Human-readable message
            phase: Processing phase
            input_data: Input data for the operation
            output_data: Output data from the operation
            duration_ms: Duration in milliseconds
            **kwargs: Additional fields to include in the log entry
        """
        entry = self._create_entry(
            level=level,
            action=action,
            message=message,
            phase=phase,
            input_data=input_data,
            output_data=output_data,
            duration_ms=duration_ms,
        )

        # Add any additional kwargs
        entry.update(kwargs)

        self._write(entry)

    def debug(self, action: str, message: str = "", **kwargs: Any) -> None:
        """Log a debug message."""
        self.log(level="DEBUG", action=action, message=message, **kwargs)

    def info(self, action: str, message: str = "", **kwargs: Any) -> None:
        """Log an info message."""
        self.log(level="INFO", action=action, message=message, **kwargs)

    def warning(self, action: str, message: str = "", **kwargs: Any) -> None:
        """Log a warning message."""
        self.log(level="WARNING", action=action, message=message, **kwargs)

    def error(self, action: str, message: str = "", **kwargs: Any) -> None:
        """Log an error message."""
        self.log(level="ERROR", action=action, message=message, **kwargs)

    @contextmanager
    def trace(
        self,
        phase: str,
        action: str,
        input_data: Optional[dict] = None,
    ):
        """
        Context manager for tracing operations with start/end/duration logging.

        Args:
            phase: The processing phase
            action: The action being performed
            input_data: Input data for the operation

        Yields:
            None

        Example:
            with logger.trace(phase="scoring", action="calculate_score", input_data={"movie_id": 123}):
                # Perform scoring
                pass
        """
        start_time = time.perf_counter()

        # Log start
        self.info(
            action=action,
            message=f"Starting {action}",
            phase=phase,
            input=input_data,
        )

        error_occurred = False
        error_message = ""

        try:
            yield
        except Exception as e:
            error_occurred = True
            error_message = str(e)
            raise
        finally:
            duration_ms = (time.perf_counter() - start_time) * 1000

            if error_occurred:
                self.error(
                    action=action,
                    message=f"Failed {action}: {error_message}",
                    phase=phase,
                    input=input_data,
                    duration_ms=duration_ms,
                )
            else:
                self.info(
                    action=action,
                    message=f"Completed {action}",
                    phase=phase,
                    input=input_data,
                    duration_ms=duration_ms,
                )
