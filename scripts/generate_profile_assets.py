#!/usr/bin/env python3
"""Generate self-hosted GitHub profile visuals: language stats SVG and walkthrough GIF."""
import json
import os
import urllib.request
from collections import Counter
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OWNER = "Ansh339412"
PROFILE_REPO = "Ansh339412"
OUT = Path("dist")
OUT.mkdir(exist_ok=True)

def api(url):
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "profile-assets-generator",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

def language_totals():
    totals = Counter()
    for page in range(1, 4):
        repos = api(f"https://api.github.com/users/{OWNER}/repos?type=owner&per_page=100&page={page}&sort=updated")
        if not repos:
            break
        for repo in repos:
            if repo.get("fork") or repo.get("archived") or repo.get("private"):
                continue
            if repo.get("name") == PROFILE_REPO:
                continue
            try:
                data = api(repo["languages_url"])
                totals.update(data)
            except Exception as exc:
                print(f"Skipping language data for {repo['name']}: {exc}")
        if len(repos) < 100:
            break
    return totals

def make_language_svg(totals):
    palette = ["#B89B72", "#8EAA9A", "#C78B68", "#9C8BB5", "#7195A8", "#B7A6A0"]
    total = sum(totals.values())
    ranked = totals.most_common(6)
    if not ranked or total == 0:
        ranked = [("No public language data", 1)]
        total = 1
    rows = []
    y = 104
    for i, (name, value) in enumerate(ranked):
        pct = value / total * 100
        width = max(2, 500 * pct / 100)
        color = palette[i % len(palette)]
        rows.append(f'<text x="42" y="{y}" fill="#E8E1D6" font-size="15" font-family="Arial">{name}</text>')
        rows.append(f'<text x="558" y="{y}" fill="#B9B1A5" font-size="14" text-anchor="end" font-family="Arial">{pct:.1f}%</text>')
        rows.append(f'<rect x="42" y="{y+13}" width="516" height="8" rx="4" fill="#292B2A"/>')
        rows.append(f'<rect x="42" y="{y+13}" width="{width:.1f}" height="8" rx="4" fill="{color}"/>')
        y += 58
    height = max(170, y + 5)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="600" height="{height}" viewBox="0 0 600 {height}">
<rect width="600" height="{height}" rx="18" fill="#171918"/>
<text x="42" y="42" fill="#B89B72" font-size="12" letter-spacing="2.5" font-family="Arial">CODE DISTRIBUTION</text>
<text x="42" y="70" fill="#F2EEE7" font-size="20" font-family="Arial" font-weight="bold">Most used languages</text>
{''.join(rows)}
<text x="42" y="{height-12}" fill="#777D77" font-size="10" font-family="Arial">Calculated from public, non-fork repositories · refreshed by GitHub Actions</text>
</svg>'''
    (OUT / "languages.svg").write_text(svg, encoding="utf-8")

def font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def make_walkthrough():
    W, H = 960, 340
    frames = []
    scenes = [
        ("01 / THINK", "Start with a real problem.", "Understand the people, context and friction.", "DISCOVER"),
        ("02 / DESIGN", "Shape the experience.", "Map the flow. Make every screen purposeful.", "STRUCTURE"),
        ("03 / BUILD", "Turn ideas into software.", "Create components, connect data and iterate.", "ENGINEER"),
        ("04 / REFINE", "Test. Learn. Improve.", "Debug the details and make the product clearer.", "DELIVER"),
    ]
    for scene_i, (eyebrow, headline, sub, tag) in enumerate(scenes):
        for step in range(12):
            im = Image.new("RGB", (W, H))
            px = im.load()
            for yy in range(H):
                for xx in range(W):
                    glow = max(0, 1 - (((xx - (720 + scene_i * 25)) / 560) ** 2 + ((yy - 90) / 300) ** 2) ** 0.5)
                    px[xx, yy] = (int(20 + 15 * glow), int(23 + 18 * glow), int(22 + 14 * glow))
            d = ImageDraw.Draw(im)
            d.rounded_rectangle((24, 22, W-24, H-22), radius=20, outline=(65, 70, 64), width=1)
            d.text((58, 55), "BUILD LOG     /     ANSHPREET SINGH", font=font(13, True), fill=(142, 170, 154))
            d.text((58, 111), eyebrow, font=font(14, True), fill=(184, 155, 114))
            d.text((58, 145), headline, font=font(29, True), fill=(242, 238, 231))
            d.text((58, 192), sub, font=font(15), fill=(176, 179, 170))
            d.rounded_rectangle((58, 250, 900, 258), radius=4, fill=(49, 54, 49))
            progress = (scene_i + (step + 1) / 12) / 4
            d.rounded_rectangle((58, 250, 58 + int(842 * progress), 258), radius=4, fill=(184, 155, 114))
            d.text((58, 278), "A CONTINUOUS CYCLE OF LEARNING & MAKING", font=font(10, True), fill=(125, 132, 124))
            d.text((850, 278), tag, font=font(10, True), fill=(142, 170, 154), anchor="ra")
            # Small moving focus marker gives the sequence a subtle sense of motion.
            marker_x = 720 + int(100 * step / 11)
            d.ellipse((marker_x-5, 65, marker_x+5, 75), fill=(199, 139, 104))
            frames.append(im)
    frames[0].save(OUT / "profile-walkthrough.gif", save_all=True, append_images=frames[1:], duration=95, loop=0, optimize=True)

totals = language_totals()
make_language_svg(totals)
make_walkthrough()
print("Generated languages.svg and profile-walkthrough.gif")
print("Language totals:", dict(totals))
