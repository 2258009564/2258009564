"""Render self-contained GitHub covers. Run from the repository root."""
from base64 import b64encode
from pathlib import Path
import json

data = json.loads(Path("data/rating.json").read_text())
ratings = data["ratings"]
avatar = b64encode(Path("data/avatar.png").read_bytes()).decode()
ink, blue = "#162144", "#244ac9"


def render(mobile):
    w, h = (640, 574) if mobile else (1200, 492)
    size = 363 if mobile else 530
    x = 32 if mobile else 54
    bottom = 352 if mobile else 354
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 viewBox="0 0 {w} {h}" font-family="Arial,Helvetica,sans-serif">
<title>alisa22580 · Codeforces peak {max(ratings)}, current {ratings[-1]}</title>
<defs>
 <linearGradient id="fade"><stop stop-color="#e9e9f3"/><stop offset="1" stop-color="#e9e9f3" stop-opacity="0"/></linearGradient>
 <style>@media (prefers-reduced-motion:no-preference){{polyline{{animation:trace 1.25s ease-out}}@keyframes trace{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}}}</style>
</defs>
<rect width="100%" height="100%" fill="#e9e9f3"/>
<image x="{w-size}" y="-4" width="{size}" height="{size}" xlink:href="data:image/png;base64,{avatar}"/>
<rect x="{w-size-1}" width="{size*.23}" height="{size}" fill="url(#fade)"/>
<rect y="{bottom}" width="{w}" height="{h-bottom}" fill="{ink}"/>"""]

    def label(left, y, text, px, color=ink, spacing=0, weight=700, family="Arial,Helvetica,sans-serif"):
        parts.append(f'<text x="{left}" y="{y}" font-size="{px}" font-weight="{weight}" '
                     f'letter-spacing="{spacing}" font-family="{family}" fill="{color}">{text}</text>')

    label(x, 52 if mobile else 60, "ACMer", 28 if mobile else 30, blue, 1)
    label(x-3, 122 if mobile else 164, "alisa22580", 52 if mobile else 115, ink, -3 if mobile else -6, 700, "Georgia,serif")
    label(x-5, 246 if mobile else 310, str(max(ratings)), 108 if mobile else 145, blue, -5)
    label(x if mobile else 393, 301 if mobile else 262, "Codeforces", 29 if mobile else 34)
    if mobile:
        label(x, 335, "PEAK RATING", 21, ink, 2)
    else:
        label(395, 305, "PEAK RATING", 23, ink, 3)
    label(x, bottom+52, f"{ratings[-1]} current", 33, "#ffffff")
    label(x, bottom+94, f"{len(ratings)} rated contests", 24, "#b5cbff")
    label(w-187, bottom+53 if mobile else h-29, data["date"], 24, "#cedbfd", 0, 400)
    left, right = (x,w-38) if mobile else (332,w-232)
    floor, height = (h-33,82) if mobile else (h-26,85)
    low, high = min(ratings), max(ratings)
    points = [(left+i*(right-left)/max(1,len(ratings)-1),
               floor-height*(v-low)/max(1,high-low)) for i,v in enumerate(ratings)]
    coords = " ".join(f"{a:.1f},{b:.1f}" for a,b in points)
    a,b = points[ratings.index(high)]
    parts.append(f'<polyline points="{coords}" pathLength="1" stroke-dasharray="1 1" stroke="#87ccff" stroke-width="4" fill="none" stroke-linejoin="round"/>')
    parts.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="7" fill="#ff8578"/></svg>')
    return "\n".join(parts)


for mobile, suffix in [(False, ""), (True, "-m")]:
    Path(f"art/cover{suffix}.svg").write_text(render(mobile), encoding="utf-8")


