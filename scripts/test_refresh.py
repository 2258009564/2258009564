import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from refresh import HANDLE, refresh, validate


class RatingTests(unittest.TestCase):
    def setUp(self):
        self.history = [
            dict(handle=HANDLE, contestId=i, ratingUpdateTimeSeconds=i,
                 oldRating=old, newRating=new)
            for i, (old, new) in enumerate([(0, 700), (700, 700), (700, 680)], 1)
        ]
        self.profile = dict(handle=HANDLE, rating=680, maxRating=700)

    def test_equal_ratings_are_distinct_contests(self):
        self.assertEqual(validate(self.history, self.profile, 2), [700, 700, 680])

    def test_reject_incomplete_or_inconsistent_results(self):
        for rows in [[], self.history[1:], self.history + self.history[-1:],
                     self.history[::-1], self.history[:2] + [dict(self.history[2], oldRating=1)]]:
            with self.assertRaises(ValueError):
                validate(rows, self.profile, 3)
        for change in [dict(rating=700), dict(maxRating=900), dict(handle="other")]:
            with self.assertRaises(ValueError):
                validate(self.history, self.profile | change, 3)

    @patch("refresh.time.sleep")
    @patch("refresh.fetch")
    def test_snapshot_survives_failed_refresh(self, fetch, _sleep):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rating.json"
            original = b'{"ratings":[700]}'
            path.write_bytes(original)
            fetch.side_effect = [self.history, TimeoutError()]
            with self.assertRaises(TimeoutError):
                refresh(path)
            self.assertEqual(path.read_bytes(), original)
            fetch.side_effect = [self.history, [self.profile]]
            refresh(path)
            self.assertIn("[700, 700, 680]", path.read_text())
