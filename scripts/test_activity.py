import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from xml.etree import ElementTree

import activity
from activity import draw, fetch_calendar, safe_summaries, summaries, totals, weekly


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
        for mobile in [True, False]:
            svg = draw(calendar, ["100h 0m", "6h 0m"], [], mobile)
            ElementTree.fromstring(svg)
            self.assertNotIn("Last 7 days", svg)
            self.assertIn(">100h 0m</text>", svg)
            self.assertIn(">365 GitHub contributions</text>", svg)
        calendar["weeks"] = calendar["weeks"][:10]
        with self.assertRaises(ValueError):
            draw(calendar, [], [], True)

    def test_flaky_wakatime_week_degrades(self):
        stderr = io.StringIO()
        with (patch.object(activity.time, "sleep") as sleep,
              patch.object(activity, "summaries", side_effect=ValueError("Incomplete week")) as mock_summaries,
              contextlib.redirect_stderr(stderr)):
            self.assertEqual(safe_summaries("key"), [])
        self.assertEqual(mock_summaries.call_count, 3)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [5, 10])
        self.assertIn("skipping Last 7 days", stderr.getvalue())

    def test_wakatime_auth_error_not_swallowed(self):
        error = HTTPError("https://wakatime.com/api/v1/users/current/summaries",
                          401, "Unauthorized", {}, None)
        with (patch.object(activity.time, "sleep") as sleep,
              patch.object(activity, "summaries", side_effect=error) as mock_summaries):
            with self.assertRaises(HTTPError) as ctx:
                safe_summaries("bad")
        self.assertEqual(ctx.exception.code, 401)
        self.assertEqual(mock_summaries.call_count, 1)
        sleep.assert_not_called()

    def test_summaries_sorts_out_of_order_and_rejects_short_week(self):
        end = datetime.now(timezone(timedelta(hours=8))).date() - timedelta(days=1)
        start = end - timedelta(days=6)
        rows = [{"range": {"date": str(start + timedelta(days=i))},
                 "grand_total": {"total_seconds": i * 60}}
                for i in range(6, -1, -1)]
        payload = json.dumps({"data": rows}).encode()
        with patch.object(activity, "urlopen", return_value=contextlib.nullcontext(io.BytesIO(payload))):
            result = summaries("key")
        self.assertEqual([d for d, _ in result], [start + timedelta(days=i) for i in range(7)])

        short_payload = json.dumps({"data": rows[:-1]}).encode()
        with patch.object(activity, "urlopen", return_value=contextlib.nullcontext(io.BytesIO(short_payload))):
            with self.assertRaises(ValueError):
                summaries("key")

    def test_fetch_calendar_retries_and_uses_cell_sum(self):
        start = date(2025, 1, 5)
        rows = [dict(date=str(start + timedelta(days=i)), contributionCount=1) for i in range(365)]
        calendar = dict(totalContributions=0, weeks=[
            dict(contributionDays=rows[i:i+7]) for i in range(0, 365, 7)])
        payload = json.dumps({"data": {"user": {"contributionsCollection": {
            "contributionCalendar": calendar}}}}).encode()
        stderr = io.StringIO()
        with (patch.object(activity.time, "sleep") as sleep,
              patch.object(activity.subprocess, "check_output",
                           side_effect=[subprocess.CalledProcessError(1, "gh"), payload]) as mock_cmd,
              contextlib.redirect_stderr(stderr)):
            result = fetch_calendar()
        self.assertEqual(mock_cmd.call_count, 2)
        self.assertEqual(mock_cmd.call_args.kwargs.get("timeout"), 30)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [5])
        self.assertEqual(result["totalContributions"], 365)
        self.assertIn("calendar total 0 != cell sum 365", stderr.getvalue())

    def test_missing_or_blank_secret_fails_in_actions(self):
        script = str(Path(activity.__file__).resolve())
        for value in [None, "", "   \n"]:
            env = {k: v for k, v in os.environ.items() if k != "WAKATIME_API_KEY"}
            env["GITHUB_ACTIONS"] = "true"
            if value is not None:
                env["WAKATIME_API_KEY"] = value
            proc = subprocess.run([sys.executable, script], env=env,
                                  capture_output=True, text=True)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn("Missing WakaTime secret", proc.stderr)
