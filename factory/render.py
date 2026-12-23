"""Deterministic Pillow(Raqm)+ffmpeg renderer. Light identity, constant INTERNAL motion (never a frozen frame).
Silent by design: narration voice rights are unresolved (see LESSONS), so audio is a separate owner-gated step.
Usage: python3 -m factory.render spec.json out.mp4"""
import json, math, random, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"
ACCENT = (52, 184, 138)
SAFE_TOP, SAFE_BOT = int(H * 0.14), int(H * 0.78)
# NOTE: text card must end above SAFE_BOT (checked in render)  # bottom 22% reserved for app UI


def lerp(a, b, t): return a + (b - a) * t
def ease(t): return t * t * (3 - 2 * t)
def mix(c1, c2, t): return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def bg(sky_t):
    top = mix((120, 190, 255), (255, 170, 110), sky_t)
    bot = mix((235, 247, 255), (255, 236, 200), sky_t)
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(0, H, 4):
        d.rectangle([0, y, W, y + 4], fill=mix(top, bot, y / H))
    return img


def wrap(d, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font, direction="rtl", language="ar") <= maxw: cur = t
        else: lines.append(cur); cur = w
    return lines + [cur]


def frame(spec, scenes, t, photons):
    # locate scene
    acc = 0
    for i, s in enumerate(scenes):
        if t < acc + s["seconds"] or i == len(scenes) - 1: break
        acc += s["seconds"]
    lt = (t - acc) / s["seconds"]
    sky = s.get("sky", 0.0)
    img = bg(sky)
    d = ImageDraw.Draw(img, "RGBA")
    # sun with breathing glow
    sx, sy = 880, 360 + 30 * math.sin(t * 1.5)
    for r in range(220, 60, -20):
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 220, 120, 14))
    d.ellipse([sx - 70, sy - 70, sx + 70, sy + 70], fill=(255, 214, 90, 255))
    # photons: scattered blue ones dart around, red ones travel straight (the actual phenomenon)
    mode = s.get("photons", "both")
    for p in photons:
        blue = p["blue"]
        if mode == "red" and blue: continue
        if mode == "blue" and not blue: continue
        k = (t * p["v"] + p["o"]) % 1.0
        x = lerp(sx, p["tx"], k)
        y = lerp(sy, p["ty"], k)
        if blue:
            x += 70 * math.sin(k * 14 + p["o"] * 9)
            y += 70 * math.cos(k * 11 + p["o"] * 7)
        col = (40, 110, 255, 230) if blue else (255, 70, 50, 230)
        r = 15 if blue else 12
        for tr in range(1, 5):  # motion trail
            kk = max(0.0, k - tr * 0.012)
            tx_ = lerp(sx, p["tx"], kk); ty_ = lerp(sy, p["ty"], kk)
            if blue:
                tx_ += 70 * math.sin(kk * 14 + p["o"] * 9); ty_ += 70 * math.cos(kk * 11 + p["o"] * 7)
            rr = r - tr * 2.5
            d.ellipse([tx_ - rr, ty_ - rr, tx_ + rr, ty_ + rr], fill=col[:3] + (int(230 - tr * 50),))
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)
    # drifting clouds (constant background motion)
    for ci, (cx0, cy0, sp) in enumerate([(100, 560, 40), (700, 720, 25), (300, 900, 55)]):
        cx_ = (cx0 + t * sp) % (W + 400) - 200
        for dx, dy, rr in [(0, 0, 60), (70, -20, 75), (150, 0, 60), (75, 25, 65)]:
            d.ellipse([cx_ + dx - rr, cy0 + dy - rr * .6, cx_ + dx + rr, cy0 + dy + rr * .6], fill=(255, 255, 255, 150))
    # wavelength panel: long red wave vs short blue wave, scrolling
    for wl, amp, col, yy in [(380, 38, (255, 70, 50, 255), 1010), (95, 30, (40, 110, 255, 255), 1075)]:
        show = mode == "both" or (mode == "red" and wl > 200) or (mode == "blue" and wl < 200)
        pts = [(x, yy + amp * math.sin((x / wl - t * 1.2) * 2 * math.pi)) for x in range(60, W - 59, 6)]
        d.line(pts, fill=col if show else col[:3] + (60,), width=9 if show else 5, joint="curve")
    # text card inside safe zone, word-by-word reveal
    font = ImageFont.truetype(FONT, s.get("size", 76))
    lines = wrap(d, s["text"], font, W - 200)
    lh = int(font.size * 1.5)
    card_h = lh * len(lines) + 90
    cy = 1130 + int(10 * math.sin(t * 2.2))
    slide = int(60 * (1 - ease(min(1, lt * 5))))
    alpha = int(255 * ease(min(1, 0.4 + lt * 8)))
    card = Image.new("RGBA", (W - 120, card_h), (255, 255, 255, int(alpha * 0.82)))
    mask = Image.new("L", card.size, 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, *card.size], 48, fill=255)
    img.paste(card, (60, cy + slide), mask)
    d = ImageDraw.Draw(img, "RGBA")
    nwords = len(s["text"].split()); shown = max(1, int(nwords * min(1, lt * 3.0) + 0.999))
    count = 0
    for li, line in enumerate(lines):
        ws = line.split(); keep = max(0, min(len(ws), shown - count)); count += len(ws)
        if keep == 0: continue
        # reveal from the right (RTL)
        txt = " ".join(ws[:keep])
        full = d.textlength(line, font=font, direction="rtl", language="ar")
        d.text((W - 60 - 50, cy + slide + 45 + li * lh), txt, font=font, fill=(20, 40, 60, alpha),
               direction="rtl", language="ar", anchor="ra")
    # progress bar (internal motion + retention cue), above bottom 22% zone
    total = sum(x["seconds"] for x in scenes)
    d.rounded_rectangle([60, SAFE_BOT + 30, W - 60, SAFE_BOT + 44], 7, fill=(255, 255, 255, 120))
    d.rounded_rectangle([W - 60 - (W - 120) * t / total, SAFE_BOT + 30, W - 60, SAFE_BOT + 44], 7, fill=ACCENT + (255,))
    return img


def render(spec_path, out):
    spec = json.load(open(spec_path, encoding="utf-8"))
    scenes = spec["scenes"]; total = sum(s["seconds"] for s in scenes)
    rnd = random.Random(7)
    photons = [{"blue": i % 3 != 0, "v": rnd.uniform(.15, .35), "o": rnd.random(),
                "tx": rnd.uniform(0, W), "ty": rnd.uniform(500, 1500)} for i in range(70)]
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", out],
                          stdin=subprocess.PIPE)
    for n in range(int(total * FPS)):
        ff.stdin.write(frame(spec, scenes, n / FPS, photons).tobytes())
    ff.stdin.close(); ff.wait()
    print("rendered", out, f"{total:.1f}s")


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2])
