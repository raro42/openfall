import math
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from detector import GRAVITY, FallDetector  # noqa: E402


def rest(n, t0=0, hz=50):
    dt = int(1000 / hz)
    samples = []
    t = t0
    for _ in range(n):
        samples.append((t, 0.0, 0.0, GRAVITY))
        t += dt
    return samples, t


class DetectorTest(unittest.TestCase):
    def _run(self, samples):
        det = FallDetector()
        hit = None
        for t, x, y, z in samples:
            ev = det.on_sample(t, x, y, z)
            if ev:
                hit = ev
        return hit

    def test_walk_is_not_a_fall(self):
        samples = []
        t = 0
        for i in range(400):
            z = GRAVITY + 2.0 * math.sin(i / 3.0)
            samples.append((t, 0.4, 0.2, z))
            t += 20
        self.assertIsNone(self._run(samples))

    def test_impact_then_still_is_a_fall(self):
        samples, t = rest(20)
        samples.append((t, 0.0, 0.0, 3.4 * GRAVITY))
        t += 20
        more, _ = rest(600, t0=t)
        samples.extend(more)
        hit = self._run(samples)
        self.assertIsNotNone(hit)
        self.assertGreaterEqual(hit.peak_g, 2.8)

    def test_impact_then_move_is_not_a_fall(self):
        samples, t = rest(20)
        samples.append((t, 0.0, 0.0, 3.4 * GRAVITY))
        t += 20
        still, t = rest(80, t0=t)  # settle window
        samples.extend(still)
        for i in range(200):
            samples.append((t, 0.0, 0.0, GRAVITY + 8.0))
            t += 20
        self.assertIsNone(self._run(samples))

    def test_cooldown_blocks_second_event(self):
        det = FallDetector(still_ms=200, settle_ms=40, cooldown_ms=5000)
        t = 0
        events = 0
        for _ in range(10):
            det.on_sample(t, 0, 0, GRAVITY)
            t += 20
        det.on_sample(t, 0, 0, 3.5 * GRAVITY)
        t += 20
        for _ in range(40):
            if det.on_sample(t, 0, 0, GRAVITY):
                events += 1
            t += 20
        det.on_sample(t, 0, 0, 3.5 * GRAVITY)
        t += 20
        for _ in range(40):
            if det.on_sample(t, 0, 0, GRAVITY):
                events += 1
            t += 20
        self.assertEqual(events, 1)


if __name__ == "__main__":
    unittest.main()
