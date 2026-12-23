"""Wrist fall detector used by tests and the simulator.

The Wear app uses the same states and thresholds in Kotlin.
This is a proof of concept. It is not a medical device.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional


GRAVITY = 9.80665


@dataclass
class FallEvent:
    peak_g: float
    t_ms: int
    reason: str = "impact_then_still"


class FallDetector:
    """Impact, then a still wrist, means a possible fall.

    A clap or a dropped arm can spike the accelerometer. The person
    usually keeps moving after that. A fall often ends with a still wrist.
    """

    def __init__(
        self,
        impact_g: float = 2.8,
        settle_ms: int = 1500,
        still_ms: int = 8000,
        still_band_g: float = 0.35,
        move_g: float = 1.6,
        cooldown_ms: int = 60000,
    ) -> None:
        self.impact_g = impact_g
        self.settle_ms = settle_ms
        self.still_ms = still_ms
        self.still_band_g = still_band_g
        self.move_g = move_g
        self.cooldown_ms = cooldown_ms
        self.reset()

    def reset(self) -> None:
        self.state = "idle"
        self.peak_g = 0.0
        self.impact_t = 0
        self.still_start = 0
        self.cooldown_until = 0

    def on_sample(self, t_ms: int, x: float, y: float, z: float) -> Optional[FallEvent]:
        mag_g = math.sqrt(x * x + y * y + z * z) / GRAVITY

        if self.state == "cooldown":
            if t_ms >= self.cooldown_until:
                self.state = "idle"
            else:
                return None

        if self.state == "idle":
            if mag_g >= self.impact_g:
                self.state = "settle"
                self.peak_g = mag_g
                self.impact_t = t_ms
            return None

        if mag_g > self.peak_g:
            self.peak_g = mag_g

        if self.state == "settle":
            if t_ms - self.impact_t >= self.settle_ms:
                self.state = "still"
                self.still_start = t_ms
            return None

        if self.state == "still":
            moving = mag_g >= self.move_g or abs(mag_g - 1.0) > self.still_band_g
            if moving:
                self.state = "idle"
                self.peak_g = 0.0
                return None
            if t_ms - self.still_start >= self.still_ms:
                event = FallEvent(peak_g=self.peak_g, t_ms=t_ms)
                self.state = "cooldown"
                self.cooldown_until = t_ms + self.cooldown_ms
                return event
        return None
