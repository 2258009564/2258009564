"""Refresh alisa22580's complete, unpaginated Codeforces rating history."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen

HANDLE = "alisa22580"
SNAPSHOT = Path(__file__).resolve().parents[1] / "data/rating.json"


def fetch(query):
    with urlopen("https://codeforces.com/api/" + query, timeout=30) as response:
        body = json.load(response)
    if body["status"] != "OK" or not body["result"]:
        raise ValueError("Codeforces returned no usable data")
    return body["result"]


def validate(history, profile, previous_count):
    if not history or len(history) < previous_count:
        raise ValueError("Shorter history requires manual review")
    ratings = []
    contests = set()
    timestamp = 0
    for row in history:
        if (row["handle"] != HANDLE or row["contestId"] in contests
                or row["ratingUpdateTimeSeconds"] < timestamp
                or row["oldRating"] != (ratings[-1] if ratings else 0)
                or type(row["newRating"]) is not int):
            raise ValueError("Inconsistent Codeforces history")
        timestamp = row["ratingUpdateTimeSeconds"]
        contests.add(row["contestId"])
        ratings.append(row["newRating"])
    if (profile["handle"] != HANDLE or profile["rating"] != ratings[-1]
            or profile["maxRating"] != max(ratings)):
        raise ValueError("Codeforces profile and history disagree")
    return ratings


def refresh(path=SNAPSHOT):
    previous = json.loads(path.read_text(encoding="utf-8"))
    history = fetch(f"user.rating?handle={HANDLE}")
    time.sleep(3)
    profile, = fetch(f"user.info?handles={HANDLE}")
    ratings = validate(history, profile, len(previous["ratings"]))
    data = {"date": datetime.now(timezone.utc).date().isoformat(), "ratings": ratings}
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data) + "\n", encoding="utf-8")
    temporary.replace(path)


if __name__ == "__main__":
    refresh()
