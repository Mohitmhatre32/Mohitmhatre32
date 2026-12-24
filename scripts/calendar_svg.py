"""Render the public GitHub calendar. Keep the previous SVG on incomplete responses."""
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.request import urlopen


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.counts = {}
        self.tooltip = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs:
            self.cells[attrs["id"]] = date.fromisoformat(attrs["data-date"])
        if tag == "tool-tip":
            self.tooltip = attrs.get("for")

    def handle_data(self, data):
        if self.tooltip in self.cells:
            match = re.match(r"(No|[0-9,]+) contributions? on ", data.strip())
            if match:
                count = match[1].replace(",", "")
                self.counts[self.cells[self.tooltip]] = 0 if count == "No" else int(count)

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tooltip = None


def render(html):
    calendar = Calendar()
    calendar.feed(html)
    end = max(calendar.cells.values())
    start = end - timedelta(days=364)
    days = [start + timedelta(days=i) for i in range(365)]
    if not calendar.counts.keys() >= set(days):
        raise ValueError("Incomplete GitHub contribution calendar")
    counts = [calendar.counts[d] for d in days]
    streak = longest = 0
    for count in counts:
        streak = streak + 1 if count else 0
        longest = max(longest, streak)
    colors = ["#212e4b", "#215664", "#258c91", "#44c7bb", "#88ffdf"]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="272" viewBox="0 0 1080 272" font-family="Arial, sans-serif" font-size="16" fill="#bfceeb">',
           f'<title>{sum(counts):,} contributions from {start} to {end}</title>',
           '<rect width="1080" height="272" rx="18" fill="#0b1227"/>']
    for x, value, label in [(32, sum(counts), "contributions"), (295, sum(c > 0 for c in counts), "active days"), (520, longest, "day" + ("s" if longest != 1 else "") + " in a row")]:
        svg.append(f'<text x="{x}" y="46"><tspan fill="#78f4dc" font-size="28" font-weight="bold">{value:,}</tspan>  {label}</text>')
    svg.append(f'<text x="1046" y="44" text-anchor="end">{start:%d %b %Y} – {end:%d %b %Y}</text>')
    offset = (start.weekday() + 1) % 7
    for i, (day, count) in enumerate(zip(days, counts)):
        week, weekday = divmod(i + offset, 7)
        x, y = 64 + week * 18.5, 92 + weekday * 18
        if day.day == 1 and week <= 51:
            svg.append(f'<text x="{x}" y="80">{day:%b}</text>')
        level = sum(count >= threshold for threshold in (1, 4, 8, 12))
        svg.append(f'<rect x="{x}" y="{y}" width="15" height="15" rx="3" fill="{colors[level]}"><title>{day} · {count}</title></rect>')
    for y, label in [(123, "Mon"), (159, "Wed"), (195, "Fri")]:
        svg.append(f'<text x="15" y="{y}">{label}</text>')
    for i, label in enumerate(["0", "1–3", "4–7", "8–11", "12+"]):
        x = 655 + 80 * i
        svg.append(f'<rect x="{x}" y="237" width="15" height="15" rx="3" fill="{colors[i]}"/><text x="{x+21}" y="250">{label}</text>')
    return "\n".join(svg + ["</svg>", ""])


if __name__ == "__main__":
    with urlopen("https://github.com/users/Mohitmhatre32/contributions", timeout=30) as response:
        chart = render(response.read().decode())
    Path("assets/contributions.svg").write_text(chart, encoding="utf-8", newline="\n")
