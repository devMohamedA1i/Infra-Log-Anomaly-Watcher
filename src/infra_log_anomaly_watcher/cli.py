"""CLI for infra-log-anomaly-watcher."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from . import __version__
from .core import ErrorRateDetector, notify_webhook, scan_file


def build_parser():
    p = argparse.ArgumentParser(
        prog="infra-log-anomaly-watcher",
        description="Detect error-rate spikes in JSON logs and alert a webhook.",
    )
    p.add_argument("logfile", type=Path)
    p.add_argument("--window-seconds", type=float, default=60.0)
    p.add_argument("--threshold", type=float, default=0.25)
    p.add_argument("--min-events", type=int, default=10)
    p.add_argument("--webhook")
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.add_argument("--fail-on-anomaly", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        detector = ErrorRateDetector(args.window_seconds, args.threshold, args.min_events)
        result = scan_file(args.logfile, detector)
        notification = None
        if args.webhook:
            notification = asyncio.run(notify_webhook(args.webhook, result["anomalies"]))
        if args.format == "json":
            print(
                json.dumps(
                    {
                        "parsed": result["parsed"],
                        "anomalies": [a.to_dict() for a in result["anomalies"]],
                        "notification": notification,
                    },
                    indent=2,
                )
            )
        else:
            print(f"parsed={result['parsed']} anomalies={len(result['anomalies'])}")
            for anomaly in result["anomalies"]:
                print(
                    f"error_rate={anomaly.error_rate:.2f} errors={anomaly.errors}/{anomaly.total}"
                )
        return 1 if args.fail_on_anomaly and result["anomalies"] else 0
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
