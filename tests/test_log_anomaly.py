import asyncio
import json

import httpx

from infra_log_anomaly_watcher import ErrorRateDetector, is_error, notify_webhook, scan_json_lines
from infra_log_anomaly_watcher.cli import main


def test_detector_spike():
    detector = ErrorRateDetector(window_seconds=60, threshold=0.5, min_events=4)
    assert detector.observe(100, False) is None
    assert detector.observe(101, True) is None
    assert detector.observe(102, True) is None
    anomaly = detector.observe(103, True)
    assert anomaly is not None
    assert anomaly.errors == 3


def test_window_expiry():
    detector = ErrorRateDetector(window_seconds=10, threshold=0.9, min_events=2)
    detector.observe(0, True)
    detector.observe(5, True)
    assert detector.observe(100, False) is None


def test_is_error():
    assert is_error({"level": "error"})
    assert is_error({"status_code": 503})
    assert not is_error({"level": "info", "status_code": 200})


def test_scan_lines_and_cli(tmp_path, capsys):
    log = tmp_path / "app.jsonl"
    lines = []
    for i in range(6):
        lines.append(json.dumps({"timestamp": 100 + i, "level": "error" if i > 2 else "info"}))
    log.write_text("\n".join(lines))
    result = scan_json_lines(lines, ErrorRateDetector(60, 0.5, 4))
    assert result["parsed"] == 6
    assert result["anomalies"]
    assert (
        main(
            [
                str(log),
                "--threshold",
                "0.5",
                "--min-events",
                "4",
                "--format",
                "json",
                "--fail-on-anomaly",
            ]
        )
        == 1
    )
    assert "anomalies" in capsys.readouterr().out


def test_notify_mock():
    def handler(request):
        return httpx.Response(200)

    async def scenario():
        from infra_log_anomaly_watcher import LogAnomaly

        anomaly = LogAnomaly(1, 2, 10, 8, 0.8, 0.5)
        assert (
            await notify_webhook(
                "https://hooks.test/x", [anomaly], transport=httpx.MockTransport(handler)
            )
        )["notified"] is True
        assert (
            await notify_webhook("https://hooks.test/x", [], transport=httpx.MockTransport(handler))
        )["notified"] is False

    asyncio.run(scenario())
