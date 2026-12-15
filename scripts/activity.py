"""Publish only aggregate times and GitHub contribution counts."""
import base64
import json
import os
import re
import subprocess
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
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
    days = [(date.fromisoformat(row["range"]["date"]), row["grand_total"]["total_seconds"])
            for row in rows]
    if [d for d, _ in days] != [start + timedelta(days=i) for i in range(7)]:
        raise ValueError("Incomplete week")
    if any(not 0 <= seconds <= 86400 for _, seconds in days):
        raise ValueError("Invalid duration")
    return days


def totals(readme):
    values = re.findall(r'/badge/[^/]+?-([0-9,]+) hrs? (\d+) mins?-', unquote(readme))
    if len(values) != 2:
        raise ValueError("Unexpected WakaTime badges")
    return [f"{h}h {m}m" for h, m in values]


def draw(calendar, times, days, mobile):
    weeks = calendar["weeks"]
    counts = [d for w in weeks for d in w["contributionDays"]]
    if len(counts) < 365 or sum(d["contributionCount"] for d in counts) != calendar["totalContributions"]:
        raise ValueError("Incomplete calendar")
    width, x, rail = (600, 54, 25) if mobile else (1000, 78, 37)
    y = 246
    height = y + (175 if days else 0) + (221 if mobile else 248)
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
    for i, label in enumerate(["Code time", "AI code time"]):
        left = x + i*(260 if mobile else 432)
        text(left, 161, label, 23, 'fill="#2548df"')
        text(left, 211, times[i], 37 if mobile else 45)
    if days:
        step = (width-x-24)/7
        for i, (d, seconds) in enumerate(days):
            left = x+i*step
            h = seconds/max(1,max(v for _,v in days))*80
            mins = round(seconds/60)
            text(left, y+90-h, f"{mins//60}:{mins%60:02}", 21)
            parts.append(f'<rect x="{left}" y="{y+99-h}" width="{step-15}" height="{h}" fill="#2548df"/>')
            text(left, y+128, d.strftime("%m/%d"), 18)
        y += 175
    text(x, y+24, f'{calendar["totalContributions"]} GitHub contributions', 26)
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
    payload = subprocess.check_output(["gh", "api", "graphql", "-f", "query="+QUERY])
    calendar = json.loads(payload)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    times = totals(Path("README.md").read_text(encoding="utf8"))
    key = os.environ.get("WAKATIME_API_KEY")
    days = summaries(key) if key else []
    if not days and os.environ.get("GITHUB_ACTIONS"):
        raise ValueError("Missing WakaTime secret")
    for suffix in ["", "-m"]:
        Path(f"art/log{suffix}.svg").write_text(draw(calendar, times, days, bool(suffix)), encoding="utf8")
