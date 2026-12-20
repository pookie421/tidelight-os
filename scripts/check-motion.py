"""Offline regression checks for the frame-clock springs."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "overlay/usr/lib/tidelight"))
from navigation import Spring


class MotionTests(unittest.TestCase):
    def test_dock_rebounds_once_then_stops(self):
        for hz in (30, 60, 120):
            motion = Spring(0, .60, .235)
            motion.target = 1
            samples = []
            for frame in range(hz):
                running = motion.advance(round(frame * 1e6 / hz))
                samples.append(motion.value)
                if not running:
                    break
            self.assertLess(len(samples), hz * .5)
            self.assertTrue(1.06 < max(samples) < 1.10)
            self.assertEqual((motion.value, motion.velocity), (1, 0))
            motion.target = 0
            self.assertTrue(motion.advance(60_000_000))
            self.assertTrue(0 < motion.value < 1)

    def test_interrupt_preserves_velocity(self):
        motion = Spring(0, .68, .29)
        motion.target = 100
        motion.advance(0)
        motion.advance(50_000)
        state = motion.value, motion.velocity
        motion.target = 0
        motion.advance(50_000)
        self.assertEqual(state, (motion.value, motion.velocity))
        self.assertGreater(motion.velocity, 0)
        motion.snap(0)
        self.assertFalse(motion.advance(60_000))
        self.assertEqual((motion.value, motion.velocity), (0, 0))

    def test_dropped_frames_do_not_slow_motion(self):
        def sample(times):
            motion = Spring(0, .72, .28)
            motion.target = 1
            for timestamp in times:
                motion.advance(timestamp)
            return motion.value, motion.velocity

        regular = sample(range(0, 150_001, 10_000))
        delayed = sample((0, 150_000))
        for a, b in zip(regular, delayed):
            self.assertAlmostEqual(a, b)


if __name__ == "__main__":
    unittest.main()
