import math
import os
import random
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter

WIDTH, HEIGHT = 1000, 560
FRAMES = 36
DURATION = 75
BG = (4, 10, 20)
CYAN = (0, 235, 255)
VIOLET = (143, 85, 255)
MINT = (75, 255, 190)
DIM = (20, 65, 83)

def font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationMono-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def fetch_repositories(username):
    token = os.getenv("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"https://api.github.com/users/{username}/repos"
    response = requests.get(
        url, headers=headers,
        params={"per_page": 100, "sort": "updated", "direction": "desc", "type": "owner"},
        timeout=30,
    )
    response.raise_for_status()
    repos = [r for r in response.json() if not r.get("fork")]
    repos.sort(key=lambda r: (r.get("stargazers_count", 0), r.get("updated_at", "")), reverse=True)
    return repos[:10]

def glow_circle(layer, xy, radius, color, blur=14):
    glow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    x, y = xy
    gd.ellipse((x-radius, y-radius, x+radius, y+radius), fill=(*color, 110))
    glow = glow.filter(ImageFilter.GaussianBlur(blur))
    layer.alpha_composite(glow)

def main():
    username = os.getenv("GITHUB_USERNAME", "").strip()
    if not username:
        raise SystemExit("Set GITHUB_USERNAME in the workflow environment.")
    repos = fetch_repositories(username)

    # Fixed, balanced board positions; repository labels are live API data.
    positions = [
        (170, 160), (390, 115), (625, 145), (830, 175),
        (250, 330), (500, 300), (755, 345),
        (155, 465), (450, 465), (825, 470),
    ]
    labels = [r["name"] for r in repos]
    while len(labels) < 6:
        labels.append(["NEW_EXPERIMENT", "SIDE_PROJECT", "IDEA_LAB",
                       "BUILD_001", "RESEARCH_NODE", "SANDBOX"][len(labels) % 6])
    labels = labels[:10]
    nodes = positions[:len(labels)]

    # Circuit routes connect each project to its neighbours and the central processor.
    center = (500, 205)
    routes = []
    for i, (x, y) in enumerate(nodes):
        bend_x = (x + center[0]) // 2
        routes.append([(x, y), (bend_x, y), (bend_x, center[1]), center])
        if i + 1 < len(nodes):
            nx, ny = nodes[i + 1]
            mid_y = (y + ny) // 2
            routes.append([(x, y), (x, mid_y), (nx, mid_y), (nx, ny)])

    def route_point(route, t):
        lengths = []
        total = 0
        for a, b in zip(route, route[1:]):
            length = math.dist(a, b)
            lengths.append(length)
            total += length
        target = (t % 1.0) * total
        for (a, b), length in zip(zip(route, route[1:]), lengths):
            if target <= length:
                ratio = target / max(length, 1)
                return (a[0] + (b[0]-a[0])*ratio, a[1] + (b[1]-a[1])*ratio)
            target -= length
        return route[-1]

    frames = []
    title_font = font(25, True)
    label_font = font(13, True)
    small_font = font(11)
    for frame_no in range(FRAMES):
        img = Image.new("RGBA", (WIDTH, HEIGHT), (*BG, 255))
        d = ImageDraw.Draw(img)

        # Fine PCB grid.
        for x in range(25, WIDTH, 25):
            d.line((x, 0, x, HEIGHT), fill=(8, 23, 36, 255), width=1)
        for y in range(25, HEIGHT, 25):
            d.line((0, y, WIDTH, y), fill=(8, 23, 36, 255), width=1)

        d.text((42, 28), "SHANID // LIVING CIRCUIT", font=title_font, fill=CYAN)
        d.text((44, 64), "REPOSITORY NETWORK  •  LIVE PROJECT MAP", font=small_font, fill=(120, 165, 185))
        d.text((WIDTH-265, 34), f"NODES: {len(repos):02d}  /  SIGNAL: ACTIVE", font=small_font, fill=MINT)

        # Board perimeter and subtle corner details.
        d.rounded_rectangle((22, 18, WIDTH-22, HEIGHT-18), radius=18,
                           outline=(18, 75, 92, 255), width=2)

        # Trace paths.
        for route in routes:
            d.line(route, fill=(12, 75, 91, 255), width=4, joint="curve")
            d.line(route, fill=(20, 120, 140, 150), width=1, joint="curve")

        # Central processor.
        cx, cy = center
        glow_circle(img, center, 42, VIOLET, 22)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((cx-66, cy-39, cx+66, cy+39), radius=10,
                            fill=(10, 23, 43, 255), outline=VIOLET, width=2)
        d.text((cx-47, cy-15), "CORE.exe", font=label_font, fill=(230, 225, 255))
        d.text((cx-39, cy+7), "SHANID", font=small_font, fill=CYAN)

        # Moving signal packets on traces.
        for idx, route in enumerate(routes):
            t = (frame_no / FRAMES + idx * 0.137) % 1.0
            px, py = route_point(route, t)
            glow_circle(img, (px, py), 8, CYAN if idx % 2 == 0 else VIOLET, 10)
            d = ImageDraw.Draw(img)
            col = CYAN if idx % 2 == 0 else VIOLET
            d.ellipse((px-3, py-3, px+3, py+3), fill=(*col, 255))

        # Repository chips.
        for i, ((x, y), name) in enumerate(zip(nodes, labels)):
            color = CYAN if i % 2 == 0 else MINT
            pulse = 1 + 0.12 * math.sin((frame_no / FRAMES * math.tau) + i)
            radius = int(15 * pulse)
            glow_circle(img, (x, y), radius+4, color, 13)
            d = ImageDraw.Draw(img)
            d.ellipse((x-radius, y-radius, x+radius, y+radius),
                      fill=(7, 27, 43, 255), outline=color, width=2)
            d.ellipse((x-4, y-4, x+4, y+4), fill=(*color, 255))
            label = name[:19] + ("…" if len(name) > 19 else "")
            box = d.textbbox((0, 0), label, font=label_font)
            tw = box[2] - box[0]
            tx = max(35, min(WIDTH-35-tw, x - tw//2))
            ty = y + 23 if y < HEIGHT-100 else y - 43
            d.rounded_rectangle((tx-7, ty-4, tx+tw+7, ty+20), radius=5,
                                fill=(5, 15, 28, 235), outline=(20, 75, 92, 255))
            d.text((tx, ty), label, font=label_font, fill=(205, 230, 240))

        # Animated scan line.
        scan_y = 100 + ((frame_no * 11) % 390)
        d.line((42, scan_y, WIDTH-42, scan_y), fill=(0, 210, 255, 38), width=1)

        d.text((44, HEIGHT-48), "ELECTRICAL ENGINEERING  ×  SOFTWARE  ×  EXPERIMENTATION",
               font=small_font, fill=(100, 145, 165))
        d.text((WIDTH-160, HEIGHT-48), "SYSTEM ONLINE", font=small_font, fill=MINT)

        frames.append(img.convert("P", palette=Image.Palette.ADAPTIVE, colors=128))

    os.makedirs("dist", exist_ok=True)
    frames[0].save(
        "dist/living-circuit.gif",
        save_all=True, append_images=frames[1:],
        duration=DURATION, loop=0, optimize=True, disposal=2,
    )
    print(f"Generated circuit animation for {username} with {len(repos)} repositories.")

if __name__ == "__main__":
    main()
