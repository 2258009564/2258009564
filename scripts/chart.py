"""Rebuild self-contained responsive covers from the verified rating history."""
from base64 import b64encode
import json
from pathlib import Path

data = json.loads(Path("data/rating.json").read_text())
ratings = data["ratings"]



def render(mobile, suffix):
    width, height = (600, 884) if mobile else (1000, 724)
    base = b64encode(Path(f"data/base{suffix}.webp").read_bytes()).decode()
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 viewBox="0 0 {width} {height}" font-family="Arial,Helvetica,sans-serif" fill="white">
<title>alisa22580 · Codeforces peak {max(ratings)}, current {ratings[-1]}</title>
<style>@media (prefers-reduced-motion:no-preference){{polyline{{animation:trace 1.25s ease-out}}@keyframes trace{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}}}</style>
{Path(f'data/wind{suffix}.svgpart').read_text()}
<image class="hair" width="{width}" height="{height}" xlink:href="data:image/webp;base64,{base}"/>"""]



    def label(x, y, value, size, spacing=0):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="700" '
                     f'letter-spacing="{spacing}">{value}</text>')

    label(45 if mobile else 69, 535, max(ratings), 120 if mobile else 156, -8)
    x = 335 if mobile else 490
    label(x, 442 if mobile else 388, f"{ratings[-1]} current", 31 if mobile else 28)
    label(x, 488 if mobile else 568, f"{len(ratings)} rated contests", 23 if mobile else 20)
    label(x if mobile else 822, 535 if mobile else 568, data["date"], 22 if mobile else 20)
    left, right, floor, span = (56, 562, 700, 100) if mobile else (490, 940, 522, 104)
    low, high = min(ratings), max(ratings)
    points = [(left+i*(right-left)/max(1,len(ratings)-1),
               floor-span*(v-low)/max(1,high-low)) for i,v in enumerate(ratings)]
    coords = " ".join(f"{a:.1f},{b:.1f}" for a,b in points)
    a,b = points[ratings.index(high)]
    parts.append(f'<polyline points="{coords}" pathLength="1" stroke-dasharray="1 1" stroke="#ffffff" stroke-width="4" fill="none" stroke-linejoin="round"/>')
    parts.append(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="8" fill="#ff7351"/></svg>')
    return "\n".join(parts)


for mobile, suffix in [(False, ""), (True, "-m")]:
    Path(f"art/cover{suffix}.svg").write_text(render(mobile, suffix), encoding="utf-8")
