"""JSON log tailing with sliding-window error-rate anomaly detection."""

from __future__ import annotations

import json
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

import httpx


@dataclass(frozen=True, slots=True)
class LogAnomaly:
    window_start: float
    window_end: float
    total: int
    errors: int
    error_rate: float
    threshold: float

    def to_dict(self):
        return {
            "window_start": self.window_start,
            "window_end": self.window_end,
            "total": self.total,
            "errors": self.errors,
            "error_rate": self.error_rate,
            "threshold": self.threshold,
        }


def parse_log_line(line):
    try:
        data = json.loads(line)
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    return data


def is_error(record, error_statuses=(500, 502, 503, 504)):
    level = str(record.get("level", "")).lower()
    if level in {"error", "fatal", "critical"}:
        return True
    status = record.get("status_code") or record.get("status")
    try:
        return int(status) in error_statuses
    except Exception:
        return False


class ErrorRateDetector:
    def __init__(self, window_seconds=60.0, threshold=0.25, min_events=10):
        if window_seconds <= 0 or not 0 <= threshold <= 1 or min_events < 1:
            raise ValueError("invalid detector configuration")
        self.window_seconds = float(window_seconds)
        self.threshold = float(threshold)
        self.min_events = int(min_events)
        self._events = deque()

    def observe(self, timestamp, error):
        self._events.append((float(timestamp), bool(error)))
        cutoff = float(timestamp) - self.window_seconds
        while self._events and self._events[0][0] <= cutoff:
            self._events.popleft()
        total = len(self._events)
        errors = sum(1 for _, failed in self._events if failed)
        if total < self.min_events:
            return None
        rate = errors / total if total else 0.0
        if rate < self.threshold:
            return None
        start = self._events[0][0] if self._events else float(timestamp)
        return LogAnomaly(start, float(timestamp), total, errors, rate, self.threshold)

    def observe_record(self, record):
        timestamp = record.get("timestamp") or record.get("time") or time.time()
        try:
            ts = float(timestamp)
        except Exception:
            ts = time.time()
        return self.observe(ts, is_error(record))


def scan_json_lines(lines, detector=None):
    detector = detector or ErrorRateDetector()
    anomalies = []
    parsed = 0
    for line in lines:
        record = parse_log_line(line)
        if record is None:
            continue
        parsed += 1
        anomaly = detector.observe_record(record)
        if anomaly:
            anomalies.append(anomaly)
    return {"parsed": parsed, "anomalies": anomalies}


def scan_file(path, detector=None):
    with Path(path).open(encoding="utf-8", errors="ignore") as handle:
        return scan_json_lines(handle, detector)


async def notify_webhook(url, anomalies, transport=None):
    if not anomalies:
        return {"notified": False}
    payload = {
        "event": "log_anomaly.error_rate_spike",
        "anomalies": [a.to_dict() for a in anomalies],
    }
    async with httpx.AsyncClient(transport=transport, timeout=10.0) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
    return {"notified": True, "anomalies": len(anomalies)}
