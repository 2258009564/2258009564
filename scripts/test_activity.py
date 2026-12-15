import unittest
from datetime import date, timedelta
from xml.etree import ElementTree

from activity import draw, totals, weekly


class TestActivity(unittest.TestCase):
    def test_badges(self):
        self.assertEqual(totals("/badge/Code%20Time-1%2C137%20hrs%2023%20mins-blue "
                                "/badge/AI%20Code%20Time-384%20hrs%2031%20mins-blue"),
                         ["1,137h 23m", "384h 31m"])
        with self.assertRaises(ValueError):
            totals("incomplete")

    def test_editor_summary(self):
        sample = "Editors:\nVS Code    2 hrs   75.50 %\nVim    1 hr   24.50 %\n\n3 AI Sessions, 7 AI Prompts"
        self.assertEqual(weekly(sample), ([("VS Code", 75.5), ("Vim", 24.5)], ("3", "7")))
        self.assertEqual(weekly(""), ([], None))

    def test_week_and_calendar(self):
        start = date(2025, 1, 5)
        days = [(start + timedelta(days=i), i * 1800) for i in range(7)]
        rows = [dict(date=str(start + timedelta(days=i)), contributionCount=1) for i in range(365)]
        calendar = dict(totalContributions=365, weeks=[
            dict(contributionDays=rows[i:i+7]) for i in range(0, 365, 7)])
        for mobile in [True, False]:
            svg = draw(calendar, ["100h 0m", "6h 0m"], days, mobile)
            ElementTree.fromstring(svg)
            self.assertIn(">3:00</text>", svg)
            self.assertEqual(svg.count("<title>"), 365)
        calendar["totalContributions"] = 0
        with self.assertRaises(ValueError):
            draw(calendar, [], [], True)
