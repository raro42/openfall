#!/usr/bin/env python3
"""Replay a synthetic fall and post the alert to a local gateway."""

from __future__ import annotations

import json
import os
import sys
import time
from urllib.request import Request, urlopen

sys.path.insert(0, os.path.dirname(__file__))
from detector import GRAVITY, FallDetector  # noqa: E402


def samples():
    t = 0
    for _ in range(30):
        yield t, 0.0, 0.0, GRAVITY
        t += 20
    yield t, 0.0, 0.0, 3.6 * GRAVITY
    t += 20
    for _ in range(600):
        yield t, 0.0, 0.0, GRAVITY
        t += 20


def main() -> None:
    det = FallDetector()
    event = None
    for t, x, y, z in samples():
        event = det.on_sample(t, x, y, z) or event
    if event is None:
        raise SystemExit("detector did not fire")
    url = os.environ.get("OPENFALL_URL", "http://127.0.0.1:8787/v1/alert")
    token = os.environ.get("OPENFALL_TOKEN", "change-me")
    payload = {
        "event": "fall",
        "device_id": "simulator",
        "peak_g": round(event.peak_g, 2),
        "transport": "wifi",
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    req = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
        method="POST",
    )
    with urlopen(req, timeout=10) as resp:
        print(resp.read().decode("utf-8"))


if __name__ == "__main__":
    main()
