"""Render assets/demo.gif from the real recorded run in tests/runs/roommate.md.
Dev-only tool (needs Pillow + ffmpeg); not needed to use the skill."""
import re, subprocess, sys, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 720, 960, 12
INTER = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
INTER_R = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
F = lambda p, s: ImageFont.truetype(p, s)
BG = (214, 188, 148); CREAM = (246, 238, 222); INK = (48, 36, 30); RED = (214, 80, 70)
SALMON = (226, 120, 96); GREEN = (96, 170, 110); MUTED = (120, 100, 90)

run = (ROOT / "tests/runs/roommate.md").read_text()
draft = (ROOT / "samples/roommate-dishes.md").read_text().split("**Draft:**", 1)[1].strip()
risky = re.search(r"^>\s*(.+)$", run, re.M).group(1).strip()
read_as = re.search(r"How they'll read it\n\n(.+?)\.", run, re.S).group(1).strip() + "."
def send(label):
    return re.search(rf"\*\*{label}\*\*\n>\s*(.+)", run).group(1).strip()
SENDS = [("FIRM", send("Firm"), RED), ("KIND", send("Kind"), GREEN), ("SHORT", send("Short"), (90, 120, 180))]

def card(d, x0, y0, x1, y1, fill=CREAM):
    d.rounded_rectangle([x0 + 5, y0 + 8, x1 + 5, y1 + 8], 18, fill=(160, 130, 95))
    d.rounded_rectangle([x0, y0, x1, y1], 18, fill=fill)

def wrap(d, text, font, width):
    out, line = [], ""
    for w in text.split():
        t = (line + " " + w).strip()
        if d.textlength(t, font=font) > width and line:
            out.append(line); line = w
        else:
            line = t
    out.append(line); return out

def frame(t):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    d.text((40, 34), "Second Thumb", font=F(INTER, 40), fill=INK)
    d.text((40, 86), "Your draft isn't the problem. How they'll read it is.", font=F(INTER_R, 21), fill=MUTED)
    # draft card
    card(d, 40, 140, W - 40, 420)
    d.text((66, 160), "YOUR DRAFT  ->  Jake (roommate)", font=F(INTER, 18), fill=MUTED)
    fb = F(INTER_R, 23); n = int(max(0, t) * 70)
    shown = draft[:n]; y = 198
    risk_start = draft.find(risky)
    for ln in wrap(d, shown, fb, W - 130):
        d.text((66, y), ln, font=fb, fill=INK); y += 33
    if t > 2.6:  # highlight riskiest line by redrawing it in red with underline
        y = 198; consumed = 0
        for ln in wrap(d, draft, fb, W - 130):
            start = draft.find(ln, consumed); end = start + len(ln); consumed = end
            a, b = max(start, risk_start), min(end, risk_start + len(risky))
            if a < b:
                pre = draft[start:a]; seg = draft[a:b]
                x = 66 + d.textlength(pre, font=fb)
                d.text((x, y), seg, font=fb, fill=RED)
                d.line([x, y + 30, x + d.textlength(seg, font=fb), y + 30], fill=RED, width=3)
            y += 33
        tag = "RISKIEST LINE  ·  SCREENSHOT RISK: HIGH"
        d.rounded_rectangle([60, 380, 70 + d.textlength(tag, font=F(INTER, 17)) + 20, 410], 8, fill=RED)
        d.text((76, 385), tag, font=F(INTER, 17), fill=CREAM)
    if t > 4.6:
        card(d, 40, 450, W - 40, 560, fill=(250, 244, 230))
        d.text((66, 466), "HOW JAKE WILL READ IT", font=F(INTER, 17), fill=MUTED)
        ls = wrap(d, read_as, F(SERIF, 19), W - 130)
        for i, ln in enumerate(ls[:2]):
            d.text((66, 494 + i * 28), ln, font=F(SERIF, 19), fill=INK)
    for i, (lab, txt, col) in enumerate(SENDS):
        ts = 6.8 + i * 1.3
        if t > ts:
            y0 = 590 + i * 118
            card(d, 40, y0, W - 40, y0 + 104)
            d.rounded_rectangle([60, y0 + 14, 60 + d.textlength(lab, font=F(INTER, 16)) + 20, y0 + 40], 7, fill=col)
            d.text((70, y0 + 17), lab, font=F(INTER, 16), fill=CREAM)
            ls = wrap(d, txt, F(INTER_R, 18), W - 130)
            for j, ln in enumerate(ls[:2]):
                d.text((66, y0 + 48 + j * 25), ln + ("…" if j == 1 and len(ls) > 2 else ""), font=F(INTER_R, 18), fill=INK)
    return img

def main():
    out = ROOT / "assets"; out.mkdir(exist_ok=True)
    frames_dir = Path("/tmp/st_gif"); frames_dir.mkdir(exist_ok=True)
    total = int(12.5 * FPS)
    for i in range(total):
        frame(i / FPS).save(frames_dir / f"{i:04d}.png")
    pal = frames_dir / "pal.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{frames_dir}/%04d.png",
                    "-vf", "palettegen=max_colors=128", str(pal)], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{frames_dir}/%04d.png", "-i", str(pal),
                    "-lavfi", "paletteuse=dither=bayer:bayer_scale=4", str(out / "demo.gif")], check=True)
    frame(12).save(out / "demo-final-frame.png")
    print("wrote", out / "demo.gif")

if __name__ == "__main__":
    main()
