"""Rebuild self-contained responsive covers from the verified rating history."""
from base64 import b64encode
import json
from pathlib import Path

data = json.loads(Path("data/rating.json").read_text())
ratings = data["ratings"]



def breeze(mobile):
    """Loose ink strands anchored along the silhouette, in original avatar coordinates."""
    pose = "translate(281 -6) scale(.7587)" if mobile else "translate(557 -12) scale(1.00435)"
    strands = [
        ("#5565a3", 2.1, 4.7, "M82 212 Q22 262 54 302", "M82 212 Q11 260 33 296"),
        ("#383d72", 1.4, 5.3, "M106 233 Q49 272 77 307", "M106 233 Q48 266 57 305"),
        ("#6972ac", 2.4, 4.2, "M115 233 Q81 299 115 315", "M115 233 Q68 290 92 314"),
        ("#383768", 1.2, 6.1, "M137 55 Q67 99 29 90", "M137 55 Q72 91 34 68"),
        ("#50578a", 1.6, 5.7, "M124 80 Q71 146 24 138", "M124 80 Q60 142 21 117"),
        ("#6a639d", 1.5, 4.9, "M363 100 Q425 178 390 235", "M363 100 Q421 167 380 224"),
    ]
    paths = [f'<g transform="{pose}" fill="none" opacity=".72"><style>@media (prefers-reduced-motion:reduce){{.loose{{display:none}}}}</style>']
    for color, width, period, start, end in strands:
        paths.append(f'<path class="loose" d="{start}" stroke="{color}" stroke-width="{width}">'
                     f'<animate attributeName="d" dur="{period}s" repeatCount="indefinite" '
                     f'calcMode="spline" keyTimes="0;.5;1" keySplines=".42 0 .58 1;.42 0 .58 1" '
                     f'values="{start};{end};{start}"/></path>')
    return "".join(paths) + "</g>"


def render(mobile, suffix):
    width, height = (600, 884) if mobile else (1000, 724)
    base = b64encode(Path(f"data/base{suffix}.webp").read_bytes()).decode()
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
 viewBox="0 0 {width} {height}" font-family="Arial,Helvetica,sans-serif" fill="white">
<title>alisa22580 · Codeforces peak {max(ratings)}, current {ratings[-1]}</title>
<style>@media (prefers-reduced-motion:no-preference){{polyline{{animation:trace 1.25s ease-out}}@keyframes trace{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}}}</style>
<image width="{width}" height="{height}" xlink:href="data:image/webp;base64,{base}"/>"""]

    parts.append(breeze(mobile))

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
