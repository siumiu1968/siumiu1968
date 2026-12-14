"""Draws the animated SVG pictures on the profile page, with their own fonts and icons inside.
The product cards are GIFs recorded from the demos on aulama.org (see tools/README.md).

    uv run --with fonttools --with brotli python tools/build.py <folder with fonts and icons>

The folder holds aulama-fredoka.ttf and resource-han-rounded-hk-heavy.ttf (both SIL OFL) and the icons
named in DATA below. Pictures are written to assets/. Nothing is fetched from elsewhere when the page is shown.
"""
import base64, html, io, json, math, os, random, subprocess, sys, tempfile
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.abspath(sys.argv[1])
OUT = os.path.join(ROOT, "assets")
DATA = json.load(open(os.path.join(ROOT, "tools", "profile.json"), encoding="utf-8"))
os.makedirs(OUT, exist_ok=True)

# ---- fonts: a weight of Fredoka for Latin text, Resource Han Rounded for Chinese

fredoka = instancer.instantiateVariableFont(TTFont(os.path.join(SRC, "aulama-fredoka.ttf")), {"wght": 600})
han = TTFont(os.path.join(SRC, "resource-han-rounded-hk-heavy.ttf"))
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

def system_width(text, size):
    """Text in the system font (PingFang, Microsoft JhengHei): an estimate, kept on the wide side."""
    return sum(size * (1.0 if ord(c) > 0x2e80 else 0.58 if c.isupper() else 0.52) for c in text)

def wrap(text, size, room):
    lines, line = [], ""
    for part in split_words(text):
        if line and system_width(line + part, size) > room:
            lines.append(line.rstrip()); line = part.lstrip()
        else:
            line += part
    return lines + [line.rstrip()] if line else lines

def split_words(text):
    parts, word = [], ""
    for c in text:
        if ord(c) > 0x2e80:
            if word: parts.append(word); word = ""
            parts.append(c)
        else:
            word += c
            if c == " ": parts.append(word); word = ""
    return parts + [word] if word else parts

def font_faces(used):
    """@font-face rules holding only the characters this picture shows."""
    rules = []
    for name, font in FONTS:
        chars = {c for c in used if ord(c) in CMAPS[name]} | {" "}
        if name == "H":
            chars = {c for c in chars if ord(c) > 0x2000 or c in "·"} | {" "}
        options = subset.Options(); options.flavor = "woff2"; options.layout_features = ["kern", "palt"]; options.name_IDs = [1, 2]
        options.notdef_outline = False; options.hinting = False
        copy = TTFont(); buffer = io.BytesIO(); font.save(buffer); buffer.seek(0); copy = TTFont(buffer)
        sub = subset.Subsetter(options); sub.populate(text="".join(sorted(chars))); sub.subset(copy)
        out = io.BytesIO(); options.flavor = "woff2"; copy.flavor = "woff2"; copy.save(out)
        rules.append("@font-face{font-family:%s;src:url(data:font/woff2;base64,%s) format('woff2')}" % (name, base64.b64encode(out.getvalue()).decode()))
    return "".join(rules)

# ---- pictures

ICONS = {}
def icon(name, size=176):
    key = (name, size)
    if key in ICONS: return ICONS[key]
    path = os.path.join(SRC, name)
    if name.endswith(".svg"):
        uri = "data:image/svg+xml;base64," + base64.b64encode(open(path, "rb").read()).decode()
    else:
        with tempfile.TemporaryDirectory() as room:
            small = os.path.join(room, "i.png")
            subprocess.run(["sips", "-Z", str(size), path, "--out", small], check=True, capture_output=True)
            uri = "data:image/png;base64," + base64.b64encode(open(small, "rb").read()).decode()
    ICONS[key] = uri
    return uri

def esc(text): return html.escape(text, quote=True)

COMMON = """
.f{font-family:F,H,"PingFang HK","Microsoft JhengHei",sans-serif;font-weight:600}
.h{font-family:H,F,"PingFang HK","Microsoft JhengHei",sans-serif}
.s{font-family:-apple-system,"PingFang HK","PingFang TC","Microsoft JhengHei UI","Microsoft JhengHei","Noto Sans CJK TC",sans-serif}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""

def document(name, w, h, body, style, text, label):
    css = font_faces(text) + COMMON + style
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" role="img" aria-label="%s">'
           '<style>%s</style>%s</svg>') % (w, h, w, h, esc(label), css, body)
    open(os.path.join(OUT, name), "w", encoding="utf-8").write(svg)
    print("%-28s %6.1f KB" % (name, len(svg.encode()) / 1024))

BRAND = ["#24d4f2", "#1268ff", "#6854ff", "#ef3fbf", "#ff9d42"]
BG, PANEL, INK, QUIET = "#060913", "#0c1121", "#f4f6fb", "#9aa4b8"

def border_comet(w, h, r, color, delay, idname):
    """A short light that runs round the card's edge."""
    return ('<rect x="1" y="1" width="%d" height="%d" rx="%d" fill="none" stroke="#ffffff" stroke-opacity=".07" stroke-width="2"/>'
            '<rect class="comet" style="animation-delay:%.2fs" x="1" y="1" width="%d" height="%d" rx="%d" fill="none" stroke="url(#%s)" '
            'stroke-width="2.4" pathLength="100" stroke-dasharray="16 84" stroke-linecap="round"/>') % (w - 2, h - 2, r, delay, w - 2, h - 2, r, idname) + \
           ('<defs><linearGradient id="%s" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="%s"/><stop offset="1" stop-color="#ffffff"/></linearGradient></defs>' % (idname, color))

COMET_CSS = ".comet{animation:comet 7s linear infinite}@keyframes comet{from{stroke-dashoffset:100}to{stroke-dashoffset:0}}"

# ---- the header

def header():
    w, h = 1280, 440
    rng = random.Random(1968)
    text = DATA["name"] + DATA["kicker"] + "".join(DATA["typing"]) + "".join(DATA["platforms"]) + "aulama.org"
    body = ['<defs><clipPath id="card"><rect width="%d" height="%d" rx="32"/></clipPath>' % (w, h)]
    for i, color in enumerate(BRAND):
        body.append('<radialGradient id="glow%d"><stop offset="0" stop-color="%s" stop-opacity=".55"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>' % (i, color, color))
    body.append('<linearGradient id="title" x1="0" x2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#dfe6ff"/><stop offset="1" stop-color="#a9b8ff"/></linearGradient>')
    body.append('<linearGradient id="shine" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".85"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
                '<animateTransform attributeName="gradientTransform" type="translate" values="-1.2 0;1.2 0;1.2 0" keyTimes="0;.35;1" dur="7s" repeatCount="indefinite"/></linearGradient>')
    body.append('</defs><g clip-path="url(#card)"><rect width="%d" height="%d" fill="%s"/>' % (w, h, BG))
    for i, (x, y, r) in enumerate([(160, 60, 380), (620, 420, 420), (1060, 120, 360), (930, 430, 300), (360, 380, 260)]):
        body.append('<circle class="blob b%d" cx="%d" cy="%d" r="%d" fill="url(#glow%d)" opacity=".75"/>' % (i, x, y, r, i))
    for i in range(46):
        x, y, r = rng.uniform(20, w - 20), rng.uniform(16, h - 16), rng.uniform(.6, 1.7)
        body.append('<circle class="star" style="animation-delay:-%.1fs;animation-duration:%.1fs" cx="%.0f" cy="%.0f" r="%.1f" fill="#fff"/>' % (rng.uniform(0, 6), rng.uniform(3, 7), x, y, r))

    # left: who
    x0 = 76
    body.append('<circle class="pulse" cx="%d" cy="112" r="6" fill="#41e0b5"/><circle cx="%d" cy="112" r="6" fill="#41e0b5"/>' % (x0 + 6, x0 + 6))
    body.append('<text class="f" x="%d" y="119" font-size="17" letter-spacing="4.5" fill="%s">%s</text>' % (x0 + 24, QUIET, esc(DATA["kicker"])))
    body.append('<text class="f" x="%d" y="212" font-size="92" fill="url(#title)">%s</text>' % (x0 - 4, esc(DATA["name"])))
    body.append('<text class="f" x="%d" y="212" font-size="92" fill="url(#shine)" opacity=".55">%s</text>' % (x0 - 4, esc(DATA["name"])))

    # the line that types itself
    phrases, cycle, size = DATA["typing"], 5.0, 32
    total = cycle * len(phrases)
    style = []
    for i, phrase in enumerate(phrases):
        n, wide = len(phrase), width(phrase, size)
        type_end, hold_end, gone = 1.5 / total * 100, (cycle - 0.7) / total * 100, cycle / total * 100
        style.append("@keyframes t%d{0%%{transform:scaleX(0)}%.2f%%{transform:scaleX(1)}%.2f%%{transform:scaleX(1)}%.2f%%,100%%{transform:scaleX(0)}}" % (i, type_end, hold_end, gone))
        style.append("@keyframes c%d{0%%{transform:translateX(0);opacity:0}.01%%{opacity:1}%.2f%%{transform:translateX(%.1fpx);opacity:1}%.2f%%{transform:translateX(%.1fpx);opacity:1}%.2f%%{transform:translateX(0);opacity:1}%.2f%%,100%%{opacity:0}}" % (i, type_end, wide + 6, hold_end, wide + 6, gone, gone + 0.01))
        style.append(".p%d .wipe{animation:t%d %.0fs steps(%d) %.1fs infinite both}.p%d .caret{animation:c%d %.0fs steps(%d) %.1fs infinite both}" % (i, i, total, n, i * cycle - 1.6, i, i, total, n, i * cycle - 1.6))
        body.append('<g class="p%d"><clipPath id="clip%d"><rect class="wipe" x="%d" y="236" width="%.0f" height="52"/></clipPath>' % (i, i, x0, wide + 4))
        body.append('<text class="h" clip-path="url(#clip%d)" x="%d" y="276" font-size="%d" fill="#e9edf7">%s</text>' % (i, x0, size, esc(phrase)))
        body.append('<rect class="caret" x="%d" y="246" width="3" height="38" rx="1.5" fill="#24d4f2"/></g>' % (x0 + 2))

    # platforms
    x = x0
    for i, name in enumerate(DATA["platforms"]):
        wide = width(name, 15, .04) + 28
        body.append('<g class="chip" style="animation-delay:-%.2fs"><rect x="%.0f" y="322" width="%.0f" height="34" rx="17" fill="#ffffff" fill-opacity=".06" stroke="#ffffff" stroke-opacity=".12"/>'
                    '<text class="f" x="%.1f" y="344" font-size="15" letter-spacing=".6" fill="#c9d1e3" text-anchor="middle">%s</text></g>' % (7 - i * 0.18, x, wide, x + wide / 2, esc(name)))
        x += wide + 10
    body.append('<text class="f" x="%d" y="400" font-size="16" letter-spacing="1" fill="#6c7790">aulama.org</text>' % x0)

    # right: the products circling one Aulama ID
    cx, cy = 1010, 220
    body.append('<circle cx="%d" cy="%d" r="118" fill="none" stroke="#fff" stroke-opacity=".09" stroke-dasharray="2 7"/>' % (cx, cy))
    body.append('<circle cx="%d" cy="%d" r="190" fill="none" stroke="#fff" stroke-opacity=".07" stroke-dasharray="2 9"/>' % (cx, cy))
    body.append('<circle class="halo" cx="%d" cy="%d" r="74" fill="url(#glow1)"/>' % (cx, cy))
    body.append('<image class="core" href="%s" x="%d" y="%d" width="104" height="104"/>' % (icon("aulama-mark.png", 208), cx - 52, cy - 52))
    rings = [("inner", 118, 62, 60, DATA["orbit"][0]), ("outer", 190, 58, 95, DATA["orbit"][1])]
    for name, radius, size_, seconds, members in rings:
        reverse = name == "outer"
        body.append('<g class="ring" style="animation:spin %ds linear infinite%s">' % (seconds, " reverse" if reverse else ""))
        for k, member in enumerate(members):
            angle = 2 * math.pi * k / len(members) - math.pi / 2 + (0.4 if reverse else 0)
            x, y = cx + radius * math.cos(angle), cy + radius * math.sin(angle)
            body.append('<g transform="translate(%.1f %.1f)"><image class="up" style="animation:spin %ds linear infinite%s" href="%s" x="%.1f" y="%.1f" width="%d" height="%d"/></g>'
                        % (x, y, seconds, "" if reverse else " reverse", icon(member + ".png", 128), -size_ / 2, -size_ / 2, size_, size_))
        body.append("</g>")
    body.append("</g>")
    css = """
.blob{transform-box:fill-box;transform-origin:center}
.b0{animation:d0 19s ease-in-out infinite alternate}.b1{animation:d1 23s ease-in-out infinite alternate}.b2{animation:d2 21s ease-in-out infinite alternate}
.b3{animation:d0 26s ease-in-out infinite alternate-reverse}.b4{animation:d1 17s ease-in-out infinite alternate-reverse}
@keyframes d0{to{transform:translate(120px,40px) scale(1.15)}}@keyframes d1{to{transform:translate(-140px,-50px) scale(.9)}}@keyframes d2{to{transform:translate(-80px,70px) scale(1.1)}}
.star{animation:twinkle 5s ease-in-out infinite}@keyframes twinkle{0%,100%{opacity:.15}50%{opacity:.9}}
.pulse{transform-box:fill-box;transform-origin:center;animation:ping 2.4s ease-out infinite}@keyframes ping{from{transform:scale(1);opacity:.7}to{transform:scale(3.2);opacity:0}}
.rise{animation:rise 1.1s cubic-bezier(.22,1,.36,1) both}@keyframes rise{from{opacity:0;transform:translateY(18px)}}
.wipe{transform-box:fill-box;transform-origin:left}
.chip{animation:glint 7s ease-in-out infinite}@keyframes glint{0%,86%,100%{opacity:1}92%{opacity:.55}}
.ring{transform-box:view-box;transform-origin:1010px 220px}
.up{transform-box:fill-box;transform-origin:center}
@keyframes spin{to{transform:rotate(360deg)}}
.halo{transform-box:fill-box;transform-origin:center;animation:breathe 4s ease-in-out infinite}@keyframes breathe{50%{transform:scale(1.25);opacity:.6}}
.core{transform-box:fill-box;transform-origin:center;animation:bob 6s ease-in-out infinite}@keyframes bob{50%{transform:translateY(-6px)}}
""" + "".join(style)
    document("header.svg", w, h, "".join(body), css, text, DATA["name"] + " — " + DATA["typing"][0])

# ---- the numbers

def numbers():
    w, h, gap = 1280, 190, 16
    items = DATA["numbers"]
    pw = (w - gap * (len(items) - 1)) / len(items)
    text = "".join(i["label"] + i["value"] for i in items) + "0123456789,"
    body, css = ['<defs><linearGradient id="num" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7fe8ff"/><stop offset=".5" stop-color="#8f9bff"/><stop offset="1" stop-color="#ff8fd2"/></linearGradient></defs>'], []
    for k, item in enumerate(items):
        x = k * (pw + gap)
        body.append('<rect x="%.0f" y="1" width="%.0f" height="%d" rx="26" fill="%s" stroke="#fff" stroke-opacity=".08"/>' % (x + 1, pw - 2, h - 2, PANEL))
        body.append('<clipPath id="win%d"><rect x="%.0f" y="34" width="%.0f" height="78"/></clipPath><g clip-path="url(#win%d)">' % (k, x, pw, k))
        size, line = 68, 80
        value = item["value"]; total_w = width(value, size); left = x + (pw - total_w) / 2
        for j, ch in enumerate(value):
            adv = advance(ch, size)
            if ch.isdigit():
                d = int(ch)
                column = "".join('<text class="f" x="%.1f" y="%d" font-size="%d" fill="url(#num)" text-anchor="middle">%d</text>' % (left + adv / 2, 100 + line * n, size, n % 10) for n in range(d + 11))
                css.append("@keyframes r%d_%d{from{transform:translateY(-%dpx)}to{transform:translateY(-%dpx)}}" % (k, j, line * d, line * (d + 10)))
                body.append('<g style="transform:translateY(-%dpx);animation:r%d_%d 1.9s cubic-bezier(.16,1,.3,1) %.2fs both">%s</g>' % (line * d, k, j, 0.15 + k * 0.18 + j * 0.06, column))
            else:
                body.append('<text class="f" x="%.1f" y="100" font-size="%d" fill="url(#num)" text-anchor="middle">%s</text>' % (left + adv / 2, size, esc(ch)))
            left += adv
        body.append("</g>")
        body.append('<text class="h" x="%.0f" y="150" font-size="22" fill="%s" text-anchor="middle">%s</text>' % (x + pw / 2, QUIET, esc(item["label"])))
    document("numbers.svg", w, h, "".join(body), "".join(css), text, "，".join(i["value"] + " " + i["label"] for i in items))

# ---- open source cards

LANG = {"Swift": "#f05138", "Kotlin": "#a97bff", "TypeScript": "#3178c6", "JavaScript": "#f1e05a"}

def repo_card(p, index):
    w, h, r = 620, 300, 32
    meta = "  ".join(x for x in [p.get("version"), ("★ %d" % p["stars"]) if p.get("stars") else None] if x)
    foot = p["language"] + "  ·  " + p["where"]
    text = p["name"] + meta + foot + (p.get("badge") or "")
    lines = p["text"].split("\n")
    color = LANG[p["language"]]
    body = ['<defs><radialGradient id="g"><stop offset="0" stop-color="%s" stop-opacity=".34"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>'
            '<clipPath id="c"><rect width="%d" height="%d" rx="%d"/></clipPath></defs>' % (p["accent"], p["accent"], w, h, r)]
    body.append('<g clip-path="url(#c)"><rect width="%d" height="%d" fill="%s"/><circle class="glow" cx="%d" cy="0" r="300" fill="url(#g)"/></g>' % (w, h, PANEL, w - 60))
    body.append(border_comet(w, h, r, p["accent"], -index * 1.1, "edge"))
    if p.get("draw") == "aniluma":
        body.append('<g class="float"><rect x="32" y="32" width="96" height="96" rx="24" fill="#0a0f1f" stroke="#fff" stroke-opacity=".12"/>'
                    '<defs><linearGradient id="k" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#24d4f2"/><stop offset=".55" stop-color="#8f7cff"/><stop offset="1" stop-color="#ff7ac6"/></linearGradient></defs>'
                    '<text class="f" x="80" y="92" font-size="44" fill="url(#k)" text-anchor="middle">4K</text>'
                    '<rect x="50" y="101" width="60" height="18" rx="9" fill="#ffb347" fill-opacity=".18"/><text class="f" x="80" y="115" font-size="12" letter-spacing="1.5" fill="#ffc777" text-anchor="middle">HDR</text></g>')
        text += "4KHDR"
    else:
        body.append('<image class="float" href="%s" x="32" y="32" width="96" height="96"/>' % icon(p["icon"]))
    body.append('<text class="f" x="152" y="76" font-size="34" fill="%s">%s</text>' % (INK, esc(p["name"])))
    if p.get("badge"):
        bx = 152 + width(p["name"], 34) + 14; bw = width(p["badge"], 15) + 22
        body.append('<rect x="%.0f" y="51" width="%.0f" height="30" rx="15" fill="%s" fill-opacity=".16"/><text class="f" x="%.0f" y="71" font-size="15" fill="%s" text-anchor="middle">%s</text>' % (bx, bw, p["accent"], bx + bw / 2, p["accent"], esc(p["badge"])))
    body.append('<text class="f" x="153" y="112" font-size="19" letter-spacing=".5" fill="#aeb7ca">%s</text>' % esc(meta))
    for k, line in enumerate(lines):
        body.append('<text class="s" x="32" y="%d" font-size="24" fill="#c6cddc">%s</text>' % (182 + k * 36, esc(line)))
    body.append('<circle cx="40" cy="%d" r="7" fill="%s"/><text class="f" x="56" y="%d" font-size="18" fill="#aeb7ca">%s</text>' % (h - 33, color, h - 27, esc(foot)))
    css = COMET_CSS + """
.float{animation:float 6s ease-in-out infinite}@keyframes float{50%{transform:translateY(-5px)}}
.glow{transform-box:fill-box;transform-origin:center;animation:glow 10s ease-in-out infinite}@keyframes glow{50%{transform:scale(1.15);opacity:.7}}
"""
    document("repo-%s.svg" % p["id"], w, h, "".join(body), css, text, p["name"] + "：" + p["text"].replace("\n", ""))

# ---- the year, month by month

def timeline():
    months = DATA["timeline"]
    w, top, row = 820, 70, 104
    h = top + row * len(months) + 10
    text = "".join(m["month"] + "".join(i["name"] for i in m["items"]) for m in months) + DATA["timelineTitle"] + "而家"
    spine_x = 150
    lit = []
    y0, y1 = top + 30, top + row * (len(months) - 1) + 30
    # On a straight line the gradient must be measured in page units: a line has no width to stretch it over.
    stops = "".join('<stop offset="%.2f" stop-color="%s"/>' % (k / (len(BRAND) - 1), c) for k, c in enumerate(BRAND))
    body = ['<defs><linearGradient id="spine" gradientUnits="userSpaceOnUse" x1="0" y1="%d" x2="0" y2="%d">%s</linearGradient>' % (y0, y1, stops)
            + '<radialGradient id="dot"><stop offset="0" stop-color="#fff"/><stop offset=".4" stop-color="#7fe8ff"/><stop offset="1" stop-color="#7fe8ff" stop-opacity="0"/></radialGradient></defs>']
    body.append('<rect width="%d" height="%d" rx="32" fill="%s"/>' % (w, h, BG))
    body.append('<text class="f" x="48" y="50" font-size="18" letter-spacing="4" fill="%s">%s</text>' % (QUIET, esc(DATA["timelineTitle"])))
    body.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#fff" stroke-opacity=".08" stroke-width="4" stroke-linecap="round"/>' % (spine_x, y0, spine_x, y1))
    body.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="url(#spine)" stroke-width="4" stroke-linecap="round"/>' % (spine_x, y0, spine_x, y1))
    body.append('<circle class="runner" cx="%d" cy="%d" r="16" fill="url(#dot)"/>' % (spine_x, y0))
    for k, m in enumerate(months):
        y = top + row * k + 30
        delay = 0.25 + k * 0.22
        last = k == len(months) - 1
        at = 100 * k / max(1, len(months) - 1)
        body.append('<g class="node n%d">' % k)
        lit.append("@keyframes l%d{0%%,%.1f%%,%.1f%%,100%%{fill-opacity:.06;stroke-opacity:.1}%.1f%%{fill-opacity:.2;stroke-opacity:.45}}.n%d rect{animation:l%d 7s linear 1s infinite}" % (k, max(0, at - 8), min(100, at + 10), at, k, k))
        body.append('<text class="f" x="%d" y="%d" font-size="26" fill="%s" text-anchor="end">%s</text>' % (spine_x - 34, y + 9, INK if last else "#c9d1e3", esc(m["month"])))
        if last:
            body.append('<circle class="ping" cx="%d" cy="%d" r="11" fill="none" stroke="#41e0b5" stroke-width="3"/>' % (spine_x, y))
        body.append('<circle cx="%d" cy="%d" r="9" fill="%s" stroke="%s" stroke-width="4"/>' % (spine_x, y, BG, BRAND[min(len(BRAND) - 1, k * len(BRAND) // len(months))]))
        x = spine_x + 40
        for item in m["items"]:
            label_w = width(item["name"], 21) + (66 if item.get("icon") else 34)
            body.append('<rect x="%.0f" y="%d" width="%.0f" height="48" rx="24" fill="#fff" fill-opacity=".06" stroke="#fff" stroke-opacity=".1"/>' % (x, y - 24, label_w))
            tx = x + 18
            if item.get("icon"):
                body.append('<image href="%s" x="%.0f" y="%d" width="32" height="32"/>' % (icon(item["icon"], 64), x + 9, y - 16))
                tx = x + 50
            body.append('<text class="f" x="%.0f" y="%d" font-size="21" fill="#e4e9f4">%s</text>' % (tx, y + 7, esc(item["name"])))
            x += label_w + 12
        if last:
            body.append('<text class="f" x="%.0f" y="%d" font-size="17" letter-spacing="1" fill="#41e0b5">● 而家</text>' % (x + 4, y + 6))
        body.append("</g>")
    css = """
.runner{animation:run 7s linear 1s infinite both}@keyframes run{0%%{transform:translateY(0);opacity:0}4%%{opacity:1}96%%{opacity:1}100%%{transform:translateY(%dpx);opacity:0}}
.ping{transform-box:fill-box;transform-origin:center;animation:ping 2.2s ease-out infinite}@keyframes ping{from{transform:scale(1);opacity:.9}to{transform:scale(2.4);opacity:0}}
""" % (y1 - y0) + "".join(lit)
    document("timeline.svg", w, h, "".join(body), css, text, DATA["timelineTitle"])

# ---- what I work with

def stack():
    w, h = 1280, 150
    rows = DATA["stack"]
    text = "".join("".join(name for name, _ in r) for r in rows)
    body = ['<defs><linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".08" stop-color="#fff"/><stop offset=".92" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            '<mask id="m"><rect width="%d" height="%d" fill="url(#fade)"/></mask></defs><g mask="url(#m)">' % (w, h)]
    css = []
    for k, items in enumerate(rows):
        y = 18 + k * 66
        pills, x = [], 0
        for name, color in items:
            pw = width(name, 20) + 52
            pills.append('<rect x="%.0f" y="%d" width="%.0f" height="48" rx="24" fill="%s" stroke="#fff" stroke-opacity=".09"/><circle cx="%.0f" cy="%d" r="6" fill="%s"/>'
                         '<text class="f" x="%.0f" y="%d" font-size="20" fill="#dfe5f1">%s</text>' % (x, y, pw, PANEL, x + 22, y + 24, color, x + 36, y + 31, esc(name)))
            x += pw + 12
        span = x
        copies = math.ceil(w / span) + 1
        group = "".join('<g transform="translate(%.0f 0)">%s</g>' % (span * c, "".join(pills)) for c in range(copies))
        seconds = span / (26 if k == 0 else 20)
        css.append("@keyframes m%d{from{transform:translateX(%s)}to{transform:translateX(%s)}}" % (k, "0" if k == 0 else "-%.0fpx" % span, "-%.0fpx" % span if k == 0 else "0"))
        body.append('<g style="animation:m%d %.0fs linear infinite">%s</g>' % (k, seconds, group))
    body.append("</g>")
    document("stack.svg", w, h, "".join(body), "".join(css), text, "、".join(name for r in rows for name, _ in r))

header()
numbers()
for k, p in enumerate(DATA["repos"]): repo_card(p, k)
timeline()
stack()
