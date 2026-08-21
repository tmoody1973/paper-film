import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import plan as P

class ClipSeconds(unittest.TestCase):
    def test_rounds_up_to_even_with_air(self):
        self.assertEqual(P.clip_seconds(2.0), 4)
        self.assertEqual(P.clip_seconds(4.2), 6)
        self.assertEqual(P.clip_seconds(6.6), 10)
    def test_min_and_max(self):
        self.assertEqual(P.clip_seconds(0.5), 4)
        self.assertEqual(P.clip_seconds(10.4), 12)
        self.assertIsNone(P.clip_seconds(10.6))

class Plan(unittest.TestCase):
    SCRIPT = {"title": "t", "beats": [
        {"id": 1, "narration": "A fox wakes.", "seconds": 2.0},
        {"id": 2, "narration": "It walks to the river and looks.", "seconds": 4.2},
    ]}
    def test_totals_and_cost(self):
        r = P.plan(self.SCRIPT)
        self.assertEqual([b["clip_seconds"] for b in r["beats"]], [4, 6])
        self.assertEqual([b["start"] for b in r["beats"]], [0, 4])
        self.assertEqual(r["total_seconds"], 10)
        self.assertEqual(r["video_credits"], 40)
        self.assertEqual(r["characters"], len("A fox wakes.") + len("It walks to the river and looks."))
        self.assertEqual(r["needs_split"], [])
    def test_split_signal(self):
        r = P.plan({"title": "t", "beats": [{"id": 1, "narration": "x", "seconds": 11.0}]})
        self.assertEqual(r["needs_split"], [1])

if __name__ == "__main__":
    unittest.main()
