"""
CineTaste V2 State Reconstruction Module

Provides functionality to reconstruct system state from structured logs
for debugging, auditing, and AI analysis.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional


class StateReconstructor:
    """
    Reconstructs system state from structured log files.

    Enables full state reconstruction from logs by:
    - Loading logs by correlation_id
    - Tracing phase execution
    - Generating AI-parseable execution reports
    """

    def __init__(self, log_dir: Path):
        """
        Initialize the StateReconstructor.

        Args:
            log_dir: Directory containing log files
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def replay_logs(self, correlation_id: str) -> List[Dict[str, Any]]:
        """
        Load all log entries for a given correlation_id.

        Searches all .log files in the log directory and returns
        entries matching the correlation_id in chronological order.

        Args:
            correlation_id: The correlation ID to search for

        Returns:
            List of log entries matching the correlation_id,
            sorted by timestamp
        """
        matching_logs: List[Dict[str, Any]] = []

        # Search all log files in the directory
        for log_file in self.log_dir.glob("*.log"):
            entries = self._load_logs_from_file(log_file)
            for entry in entries:
                if entry.get("correlation_id") == correlation_id:
                    # Add source file info
                    entry["source_file"] = log_file.name
                    matching_logs.append(entry)

        # Sort by timestamp for chronological order
        matching_logs.sort(key=lambda x: x.get("timestamp", ""))

        return matching_logs

    def get_phase_trace(self, correlation_id: str) -> Dict[str, Any]:
        """
        Reconstruct phase execution for a correlation_id.

        Returns information about which phases were executed,
        their durations, and actions.

        Args:
            correlation_id: The correlation ID to trace

        Returns:
            Dictionary with:
            - correlation_id: The correlation ID
            - phases: List of phase entries with duration_ms
        """
        logs = self.replay_logs(correlation_id)

        # Extract phases with durations (from trace operations)
        phases: List[Dict[str, Any]] = []
        seen_phases: set = set()

        for log in logs:
            # Only include completed trace operations (have duration_ms)
            if "duration_ms" in log and log.get("phase"):
                phase_key = (log.get("phase"), log.get("action"))
                if phase_key not in seen_phases:
                    phase_entry = {
                        "phase": log.get("phase", ""),
                        "action": log.get("action", ""),
                        "duration_ms": log.get("duration_ms", 0),
                        "timestamp": log.get("timestamp", ""),
                        "level": log.get("level", "INFO"),
                    }
                    # Include input data if present
                    if "input" in log:
                        phase_entry["input"] = log["input"]
                    phases.append(phase_entry)
                    seen_phases.add(phase_key)

        return {
            "correlation_id": correlation_id,
            "phases": phases,
        }

    def generate_ai_report(self, correlation_id: str) -> Dict[str, Any]:
        """
        Generate an AI-parseable execution report.

        Creates a structured report suitable for AI analysis,
        containing all phases, total duration, status, and errors.

        Args:
            correlation_id: The correlation ID to report on

        Returns:
            Dictionary with:
            - correlation_id: str
            - phases: List[Dict] - phase entries with durations
            - total_duration_ms: float - sum of all phase durations
            - status: "success" | "failed"
            - errors: List[str] - error messages if any
        """
        logs = self.replay_logs(correlation_id)
        phase_trace = self.get_phase_trace(correlation_id)

        # Calculate total duration
        total_duration_ms = 0.0
        for phase in phase_trace["phases"]:
            total_duration_ms += phase.get("duration_ms", 0)

        # Collect errors
        errors: List[str] = []
        for log in logs:
            if log.get("level") == "ERROR":
                error_msg = log.get("message", "Unknown error")
                errors.append(error_msg)

        # Determine status
        status = "failed" if errors else "success"

        return {
            "correlation_id": correlation_id,
            "phases": phase_trace["phases"],
            "total_duration_ms": round(total_duration_ms, 2),
            "status": status,
            "errors": errors,
        }

    def reconstruct_from_file(self, log_file: Path) -> List[Dict[str, Any]]:
        """
        Load all log entries from a specific file.

        Handles malformed JSON gracefully by skipping invalid lines.

        Args:
            log_file: Path to the log file

        Returns:
            List of valid log entries from the file
        """
        return self._load_logs_from_file(log_file)

    def _load_logs_from_file(self, log_file: Path) -> List[Dict[str, Any]]:
        """
        Load log entries from a file, handling malformed JSON.

        Args:
            log_file: Path to the log file

        Returns:
            List of valid log entries
        """
        entries: List[Dict[str, Any]] = []

        if not log_file.exists():
            return entries

        try:
            with open(log_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entry = json.loads(line)
                        entries.append(entry)
                    except json.JSONDecodeError:
                        # Skip malformed JSON lines
                        continue
        except (IOError, OSError):
            # Handle file read errors
            return entries

        return entries
