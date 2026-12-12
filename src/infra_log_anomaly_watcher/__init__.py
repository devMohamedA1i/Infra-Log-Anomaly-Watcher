"""JSON log anomaly detection."""

from .core import (
    ErrorRateDetector,
    LogAnomaly,
    is_error,
    notify_webhook,
    scan_file,
    scan_json_lines,
)

__version__ = "0.1.0"
__all__ = [
    "ErrorRateDetector",
    "LogAnomaly",
    "is_error",
    "notify_webhook",
    "scan_file",
    "scan_json_lines",
]
