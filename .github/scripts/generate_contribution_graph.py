import json
import os
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen


LOGIN = "Mohitmhatre32"
QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
            weekday
          }
        }
      }
    }
  }
}
"""


def fetch_calendar(token):
    now = datetime.now(timezone.utc)
    variables = {
        "login": LOGIN,
        "from": (now - timedelta(days=365)).isoformat(timespec="seconds"),
        "to": now.isoformat(timespec="seconds"),
    }
    request = Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {result['errors']}")
    user = result.get("data", {}).get("user")
    if user is None:
        raise RuntimeError(f"GitHub user {LOGIN} was not found")
    return user["contributionsCollection"]["contributionCalendar"]


def cell_color(count):
    if count == 0:
        return "#161b22"
    if count < 4:
        return "#0e4429"
    if count < 7:
        return "#006d32"
    if count < 10:
        return "#26a641"
    return "#39d353"


def render_svg(calendar):
    weeks = calendar["weeks"]
    cell = 11
    gap = 3
    step = cell + gap
    left = 38
    top = 29
    width = left + len(weeks) * step + 8
    height = top + 7 * step + 18
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title description">',
        "<title id=\"title\">GitHub contributions for the past year</title>",
        f'<desc id="description">{calendar["totalContributions"]} contributions in the past year.</desc>',
        '<rect width="100%" height="100%" rx="8" fill="#0d1117"/>',
        '<g fill="#c9d1d9" font-family="system-ui, sans-serif" font-size="10">',
    ]

    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(f'<text x="0" y="{top + row * step + 9}">{label}</text>')

    previous_month = None
    for week_index, week in enumerate(weeks):
        x = left + week_index * step
        for day in week["contributionDays"]:
            date = datetime.strptime(day["date"], "%Y-%m-%d").date()
            if date.month != previous_month:
                parts.append(
                    f'<text x="{x}" y="15">{date.strftime("%b")}</text>'
                )
                previous_month = date.month
            y = top + day["weekday"] * step
            count = day["contributionCount"]
            label = escape(
                f"{count} contributions on {date.strftime('%b')} {date.day}, {date.year}"
            )
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" fill="{cell_color(count)}"><title>{label}</title></rect>'
            )

    parts.append("</g>")
    parts.append(
        f'<text x="{left}" y="{height - 3}" fill="#8b949e" font-family="system-ui, sans-serif" font-size="10">{calendar["totalContributions"]} contributions in the past year</text>'
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("Set GH_TOKEN or GITHUB_TOKEN to fetch contribution data")
    calendar = fetch_calendar(token)
    output = Path(__file__).resolve().parents[2] / "assets" / "contribution-graph.svg"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_svg(calendar), encoding="utf-8")
    print(f"Wrote {output.relative_to(output.parents[1])}")


if __name__ == "__main__":
    main()
