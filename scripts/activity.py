"""Publish only aggregate times and GitHub contribution counts."""
import base64
import json
import os
import re
import subprocess
import sys
import time
from html import escape
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from urllib.parse import unquote

QUERY = """{user(login:"2258009564"){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def summaries(key):
    end = datetime.now(timezone(timedelta(hours=8))).date() - timedelta(days=1)
    start = end - timedelta(days=6)
    auth = base64.b64encode((key + ":").encode()).decode()
    request = Request("https://wakatime.com/api/v1/users/current/summaries"
                      f"?start={start}&end={end}&timezone=Asia%2FShanghai",
                      headers={"Authorization": "Basic " + auth})
    with urlopen(request, timeout=25) as response:
        rows = json.load(response)["data"]
    days = sorted((date.fromisoformat(row["range"]["date"]), row["grand_total"]["total_seconds"])
                  for row in rows)
    if [d for d, _ in days] != [start + timedelta(days=i) for i in range(7)]:
        raise ValueError("Incomplete week")
    if any(not 0 <= seconds <= 86400 for _, seconds in days):
        raise ValueError("Invalid duration")
    return days


def retry(call, attempts=3):
    for attempt in range(attempts):
        try:
            return call()
        except Exception as error:
            if (isinstance(error, HTTPError) and error.code == 401) or attempt == attempts - 1:
                raise
            time.sleep(5 * (attempt + 1))


def safe_summaries(key):
    """A flaky WakaTime week must not fail the whole log update."""
    try:
        return retry(lambda: summaries(key))
    except Exception as error:
        if isinstance(error, HTTPError) and error.code == 401:
            raise
        print(f"warning: skipping Last 7 days ({error})", file=sys.stderr)
        return []


def fetch_calendar():
    def load():
        payload = subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + QUERY],
                                          timeout=30)
        return json.loads(payload)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    calendar = retry(load)
    counts = [d for w in calendar["weeks"] for d in w["contributionDays"]]
    total = sum(d["contributionCount"] for d in counts)
    if total != calendar["totalContributions"]:
        # Right after the README commit the calendar can lag its own total;
        # publish the sum of the cells actually drawn, not a stale mismatch.
        print(f"warning: calendar total {calendar['totalContributions']} != cell sum {total}",
              file=sys.stderr)
        calendar["totalContributions"] = total
    return calendar


def totals(readme):
    values = re.findall(r'/badge/[^/]+?-([0-9,]+) hrs? (\d+) mins?-', unquote(readme))
    if len(values) != 2:
        raise ValueError("Unexpected WakaTime badges")
    return [f"{h}h {m}m" for h, m in values]


def weekly(readme):
    section = readme.partition("Editors:")[2].strip().split("\n\n")[0]
    editors = []
    for line in section.splitlines():
        match = re.match(r"(.+?)\s{2,}.*?([\d.]+)\s*%\s*$", line)
        if match and 0 < float(match[2]) <= 100:
            editors.append((match[1].strip(), float(match[2])))
    usage = re.search(r"([\d,]+) AI Sessions?, ([\d,]+) AI Prompts?", readme)
    return editors[:3], usage.groups() if usage else None


def draw(calendar, times, days, mobile, stats=((), None)):
    weeks = calendar["weeks"]
    counts = [d for w in weeks for d in w["contributionDays"]]
    if len(counts) < 365:
        raise ValueError("Incomplete calendar")
    total = sum(d["contributionCount"] for d in counts)
    width, x, rail = (600, 54, 25) if mobile else (1000, 78, 37)
    y = 246
    editors, usage = stats
    extra = (72 + 42*len(editors) if editors else 0) + (59 if usage else 0)
    height = y + extra + (223 if days else 0) + (221 if mobile else 248)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
             'font-family="Arial,Helvetica,sans-serif" fill="#111933" font-weight="700">',
             '<rect width="100%" height="100%" fill="#e9e9f3"/>',
             f'<path d="M{rail} 0V{height-44}" stroke="#919dc6" stroke-width="2"/>',
             f'<circle cx="{rail}" cy="25" r="8" fill="#ff6249"/>',
             f'<circle cx="{rail}" cy="{height-44}" r="6" fill="#2548df"/>']

    def text(left, top, value, size, attrs=""):
        parts.append(f'<text x="{left}" y="{top}" font-size="{size}" {attrs}>{value}</text>')

    text(x, 33, "WAKATIME", 21, 'font-family="monospace"')
    text(x-3, 112, "Coding log", 71, 'letter-spacing="-4"')
    parts.append('<path transform="translate(437 76)" fill="#ff6249" d="M0 -23 L5 -6 22 -15 10 0 23 7 6 6 4 23 -3 9 -20 20 -9 3 -23 -4 -6 -5Z"/>')
    for i, label in enumerate(["Code time", "AI code time"]):
        left = x + i*(260 if mobile else 432)
        text(left, 161, label, 23, 'fill="#2548df"')
        text(left, 211, times[i], 37 if mobile else 45)
    if editors:
        text(x, y+24, "Editors this week", 26)
        for i, (editor, share) in enumerate(editors):
            row = y+72+i*42
            start = x + (195 if mobile else 250)
            length = width-start-141
            name = editor if len(editor) <= 14 else editor[:13]+"…"
            text(x, row, escape(name), 22)
            for fraction, color in [(1, "#d0d4e8"), (share/100, "#2548df")]:
                parts.append(f'<rect x="{start}" y="{row-13}" width="{length*fraction:.2f}" height="10" fill="{color}"/>')
            text(width-35, row, f"{share:.2f}%", 21, 'text-anchor="end"')
        y += 72+42*len(editors)
    if usage:
        text(x, y+16, f"{usage[0]} AI sessions  ·  {usage[1]} prompts this week", 23, 'fill="#2548df"')
        y += 59
    if days:
        minutes = round(sum(v for _,v in days)/60)
        text(x, y+24, "Last 7 days", 26)
        text(width-35, y+24, f"{minutes//60}h {minutes%60:02}m", 26, 'text-anchor="end" fill="#2548df"')
        y += 48
        step = (width-x-24)/7
        for i, (d, seconds) in enumerate(days):
            left = x+i*step
            h = seconds/max(1,max(v for _,v in days))*80
            mins = round(seconds/60)
            text(left, y+90-h, f"{mins//60}:{mins%60:02}", 21)
            parts.append(f'<rect x="{left}" y="{y+99-h}" width="{step-15}" height="{h}" fill="#2548df"/>')
            text(left, y+128, d.strftime("%m/%d"), 18)
        y += 175
    text(x, y+24, f'{total} GitHub contributions', 26)
    text(x if mobile else width-310, y+58 if mobile else y+24,
         counts[0]["date"]+" — "+counts[-1]["date"], 21)
    step = (width-x-35)/len(weeks)
    top = y+(85 if mobile else 50)
    for col, week in enumerate(weeks):
        for d in week["contributionDays"]:
            row = (date.fromisoformat(d["date"]).weekday()+1)%7
            n = d["contributionCount"]
            color = ["#d0d4e8","#a1b7ff","#688bf4","#2548df","#172875"][min(n.bit_length(),4)]
            parts.append(f'<rect x="{x+col*step:.1f}" y="{top+row*step:.1f}" width="{step-2:.1f}" '
                         f'height="{step-2:.1f}" fill="{color}"><title>{d["date"]} · {n}</title></rect>')
    return "\n".join(parts)+"</svg>\n"


if __name__ == "__main__":
    key = (os.environ.get("WAKATIME_API_KEY") or "").strip()
    if not key and os.environ.get("GITHUB_ACTIONS"):
        raise ValueError("Missing WakaTime secret")
    calendar = fetch_calendar()
    readme = Path("README.md").read_text(encoding="utf8")
    times = totals(readme)
    days = safe_summaries(key) if key else []
    for suffix in ["", "-m"]:
        Path(f"art/log{suffix}.svg").write_text(draw(calendar, times, days, bool(suffix), weekly(readme)), encoding="utf8")
