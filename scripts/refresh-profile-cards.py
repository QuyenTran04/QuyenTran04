#!/usr/bin/env python3
import json
import os
import sys
from collections import Counter
from html import escape
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen


ASSETS = Path(__file__).resolve().parents[1] / "assets"
API_URL = "https://api.github.com"


def github(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "quyentran04-profile-cards",
    }
    if token := os.environ.get("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(f"{API_URL}{path}", headers=headers), timeout=20) as response:
        return json.load(response)


def public_repositories(user):
    repositories = []
    page = 1
    while True:
        batch = github(f"/users/{user}/repos?type=owner&per_page=100&page={page}")
        repositories.extend(repo for repo in batch if not repo["private"])
        if len(batch) < 100:
            return repositories
        page += 1


def card(title, context, body):
    return f'''<svg id="still" xmlns="http://www.w3.org/2000/svg" width="350" height="222" viewBox="0 0 350 222" role="img" aria-labelledby="title">
  <title id="title">{escape(title)}. {escape(context)}.</title>
  <style>
    @keyframes reveal {{ from {{ transform:scaleX(0) }} to {{ transform:scaleX(1) }} }}
    @media (prefers-reduced-motion:no-preference) {{
      .bar {{ transform-origin:20px 0; animation:reveal 1.3s ease-out both }}
    }}
    #still:target * {{ animation:none }}
  </style>
  <rect x="0.5" y="0.5" width="349" height="221" rx="12" fill="#ffffff" stroke="#dce3f3"/>
  <g font-family="system-ui, 'Segoe UI', sans-serif" fill="#102c50">
    <text x="20" y="35" font-size="20" font-weight="700">{escape(title)}</text>
    <text x="20" y="57" fill="#52647f" font-size="13">{escape(context)}</text>
{body}
  </g>
</svg>
'''


def stats_card(repositories, followers):
    stars = sum(repo["stargazers_count"] for repo in repositories)
    metrics = [
        ("Repositories", len(repositories), "M-7 7V-6Q-7-8-5-8H6V8H-5Q-9 8-7 4H6M-3-4V0"),
        ("Stars received", stars, "M0-9 2.7-3 9-2 4.5 2.5 5.5 9 0 6-5.5 9-4.5 2.5-9-2-2.7-3Z"),
        ("Followers", followers, "M-4-4a4 4 0 1 0 8 0 4 4 0 1 0-8 0M-8 8Q-8 2 0 2T8 8"),
    ]
    rows = []
    for index, (label, value, icon) in enumerate(metrics):
        y = 96 + index * 46
        rows.append(f'''    <rect x="16" y="{y - 24}" width="318" height="39" rx="8" fill="#f3f8ff"/>
    <path transform="translate(37 {y - 5})" d="{icon}" fill="none" stroke="#2462be" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round"/>
    <text x="58" y="{y}" font-size="15">{label}</text>
    <text x="318" y="{y + 2}" text-anchor="end" fill="#1455c4" font-size="20" font-weight="700">{value:,}</text>''')
    return card("GitHub overview", "Public repositories and profile", "\n".join(rows))


def languages_card(language_bytes):
    total_bytes = language_bytes.total()
    if not total_bytes:
        return card("Top languages", "Code by bytes in public, non-fork repos",
                    '    <text x="20" y="102" font-size="14">No language data available.</text>')

    top_languages = sorted(language_bytes.items(), key=lambda item: (-item[1], item[0]))[:4]
    other_bytes = total_bytes - sum(size for _, size in top_languages)
    if other_bytes:
        top_languages.append(("Other", other_bytes))

    colors = ("#2365ce", "#179ba4", "#ff865d", "#7958b4", "#7688a0")
    rows = ['    <g class="bar">']
    start = 20
    for index, (_, size) in enumerate(top_languages):
        width = 310 * size / total_bytes
        rows.append(f'      <rect x="{start:.3f}" y="72" width="{width:.3f}" height="10" fill="{colors[index]}"/>')
        start += width
    rows.append('    </g>')
    for index, (language, size) in enumerate(top_languages):
        y = 106 + index * 24
        share = size / total_bytes
        rows.append(f'''    <circle cx="25" cy="{y - 5}" r="5" fill="{colors[index]}"/>
    <text x="40" y="{y}" font-size="14">{escape(language)}</text>
    <text x="330" y="{y}" text-anchor="end" font-size="14" font-weight="600">{share:.1%}</text>''')
    return card("Top languages", "Code by bytes in public, non-fork repos", "\n".join(rows))


def vietnamese(svg):
    labels = {
        "GitHub overview": "Tổng quan GitHub",
        "Public repositories and profile": "Dữ liệu công khai trên GitHub",
        "Repositories": "Kho mã nguồn",
        "Stars received": "Số sao nhận được",
        "Followers": "Người theo dõi",
        "Top languages": "Ngôn ngữ lập trình",
        "Code by bytes in public, non-fork repos": "Theo số byte trong kho công khai, trừ bản fork",
        "No language data available.": "Chưa có dữ liệu ngôn ngữ.",
        ">Other<": ">Khác<",
        "Full-stack developer": "Lập trình viên full-stack",
        "FULL-STACK DEVELOPER": "LẬP TRÌNH VIÊN FULL-STACK",
        "Video software · Desktop tools · APIs": "Dựng phim · Ứng dụng Windows · API",
    }
    for original, translated in labels.items():
        svg = svg.replace(original, translated)
    return svg


def write_variants():
    for name in ("header", "github-stats", "top-languages"):
        source = (ASSETS / f"{name}.svg").read_text(encoding="utf-8")
        (ASSETS / f"{name}.vi.svg").write_text(vietnamese(source), encoding="utf-8", newline="\n")


def main(username):
    user = quote(username, safe="")
    profile = github(f"/users/{user}")
    repositories = public_repositories(user)
    language_bytes = Counter()
    for repo in repositories:
        if not repo["fork"]:
            name = quote(repo["name"], safe="")
            language_bytes.update(github(f"/repos/{user}/{name}/languages"))

    stats = stats_card(repositories, profile["followers"])
    languages = languages_card(language_bytes)
    (ASSETS / "github-stats.svg").write_text(stats, encoding="utf-8", newline="\n")
    (ASSETS / "top-languages.svg").write_text(languages, encoding="utf-8", newline="\n")
    write_variants()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python scripts/refresh-profile-cards.py GITHUB_USERNAME")
    main(sys.argv[1])
