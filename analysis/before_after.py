"""Regenerate assets/before-after.png by running the tool on its own synthetic input.

    python analysis/before_after.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

BG, PANEL, FG, DIM = (22, 24, 29), (13, 17, 23), (201, 209, 217), (125, 133, 144)
RED, GREEN, AMBER = (255, 123, 114), (126, 231, 135), (240, 190, 90)
W, M, PW = 1600, 20, 770  # image width, margin, panel width


def font(size, mono=True, extra=None):
    names = extra or (["consola.ttf", "DejaVuSansMono.ttf", "LiberationMono-Regular.ttf", "Menlo.ttc"] if mono
             else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf", "Helvetica.ttc"])
    for n in names:
        try:
            return ImageFont.truetype(n, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _fit(t, f, w):
    """Hard-wrap one line to pixel width w; continuation lines are indented."""
    out = []
    while f.getlength(t) > w and len(t) > 4:
        k = len(t)
        while k > 1 and f.getlength(t[:k]) > w:
            k -= 1
        cut = t.rfind(" ", 0, k)
        k = cut if cut > k // 2 else k
        out.append(t[:k])
        t = "  " + t[k:].lstrip()
    return out + [t]


def term(lines, size=14, title="terminal", width=PW, min_h=0):
    """Render text lines (str or (str, color)) as a terminal-style panel image."""
    f, lh = font(size), int(size * 1.45)
    kf = font(size, False, ["malgun.ttf", "NanumGothic.ttf", "NotoSansCJK-Regular.ttc"])  # Hangul fallback
    rows = []
    for ln in lines:
        t, c = (ln, FG) if isinstance(ln, str) else ln
        ff = kf if any(ord(ch) > 127 for ch in t) else f
        rows += [(x, c, ff) for x in _fit(t, ff, width - 24)]
    h = max(34 + len(rows) * lh + 18, min_h)
    im = Image.new("RGB", (width, h), PANEL)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, width, 26], fill=(33, 38, 45))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([10 + i * 18, 8, 20 + i * 18, 18], fill=c)
    d.text((80, 5), title, font=font(13, False), fill=DIM)
    y = 34
    for t, c, ff in rows:
        d.text((12, y), t, font=ff, fill=c)
        y += lh
    return im


def _wrap(text, f, w):
    out, cur = [], ""
    for word in text.split():
        if f.getlength((cur + " " + word).strip()) > w:
            out.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    return out + [cur]


def compose(before, after, cap_b, cap_a, out):
    """Two labelled panels on a dark background, one caption under each, 1600 px wide."""
    panels = []
    for im in (before, after):
        if im.width != PW:
            im = im.resize((PW, round(im.height * PW / im.width)), Image.LANCZOS)
        panels.append(im)
    ph = max(p.height for p in panels)
    cf, lf = font(17, False), font(26, False)
    caps = [_wrap(c, cf, PW) for c in (cap_b, cap_a)]
    H = M + 44 + ph + 14 + 24 * max(len(c) for c in caps) + M
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    for i, (p, label, col, cap) in enumerate(zip(panels, ("Before", "After"), (RED, GREEN), caps)):
        x = M + i * (PW + M)
        d.text((x, M), label, font=lf, fill=col)
        img.paste(p, (x, M + 44))
        for j, ln in enumerate(cap):
            d.text((x, M + 44 + ph + 14 + j * 24), ln, font=cf, fill=(170, 177, 187))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    img.save(out)
    print("wrote", out, img.size)


import pathlib, socket, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT, DELAY = 9877, 2  # the stand-in app opens its port 2 s after launch, like a slow GUI app
FAKE = str(ROOT / "tests" / "fake_app.py")


def can_connect():
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def guess_sleep(seconds):
    """What a script does without the launcher: start the app, sleep a fixed time, then try the port."""
    p = subprocess.Popen([sys.executable, FAKE, str(PORT), str(DELAY)])
    t = time.perf_counter()
    time.sleep(seconds)
    ok, waited = can_connect(), time.perf_counter() - t
    p.kill(); p.wait()
    time.sleep(0.5)
    return ok, waited


before = [("simulated startup: the stand-in app opens its port 2 s after launch", DIM)]
for s in (1, 15):
    ok, waited = guess_sleep(s)
    before += [(f"$ start app; sleep {s}; connect", DIM),
               (f"connected after {waited:.2f}s" if ok else "ConnectionRefusedError: app not ready yet", GREEN if ok else RED)]
before += [("", FG), ("Too short and it fails; long enough and it wastes", AMBER), ("13 s on every run. Nothing closes the app afterwards.", AMBER)]

cfg = pathlib.Path(tempfile.mkdtemp()) / "demo.toml"
cfg.write_text(f'[apps.demo]\nexe = "python"\nargs = ["{FAKE.replace(chr(92), "/")}", "{{port}}", "{DELAY}"]\nport = {PORT}\nminimize = false\n')
after = [("simulated startup: the same stand-in app, 2 s port delay", DIM)]
for cmd in ("start", "status", "stop"):
    t = time.perf_counter()
    r = subprocess.run([sys.executable, str(ROOT / "mcp_app_launcher.py"), cmd, "demo", "--config", str(cfg)] if cmd != "status"
                       else [sys.executable, str(ROOT / "mcp_app_launcher.py"), cmd, "--config", str(cfg)],
                       capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    after += [(f"$ mcp-app-launcher {cmd}{'' if cmd == 'status' else ' demo'}", DIM)] + [(l, GREEN) for l in (r.stdout + r.stderr).strip().splitlines()]
    if cmd == "start":
        after.append((f"(command took {time.perf_counter() - t:.2f}s)", DIM))
    after.append(("", FG))

h = 34 + 15 * 21
compose(term(before, 14, "fixed sleep", min_h=h), term(after[:-1], 14, "mcp-app-launcher", min_h=h),
        "A script that guesses with a fixed sleep (real timings against a stand-in app that needs 2 s).",
        "Real output of mcp_app_launcher.py start, status and stop on the same stand-in app: ready as soon as the port opens, closed when done.",
        str(ROOT / "assets" / "before-after.png"))
