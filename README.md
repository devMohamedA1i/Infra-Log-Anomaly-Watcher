# infra-log-anomaly-watcher

Lightweight JSON log-tailer detecting error-rate spikes in a sliding window and firing structured webhook notifications.

Built in Python for DevOps, application security, and backend infrastructure—container-ready, auditable, and tested offline.

## Problem

Error storms hide in high-volume logs. This watcher parses JSON lines into a sliding window, computes error rate, and alerts only on sustained spikes.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Scan a log file:

```bash
infra-log-anomaly-watcher app.jsonl --window-seconds 60 --threshold 0.25 --min-events 20
```

3. Alert on spikes:

```bash
infra-log-anomaly-watcher app.jsonl --webhook https://hooks.example.com/logs --format json
```

## Architecture

Records are errors when level is error/fatal/critical or status is 500/502/503/504. `ErrorRateDetector` prunes timestamps outside the window and returns an anomaly when total events and error fraction cross thresholds. Webhook payloads carry the window evidence.

## Usage

```python
from infra_log_anomaly_watcher import ErrorRateDetector

detector = ErrorRateDetector(window_seconds=60, threshold=0.25, min_events=20)
anomaly = detector.observe_record({"level": "error", "timestamp": 1700000000})
```

CLI flags: positional `logfile`, `--window-seconds`, `--threshold`, `--min-events`, `--webhook`, `--format {text,json}`, and `--fail-on-anomaly`.

## License

Apache-2.0. See [LICENSE](LICENSE).
