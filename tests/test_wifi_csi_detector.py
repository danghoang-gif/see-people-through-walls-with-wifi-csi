import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.see_people_through_walls.csi_detector import (
    load_csi_from_csv,
    preprocess_csi,
    detect_motion,
    simulate_csi_trace,
)


class WifiCsiDetectorTests(unittest.TestCase):
    def test_simulate_trace_marks_motion(self):
        trace = simulate_csi_trace(num_samples=120, motion=True)
        self.assertEqual(trace.shape[0], 120)
        self.assertEqual(trace.shape[1], 3)
        self.assertGreater(trace[:, 0].std(), 0.2)

    def test_detect_motion_returns_true_for_motion_data(self):
        trace = simulate_csi_trace(num_samples=120, motion=True)
        features = preprocess_csi(trace)
        decision = detect_motion(features)
        self.assertTrue(decision["motion_detected"])
        self.assertGreater(decision["confidence"], 0.5)

    def test_detect_motion_returns_false_for_static_data(self):
        trace = simulate_csi_trace(num_samples=120, motion=False)
        features = preprocess_csi(trace)
        decision = detect_motion(features)
        self.assertFalse(decision["motion_detected"])
        self.assertLessEqual(decision["confidence"], 0.5)

    def test_load_csi_from_csv(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as handle:
            handle.write("subcarrier_1,subcarrier_2,subcarrier_3\n1.0,1.1,1.2\n1.2,1.3,1.4\n")
            path = handle.name

        try:
            trace = load_csi_from_csv(path)
            self.assertEqual(trace.shape, (2, 3))
        finally:
            os.remove(path)


if __name__ == "__main__":
    unittest.main()
