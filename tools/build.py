"""Draws the animated SVG pictures on the profile page, in the style of the aulama.org home page's anime scenes.

    uv run --with fonttools --with brotli python tools/build.py <folder with fonts, icons and scenes> [en]

With "en" it draws the English pictures from profile.en.json, named *-en.svg, for README.en.md.

The folder holds aulama-fredoka.ttf and resource-han-rounded-hk-heavy.ttf (both SIL OFL), the product icons named in
profile.json, and scenes/*.webp (the home page's scene pictures, cropped). Every picture carries its own fonts and
images, so nothing is fetched when the page is shown. The product cards in assets/demos are recorded separately.
"""
import base64, html, io, json, math, os, random, subprocess, sys, tempfile
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.abspath(sys.argv[1])
OUT = os.path.join(ROOT, "assets")
LOCALE = sys.argv[2] if len(sys.argv) > 2 else "zh"
DATA = json.load(open(os.path.join(ROOT, "tools", "profile.json" if LOCALE == "zh" else "profile.%s.json" % LOCALE), encoding="utf-8"))
COLON = "：" if LOCALE == "zh" else ": "
os.makedirs(OUT, exist_ok=True)

# ---- fonts: a weight of Fredoka for Latin text, Resource Han Rounded for Chinese

fredoka = instancer.instantiateVariableFont(TTFont(os.path.join(SRC, "aulama-fredoka.ttf"), recalcTimestamp=False), {"wght": 600})
han = TTFont(os.path.join(SRC, "resource-han-rounded-hk-heavy.ttf"), recalcTimestamp=False)
FONTS = [("F", fredoka), ("H", han)]
CMAPS = {name: font.getBestCmap() for name, font in FONTS}

def advance(ch, size):
    for name, font in FONTS:
        glyph = CMAPS[name].get(ord(ch))
        if glyph:
            return font["hmtx"][glyph][0] / font["head"].unitsPerEm * size
    return size * (1 if ord(ch) > 0x2e80 else 0.55)

def width(text, size, spacing=0):
    return sum(advance(c, size) for c in text) + spacing * size * max(0, len(text) - 1)

def font_faces(used):
    """@font-face rules holding only the characters this picture shows."""
    rules = []
    for name, font in FONTS:
        chars = {c for c in used if ord(c) in CMAPS[name]} | {" "}
        if name == "H":
            chars = {c for c in chars if ord(c) > 0x2000 or c in "·"} | {" "}
        options = subset.Options(); options.flavor = "woff2"; options.layout_features = ["kern", "palt"]; options.name_IDs = [1, 2]
        options.notdef_outline = False; options.hinting = False
        buffer = io.BytesIO(); font.save(buffer); buffer.seek(0); copy = TTFont(buffer, recalcTimestamp=False)
        sub = subset.Subsetter(options); sub.populate(text="".join(sorted(chars))); sub.subset(copy)
        out = io.BytesIO(); copy.flavor = "woff2"; copy.save(out)
        rules.append("@font-face{font-family:%s;src:url(data:font/woff2;base64,%s) format('woff2')}" % (name, base64.b64encode(out.getvalue()).decode()))
    return "".join(rules)

# ---- pictures

CACHE = {}
def icon(name, size=176):
    key = (name, size)
    if key in CACHE: return CACHE[key]
    path = os.path.join(SRC, name)
    if name.endswith(".svg"):
        uri = "data:image/svg+xml;base64," + base64.b64encode(open(path, "rb").read()).decode()
    else:
        with tempfile.TemporaryDirectory() as room:
            small = os.path.join(room, "i.png")
            subprocess.run(["sips", "-Z", str(size), path, "--out", small], check=True, capture_output=True)
            uri = "data:image/png;base64," + base64.b64encode(open(small, "rb").read()).decode()
    CACHE[key] = uri
    return uri

def scene(name):
    """One of the home page's scenes, already cropped and compressed (src/scenes)."""
    return "data:image/webp;base64," + base64.b64encode(open(os.path.join(SRC, "scenes", name + ".webp"), "rb").read()).decode()

def esc(text): return html.escape(text, quote=True)

NAVY = "#1f2d55"
COMMON = """
.f{font-family:F,H,"PingFang HK","Microsoft JhengHei",sans-serif;font-weight:600}
.h{font-family:H,F,"PingFang HK","Microsoft JhengHei",sans-serif}
.s{font-family:-apple-system,"PingFang HK","PingFang TC","Microsoft JhengHei UI","Microsoft JhengHei","Noto Sans CJK TC",sans-serif}
@keyframes spin{to{transform:rotate(360deg)}}
@keyframes twinkle{0%,100%{opacity:.15;transform:scale(.6)}50%{opacity:1;transform:scale(1)}}
@keyframes fall{from{transform:translateY(var(--from))}to{transform:translateY(var(--to))}}
@keyframes sway{from{transform:translateX(-18px)}to{transform:translateX(18px)}}
@keyframes kb{from{transform:scale(1)}to{transform:scale(1.07) translate(-1.2%,-1%)}}
.kb{transform-box:fill-box;transform-origin:center;animation:kb 26s ease-in-out infinite alternate}
.spin{transform-box:fill-box;transform-origin:center;animation:spin 7s linear infinite}
.tw{transform-box:fill-box;transform-origin:center;animation:twinkle 4s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""

def document(name, w, h, body, style, text, label):
    if LOCALE != "zh": name = name.replace(".svg", "-%s.svg" % LOCALE)
    css = font_faces(text) + COMMON + style
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">'
           '<style>%s</style>%s</svg>') % (w, h, w, h, esc(label), css, body)
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(svg)
    print("%-26s %6.1f KB" % (name, len(svg.encode()) / 1024))

# Shared shapes for the timeline.
PETAL = '<path id="petal" d="M0,10 C-4.5,7 -6.6,1 -5.6,-4.4 C-5,-7.6 -3.4,-9.6 -1.6,-10 L0,-7.6 L1.6,-10 C3.4,-9.6 5,-7.6 5.6,-4.4 C6.6,1 4.5,7 0,10 Z" fill="url(#petalfill)"/>'
PETAL_FILL = '<radialGradient id="petalfill" cx=".5" cy=".85" r=".8"><stop offset="0" stop-color="#fff6fa"/><stop offset=".55" stop-color="#ffc3dc"/><stop offset="1" stop-color="#ff8fbd"/></radialGradient>'
BLOSSOM = ('<g id="blossom">' + "".join('<use href="#petal" xlink:href="#petal" transform="rotate(%d) translate(0,-9) rotate(180)"/>' % (k * 72) for k in range(5)) +
           '<circle r="3.2" fill="#ffe08a"/></g>')

SPARK = '<path id="spark" d="M0,-12 C1,-3 3,-1 12,0 C3,1 1,3 0,12 C-1,3 -3,1 -12,0 C-3,-1 -1,-3 0,-12 Z" fill="#fff"/>'

def petals(rng, count, w, h, scale=(0.8, 1.6), opacity=0.92):
    """Petals drifting down the picture. Each starts somewhere on it, so a still picture shows them scattered."""
    out = []
    for _ in range(count):
        x, y = rng.uniform(0, w), rng.uniform(-20, h)
        dur, sway = rng.uniform(9, 17), rng.uniform(2.6, 4.4)
        k = rng.uniform(*scale)
        out.append(
            '<g transform="translate(%.0f %.0f)"><g style="--from:%.0fpx;--to:%.0fpx;animation:fall %.1fs linear %.1fs infinite">'
            '<g style="animation:sway %.1fs ease-in-out %.1fs infinite alternate"><g class="spin" style="animation-duration:%.1fs;animation-direction:%s">'
            '<use href="#petal" xlink:href="#petal" transform="scale(%.2f)" opacity="%.2f"/></g></g></g></g>'
            % (x, y, -(y + 40), h - y + 40, dur, -rng.uniform(0, dur), sway, -rng.uniform(0, sway), rng.uniform(4, 9),
               rng.choice(["normal", "reverse"]), k, opacity))
    return "".join(out)

DEFS = "<defs>" + PETAL_FILL + PETAL + BLOSSOM + SPARK + "</defs>"

# Repository cards use a quieter, static crop beneath the product recordings.
def repo_card(p):
    w, h = 666, 244
    foot = p["language"] + "  ·  " + p["where"]
    lines = p["text"].split("\n")
    text = p["name"] + foot + "4KHDR" + "".join(lines)
    body = ['''<defs><clipPath id="c"><rect width="666" height="244" rx="24"/></clipPath>
        <linearGradient id="fade" x2="1" y2=".25"><stop stop-color="#06122a" stop-opacity=".97"/>
        <stop offset=".63" stop-color="#0b1731" stop-opacity=".82"/>
        <stop offset="1" stop-color="#0b1731" stop-opacity=".54"/></linearGradient></defs>''',
        f'<g clip-path="url(#c)"><image href="{scene(p["scene"])}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice"/>',
        f'<rect width="{w}" height="{h}" fill="url(#fade)"/>',
        '<path d="M604 63l26-26m-23 0h23v23" fill="none" stroke="#fff" stroke-linecap="round" stroke-width="4"/>',
        '<rect x="30" y="27" width="86" height="86" rx="22" fill="#fff"/>']
    if p.get("draw") == "aniluma":
        body.append('<text class="f" x="73" y="76" font-size="42" fill="#625ce1" text-anchor="middle">4K</text>'
                    '<text class="f" x="73" y="96" font-size="16" fill="#7b4b00" text-anchor="middle">HDR</text>')
    else:
        body.append(f'<image href="{icon(p["icon"])}" x="37" y="34" width="72" height="72"/>')
    body.append(f'<text class="f" x="137" y="65" font-size="38" fill="#fff">{esc(p["name"])}</text>'
                f'<text class="f" x="139" y="101" font-size="25" fill="#ffdfaa">{esc(foot)}</text>')
    for i, line in enumerate(lines):
        size = min(27, 602 / width(line, 1))
        body.append(f'<text class="f" x="30" y="{169 + i * 39}" font-size="{size:.2f}" fill="#f0f6ff">{esc(line)}</text>')
    body.append("</g>")
    document("repo-%s.svg" % p["id"], w, h, "".join(body), "", text,
             p["name"] + COLON + (" " if LOCALE != "zh" else "").join(lines))


# ---- the year, month by month, down a sunset

def timeline():
    months = DATA["timeline"]
    n = len(months)
    w, top, row = 820, 96, 100
    h = top + row * n + 24
    rng = random.Random(2026)
    text = "".join(m["month"] + "".join(i["name"] for i in m["items"]) for m in months) + DATA["timelineTitle"]
    spine_x = 150
    y0, y1 = top + 30, top + row * (n - 1) + 30
    # A light runs down the line once a cycle. It leaves the top at `start` and reaches the bottom at `end`
    # (percent of the cycle); each month lights up as the light passes it.
    cycle, start, end, tail = 7.5, 4.0, 86.0, 230
    anim = "%.1fs linear 1s infinite both" % cycle
    def at(k): return start + (end - start) * k / max(1, n - 1)
    def pct(v): return "%.1f%%" % min(100.0, max(0.0, v))

    # Where every label sits, so the masks for the shine can be written before the labels themselves.
    rows = []
    for k, m in enumerate(months):
        y = top + row * k + 30
        x, chips = spine_x + 40, []
        for item in m["items"]:
            label_w = width(item["name"], 21) + (66 if item.get("icon") else 34)
            chips.append((x, label_w, item))
            x += label_w + 12
        rows.append((y, chips, x))

    defs = ['<defs><clipPath id="c"><rect width="%d" height="%d" rx="30"/></clipPath>' % (w, h),
            '<clipPath id="sp"><rect x="%d" y="%d" width="64" height="%d"/></clipPath>' % (spine_x - 32, y0, y1 - y0),
            '<linearGradient id="dim" x1="0" x2="1"><stop offset="0" stop-color="#0b1235" stop-opacity=".55"/><stop offset=".7" stop-color="#0b1235" stop-opacity=".2"/><stop offset="1" stop-color="#0b1235" stop-opacity=".1"/></linearGradient>',
            '<linearGradient id="tail" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff8fc8" stop-opacity="0"/><stop offset=".55" stop-color="#ff8fc8" stop-opacity=".6"/><stop offset=".9" stop-color="#fff" stop-opacity=".95"/><stop offset="1" stop-color="#fff"/></linearGradient>',
            '<radialGradient id="head"><stop offset="0" stop-color="#fff"/><stop offset=".28" stop-color="#fff" stop-opacity=".95"/><stop offset=".55" stop-color="#ffb8d9" stop-opacity=".6"/><stop offset="1" stop-color="#ff8fc8" stop-opacity="0"/></radialGradient>',
            '<radialGradient id="halo"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".35" stop-color="#ffd3e8" stop-opacity=".75"/><stop offset="1" stop-color="#ff8fc8" stop-opacity="0"/></radialGradient>',
            '<linearGradient id="shine" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".9"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
            '<filter id="soft" x="-300%" y="-20%" width="700%" height="140%"><feGaussianBlur stdDeviation="5"/></filter>',
            '<filter id="t" x="-5%" y="-30%" width="110%" height="170%"><feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#000" flood-opacity=".5"/></filter>']
    for k, (y, chips, _) in enumerate(rows):
        defs.append('<mask id="mk%d" maskUnits="userSpaceOnUse" x="0" y="0" width="%d" height="%d">%s</mask>'
                    % (k, w, h, "".join('<rect x="%.0f" y="%d" width="%.0f" height="48" rx="24" fill="#fff"/>' % (x, y - 24, cw) for x, cw, _ in chips)))
    defs.append("</defs>")

    body = [DEFS, "".join(defs)]
    body.append('<g clip-path="url(#c)"><image class="kb" href="%s" xlink:href="%s" x="-12" y="-10" width="%d" height="%d" preserveAspectRatio="xMidYMid slice"/>' % (scene("sunset-tall"), scene("sunset-tall"), w + 24, h + 20))
    body.append('<rect width="%d" height="%d" fill="url(#dim)"/>' % (w, h))
    body.append('<text class="f" x="46" y="60" font-size="22" letter-spacing="3" fill="#fff" filter="url(#t)">%s</text>' % esc(DATA["timelineTitle"]))
    body.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#fff" stroke-opacity=".42" stroke-width="4" stroke-linecap="round"/>' % (spine_x, y0, spine_x, y1))
    # The light: a glowing tail (kept on the line) and a bright head with a turning sparkle.
    body.append('<g clip-path="url(#sp)"><g class="beam">'
                '<rect x="%d" y="%d" width="16" height="%d" rx="8" fill="url(#tail)" filter="url(#soft)"/>'
                '<rect x="%d" y="%d" width="6" height="%d" rx="3" fill="url(#tail)"/></g></g>'
                % (spine_x - 8, y0 - tail, tail, spine_x - 3, y0 - tail, tail))
    body.append('<g class="beam"><circle cx="%d" cy="%d" r="34" fill="url(#head)"/>'
                '<g transform="translate(%d %d) scale(1.2)"><use class="spin" style="animation-duration:3s" href="#spark" xlink:href="#spark"/></g></g>'
                % (spine_x, y0, spine_x, y0))
    css = [".beam{opacity:0;animation:beam %s}" % anim,
           "@keyframes beam{0%%{transform:translateY(0);opacity:0}%s{transform:translateY(0);opacity:1}%s{transform:translateY(%dpx);opacity:1}%s{opacity:0}100%%{transform:translateY(%dpx);opacity:0}}"
           % (pct(start), pct(end), y1 - y0, pct(end + 7), y1 - y0)]
    for k, (m, (y, chips, row_end)) in enumerate(zip(months, rows)):
        t = at(k)
        last = k == n - 1
        css.append(".g%d{opacity:0;animation:g%d %s}@keyframes g%d{0%%,%s{opacity:0}%s,%s{opacity:1}%s,100%%{opacity:0}}"
                   % (k, k, anim, k, pct(t - 3), pct(t + 1), pct(t + 4), pct(t + 16)))
        css.append(".p%d{transform-box:view-box;transform-origin:%dpx %dpx;animation:p%d %s}@keyframes p%d{0%%,%s{transform:scale(1)}%s{transform:scale(1.4)}%s,100%%{transform:scale(1)}}"
                   % (k, spine_x, y, k, anim, k, pct(t - 2), pct(t + 1.5), pct(t + 10)))
        first = chips[0][0]
        x0 = first - 70
        css.append(".s%d{animation:s%d %s}@keyframes s%d{0%%,%s{transform:translateX(0)}%s,100%%{transform:translateX(%.0fpx)}}"
                   % (k, k, anim, k, pct(t), pct(t + 11), row_end + 10 - x0))
        body.append('<g class="node n%d">' % k)
        body.append('<circle class="g%d" cx="%d" cy="%d" r="42" fill="url(#halo)"/>' % (k, spine_x, y))
        body.append('<text class="f" x="%d" y="%d" font-size="26" fill="#fff" text-anchor="end" filter="url(#t)">%s</text>' % (spine_x - 32, y + 9, esc(m["month"])))
        body.append('<g class="p%d"><g transform="translate(%d %d) scale(%.2f)"><use class="spin" style="animation-duration:%ds" href="#blossom" xlink:href="#blossom"/></g></g>'
                    % (k, spine_x, y, 1.7 if last else 1.35, 9 + k))
        # A glowing outline around the month's labels while the light is here.
        body.append('<g class="g%d">%s</g>' % (k, "".join(
            '<rect x="%.0f" y="%d" width="%.0f" height="68" rx="34" fill="none" stroke="#ff8fc8" stroke-opacity=".25" stroke-width="6"/>'
            '<rect x="%.0f" y="%d" width="%.0f" height="60" rx="30" fill="none" stroke="#ff9fd0" stroke-opacity=".6" stroke-width="4"/>'
            '<rect x="%.0f" y="%d" width="%.0f" height="54" rx="27" fill="none" stroke="#fff" stroke-width="2.5"/>'
            % (x - 10, y - 34, cw + 20, x - 6, y - 30, cw + 12, x - 3, y - 27, cw + 6) for x, cw, _ in chips)))
        for x, cw, item in chips:
            body.append('<rect x="%.0f" y="%d" width="%.0f" height="48" rx="24" fill="#fff" fill-opacity=".9"/>' % (x, y - 24, cw))
            tx = x + 18
            if item.get("icon"):
                body.append('<image href="%s" xlink:href="%s" x="%.0f" y="%d" width="32" height="32"/>' % ((icon(item["icon"], 64),) * 2 + (x + 9, y - 16)))
                tx = x + 50
            body.append('<text class="f" x="%.0f" y="%d" font-size="21" fill="%s">%s</text>' % (tx, y + 7, NAVY, esc(item["name"])))
        # A shine that runs across the labels, left to right, as the light arrives.
        body.append('<g mask="url(#mk%d)"><path class="s%d" d="M%.0f %d h44 l-18 48 h-44 z" fill="url(#shine)"/></g>' % (k, k, x0 + 18, y - 24))
        body.append("</g>")
    body.append(petals(rng, 12, w, h, (0.7, 1.3)))
    body.append("</g>")
    document("timeline.svg", w, h, "".join(body), "".join(css), text, DATA["timelineTitle"])

# ---- what I work with, drifting across the clouds

def stack():
    w, h = 1280, 170
    rows = DATA["stack"]
    text = "".join("".join(name for name, _ in r) for r in rows)
    body = [DEFS, '<defs><clipPath id="c"><rect width="%d" height="%d" rx="28"/></clipPath>'
            '<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".07" stop-color="#fff"/><stop offset=".93" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            '<mask id="m"><rect width="%d" height="%d" fill="url(#fade)"/></mask></defs>' % (w, h, w, h)]
    body.append('<g clip-path="url(#c)"><image class="kb" href="%s" xlink:href="%s" x="-12" y="-14" width="1304" height="200" preserveAspectRatio="xMidYMid slice"/><g mask="url(#m)">' % ((scene("dome"),) * 2))
    css = []
    for k, items in enumerate(rows):
        y = 24 + k * 66
        pills, x = [], 0
        for name, color in items:
            pw = width(name, 20) + 52
            pills.append('<rect x="%.0f" y="%d" width="%.0f" height="48" rx="24" fill="#fff" fill-opacity=".88"/><circle cx="%.0f" cy="%d" r="6" fill="%s"/>'
                         '<text class="f" x="%.0f" y="%d" font-size="20" fill="%s">%s</text>' % (x, y, pw, x + 22, y + 24, color, x + 36, y + 31, NAVY, esc(name)))
            x += pw + 12
        span = x
        copies = math.ceil(w / span) + 1
        group = "".join('<g transform="translate(%.0f 0)">%s</g>' % (span * c, "".join(pills)) for c in range(copies))
        seconds = span / (26 if k == 0 else 20)
        css.append("@keyframes m%d{from{transform:translateX(%s)}to{transform:translateX(%s)}}" % (k, "0" if k == 0 else "-%.0fpx" % span, "-%.0fpx" % span if k == 0 else "0"))
        body.append('<g style="animation:m%d %.0fs linear infinite">%s</g>' % (k, seconds, group))
    body.append("</g></g>")
    document("stack.svg", w, h, "".join(body), "".join(css), text, "、".join(name for r in rows for name, _ in r))

for p in DATA["repos"]:
    repo_card(p)
timeline()
if LOCALE == "zh":
    stack()
