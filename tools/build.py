"""Draws the animated SVG pictures on the profile page, in the style of the aulama.org home page's anime scenes.

    uv run --with fonttools --with brotli python tools/build.py <folder with fonts, icons and scenes> [en]

With "en" it draws the English pictures from profile.en.json, named *-en.svg, for README.en.md.

The folder holds aulama-fredoka.ttf and resource-han-rounded-hk-heavy.ttf (both SIL OFL), the product icons named in
profile.json, and scenes/*.webp (the home page's scene pictures, cropped). Every picture carries its own fonts and
images, so nothing is fetched when the page is shown. The product cards in assets/demos are recorded separately.
"""
import base64, html, io, json, math, os, random, re, subprocess, sys, tempfile
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.abspath(sys.argv[1])
OUT = os.path.join(ROOT, "assets")
LOCALE = sys.argv[2] if len(sys.argv) > 2 else "zh"
DATA = json.load(open(os.path.join(ROOT, "tools", "profile.json" if LOCALE == "zh" else "profile.%s.json" % LOCALE), encoding="utf-8"))
COLON, COMMA = ("：", "，") if LOCALE == "zh" else (": ", ", ")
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

def width_h(text, size):
    """Width of text set in the .h class, where Resource Han Rounded comes first for the characters it is given
    (Chinese, the space and the middle dot, which it draws full width) and Fredoka draws the rest."""
    total = 0
    for c in text:
        glyph = CMAPS["H"].get(ord(c)) if (ord(c) > 0x2000 or c in " ·") else None
        total += han["hmtx"][glyph][0] / han["head"].unitsPerEm * size if glyph else advance(c, size)
    return total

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

def inline(name, x, y, width, tag):
    """An SVG from the source folder drawn in place, so it stays sharp at any size. `tag` keeps its ids apart from the picture's."""
    art = open(os.path.join(SRC, name), encoding="utf-8").read()
    box = [float(v) for v in re.search(r'viewBox="([^"]+)"', art).group(1).split()]
    inner = re.sub(r"\s*\n\s*", "", art[art.index(">") + 1:art.rindex("</svg>")])
    inner = re.sub(r'(\bid="|url\(#)([\w-]+)', r"\g<1>%s-\2" % tag, inner)
    return '<svg x="%g" y="%g" width="%g" height="%.2f" viewBox="%s">%s</svg>' % (x, y, width, width * box[3] / box[2], " ".join("%g" % v for v in box), inner)

def scene(name):
    """One of the home page's scenes, already cropped and compressed (src/scenes)."""
    return "data:image/webp;base64," + base64.b64encode(open(os.path.join(SRC, "scenes", name + ".webp"), "rb").read()).decode()

def esc(text): return html.escape(text, quote=True)

NAVY, INK = "#1f2d55", "#ffffff"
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

# Shared shapes: a cherry blossom petal, a whole blossom, and a four-point sparkle.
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

def sparkles(rng, spots, size=(0.5, 1.1)):
    return "".join('<g transform="translate(%.0f %.0f) scale(%.2f)"><use class="tw" style="animation-delay:-%.1fs;animation-duration:%.1fs" href="#spark" xlink:href="#spark"/></g>'
                   % (x, y, rng.uniform(*size), rng.uniform(0, 4), rng.uniform(2.6, 5)) for x, y in spots)

DEFS = "<defs>" + PETAL_FILL + PETAL + BLOSSOM + SPARK + "</defs>"

# ---- the header: the cherry blossom coast, with a game-style dialogue box that types

def header():
    w, h = 1280, 560
    rng = random.Random(1968)
    phrases = DATA["typing"]
    text = DATA["name"] + DATA["kicker"] + "".join(phrases) + "".join(DATA["platforms"]) + DATA["speaker"]
    body = [DEFS, '<defs><clipPath id="card"><rect width="%d" height="%d" rx="30"/></clipPath>' % (w, h),
            '<linearGradient id="shade" x1="0" x2="1"><stop offset="0" stop-color="#0a1c4d" stop-opacity=".5"/><stop offset=".55" stop-color="#0a1c4d" stop-opacity="0"/></linearGradient>',
            '<linearGradient id="foot" x1="0" y1="0" x2="0" y2="1"><stop offset=".55" stop-color="#0a1c4d" stop-opacity="0"/><stop offset="1" stop-color="#0a1c4d" stop-opacity=".35"/></linearGradient>',
            '<filter id="lift" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#0b1d55" flood-opacity=".45"/></filter>',
            '<filter id="soft" x="-10%" y="-20%" width="120%" height="150%"><feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#0b1d55" flood-opacity=".28"/></filter>',
            '</defs><g clip-path="url(#card)">']
    body.append('<image class="kb" href="%s" xlink:href="%s" x="-30" y="-14" width="1340" height="586" preserveAspectRatio="xMidYMid slice"/>' % ((scene("hero"),) * 2))
    body.append('<rect width="%d" height="%d" fill="url(#shade)"/><rect width="%d" height="%d" fill="url(#foot)"/>' % (w, h, w, h))
    # light where the sun breaks through the clouds
    body.append(sparkles(rng, [(742, 64), (790, 118), (700, 132), (860, 86), (640, 70)]))
    # who
    x0 = 64
    kicker_w = width(DATA["kicker"], 15, .3) + 52
    body.append('<rect x="%d" y="84" width="%.0f" height="38" rx="19" fill="#fff" fill-opacity=".82"/>' % (x0, kicker_w))
    body.append('<g transform="translate(%d 103) scale(.62)"><use class="spin" href="#blossom" xlink:href="#blossom"/></g>' % (x0 + 20))
    body.append('<text class="f" x="%d" y="109" font-size="15" letter-spacing="4.5" fill="%s">%s</text>' % (x0 + 38, NAVY, esc(DATA["kicker"])))
    body.append('<text class="f" x="%d" y="226" font-size="104" fill="#fff" stroke="#2457e6" stroke-width="10" stroke-linejoin="round" paint-order="stroke" filter="url(#lift)">%s</text>'
                % (x0 - 6, esc(DATA["name"])))
    x = x0
    for i, name in enumerate(DATA["platforms"]):
        pw = width(name, 15, .03) + 30
        body.append('<rect x="%.0f" y="256" width="%.0f" height="34" rx="17" fill="#fff" fill-opacity=".8"/><text class="f" x="%.1f" y="278" font-size="15" fill="%s" text-anchor="middle">%s</text>'
                    % (x, pw, x + pw / 2, NAVY, esc(name)))
        x += pw + 9
    # the dialogue box
    bx, by, bw, bh = 56, 386, 790, 132
    body.append('<g filter="url(#soft)"><rect x="%d" y="%d" width="%d" height="%d" rx="26" fill="#fff" fill-opacity=".9"/></g>' % (bx, by, bw, bh))
    body.append('<rect x="%d" y="%d" width="%d" height="%d" rx="20" fill="none" stroke="#ff8cbd" stroke-opacity=".75" stroke-width="2.5"/>' % (bx + 8, by + 8, bw - 16, bh - 16))
    tag_w = width(DATA["speaker"], 20) + 44
    body.append('<rect x="%d" y="%d" width="%.0f" height="42" rx="21" fill="#ff5c9e"/><text class="f" x="%.1f" y="%d" font-size="20" fill="#fff" text-anchor="middle">%s</text>'
                % (bx + 30, by - 22, tag_w, bx + 30 + tag_w / 2, by + 6, esc(DATA["speaker"])))
    cycle, size = 5.0, 34
    total = cycle * len(phrases)
    style = []
    tx, ty = bx + 46, by + 84
    # Chinese lines are set Resource Han Rounded first; English ones Fredoka first, so the middle dot stays narrow.
    typed, measure = ("h", width_h) if LOCALE == "zh" else ("e", width)
    for i, phrase in enumerate(phrases):
        n, wide = len(phrase), measure(phrase, size)
        type_end, hold_end, gone = 1.5 / total * 100, (cycle - 0.7) / total * 100, cycle / total * 100
        # One step per letter, each as wide as that letter, so Latin words are never cut through a letter.
        edges = [measure(phrase[:k], size) for k in range(n + 1)]
        hop = "animation-timing-function:step-end"
        wipe = "".join("%.2f%%{transform:scaleX(%.4f);%s}" % (type_end * k / n, edges[k] / (wide + 4), hop) for k in range(n))
        caret = "".join("%.2f%%{transform:translateX(%.1fpx);opacity:1;%s}" % (type_end * k / n, edges[k] + (8 if k else 0), hop) for k in range(1, n))
        style.append("@keyframes t%d{%s%.2f%%{transform:scaleX(1)}%.2f%%{transform:scaleX(1)}%.2f%%,100%%{transform:scaleX(0)}}" % (i, wipe, type_end, hold_end, gone))
        style.append("@keyframes c%d{0%%{transform:translateX(0);opacity:0;%s}.01%%{opacity:1;%s}%s%.2f%%{transform:translateX(%.1fpx);opacity:1}%.2f%%{transform:translateX(%.1fpx);opacity:1}%.2f%%{transform:translateX(0);opacity:1}%.2f%%,100%%{opacity:0}}"
                     % (i, hop, hop, caret, type_end, wide + 8, hold_end, wide + 8, gone, gone + 0.01))
        style.append(".p%d .wipe{animation:t%d %.0fs steps(%d) %.1fs infinite both}.p%d .caret{animation:c%d %.0fs steps(%d) %.1fs infinite both}"
                     % (i, i, total, n, i * cycle - 1.6, i, i, total, n, i * cycle - 1.6))
        body.append('<g class="p%d"><clipPath id="clip%d"><rect class="wipe" x="%d" y="%d" width="%.0f" height="54"/></clipPath>' % (i, i, tx, ty - 40, wide + 4))
        body.append('<text class="%s typed" clip-path="url(#clip%d)" x="%d" y="%d" font-size="%d" fill="%s">%s</text>' % (typed, i, tx, ty, size, NAVY, esc(phrase)))
        body.append('<rect class="caret" x="%d" y="%d" width="4" height="38" rx="2" fill="#ff5c9e"/></g>' % (tx + 2, ty - 32))
    body.append('<path class="next" d="M%d %d l11 0 l-5.5 8 z" fill="#ff5c9e"/>' % (bx + bw - 44, by + bh - 36))
    body.append(petals(rng, 30, w, h))
    body.append("</g>")
    css = """
.wipe{transform-box:fill-box;transform-origin:left}
.typed{font-kerning:none;font-variant-ligatures:none;font-feature-settings:"kern" 0,"liga" 0}
.e{font-family:F,H,"PingFang HK","Microsoft JhengHei",sans-serif}
.next{animation:nudge 1.1s ease-in-out infinite}@keyframes nudge{50%{transform:translateY(4px);opacity:.45}}
""" + "".join(style)
    document("header.svg", w, h, "".join(body), css, text, DATA["name"] + COLON + phrases[0])

# ---- section titles: rounded words with a white edge, a turning blossom, and petals

def title(key, words):
    w, h = 1280, 104
    rng = random.Random(len(words) * 37 + sum(map(ord, words)))
    size = 54
    tw = width(words, size)
    body = [DEFS, '<defs><linearGradient id="ink" x1="0" x2="1"><stop offset="0" stop-color="#ff5c9e"/><stop offset=".5" stop-color="#8a6cff"/><stop offset="1" stop-color="#2f86ff"/></linearGradient>'
            '<filter id="lift" x="-5%" y="-30%" width="110%" height="170%"><feDropShadow dx="0" dy="4" stdDeviation="5" flood-color="#0b1d55" flood-opacity=".22"/></filter></defs>']
    body.append('<g transform="translate(34 54) scale(1.6)"><use class="spin" style="animation-duration:12s" href="#blossom" xlink:href="#blossom"/></g>')
    body.append('<text class="h" x="72" y="74" font-size="%d" fill="url(#ink)" stroke="#fff" stroke-width="9" stroke-linejoin="round" paint-order="stroke" filter="url(#lift)">%s</text>' % (size, esc(words)))
    # a ribbon of petals trailing after the words
    start = 72 + tw + 30
    for k in range(7):
        x = start + k * 46 + rng.uniform(-8, 8); y = 52 + math.sin(k * 1.3) * 16
        body.append('<g transform="translate(%.0f %.0f)"><g style="animation:sway %.1fs ease-in-out -%.1fs infinite alternate"><g class="spin" style="animation-duration:%.1fs">'
                    '<use href="#petal" xlink:href="#petal" transform="scale(%.2f)" opacity="%.2f"/></g></g></g>'
                    % (x, y, rng.uniform(2.4, 4), rng.uniform(0, 3), rng.uniform(5, 9), rng.uniform(.9, 1.5), 1 - k * 0.1))
    document("title-%s.svg" % key, w, h, "".join(body), "", words, words)

# ---- the numbers, on a band of sky

def numbers():
    w, h, gap, pad = 1280, 210, 16, 18
    items = DATA["numbers"]
    pw = (w - 2 * pad - gap * (len(items) - 1)) / len(items)
    text = "".join(i["label"] + i["value"] for i in items) + "0123456789,+"
    rng = random.Random(7)
    body = [DEFS, '<defs><clipPath id="band"><rect width="%d" height="%d" rx="28"/></clipPath>'
            '<linearGradient id="num" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ff5c9e"/><stop offset=".55" stop-color="#8a6cff"/><stop offset="1" stop-color="#2f86ff"/></linearGradient></defs>' % (w, h)]
    body.append('<g clip-path="url(#band)"><image class="kb" href="%s" xlink:href="%s" x="-10" y="-10" width="1300" height="244" preserveAspectRatio="xMidYMid slice"/>' % ((scene("sky"),) * 2))
    css = []
    for k, item in enumerate(items):
        x = pad + k * (pw + gap)
        body.append('<rect x="%.0f" y="%d" width="%.0f" height="%d" rx="22" fill="#fff" fill-opacity=".86"/>' % (x, pad, pw, h - 2 * pad))
        body.append('<clipPath id="win%d"><rect x="%.0f" y="38" width="%.0f" height="80"/></clipPath><g clip-path="url(#win%d)">' % (k, x, pw, k))
        size, line = 66, 80
        value = item["value"]; left = x + (pw - width(value, size)) / 2
        for j, ch in enumerate(value):
            adv = advance(ch, size)
            if ch.isdigit():
                d = int(ch)
                column = "".join('<text class="f" x="%.1f" y="%d" font-size="%d" fill="url(#num)" text-anchor="middle">%d</text>' % (left + adv / 2, 104 + line * n, size, n % 10) for n in range(d + 11))
                css.append("@keyframes r%d_%d{from{transform:translateY(-%dpx)}to{transform:translateY(-%dpx)}}" % (k, j, line * d, line * (d + 10)))
                body.append('<g style="transform:translateY(-%dpx);animation:r%d_%d 1.9s cubic-bezier(.16,1,.3,1) %.2fs both">%s</g>' % (line * d, k, j, 0.15 + k * 0.18 + j * 0.06, column))
            else:
                body.append('<text class="f" x="%.1f" y="104" font-size="%d" fill="url(#num)" text-anchor="middle">%s</text>' % (left + adv / 2, size, esc(ch)))
            left += adv
        body.append("</g>")
        label_size = min(21, 21 * (pw - 32) / width(item["label"], 21))
        body.append('<text class="h" x="%.0f" y="156" font-size="%s" fill="%s" text-anchor="middle">%s</text>' % (x + pw / 2, ("%.1f" % label_size).rstrip("0").rstrip("."), NAVY, esc(item["label"])))
    body.append(sparkles(rng, [(60, 30), (430, 196), (860, 22), (1230, 190), (1010, 200)], (0.35, 0.7)))
    body.append(petals(rng, 8, w, h, (0.7, 1.2)))
    body.append("</g>")
    document("numbers.svg", w, h, "".join(body), "".join(css), text, COMMA.join(i["value"] + " " + i["label"] for i in items))

# ---- open source cards: each on a scene of its own

LANG = {"Swift": "#f05138", "Kotlin": "#a97bff", "TypeScript": "#3178c6", "JavaScript": "#f1e05a"}

def repo_card(p, index):
    w, h, r = 620, 320, 30
    rng = random.Random(index * 11 + 3)
    meta = "  ".join(x for x in [p.get("version"), ("★ %d" % p["stars"]) if p.get("stars") else None] if x)
    foot = p["language"] + "  ·  " + p["where"]
    lines = p["text"].split("\n")
    text = p["name"] + meta + foot + (p.get("badge") or "") + "4KHDR"
    body = [DEFS, '<defs><clipPath id="c"><rect width="%d" height="%d" rx="%d"/></clipPath>' % (w, h, r),
            '<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#081028" stop-opacity=".1"/><stop offset=".45" stop-color="#081028" stop-opacity=".35"/><stop offset="1" stop-color="#081028" stop-opacity=".86"/></linearGradient>',
            '<filter id="t" x="-5%" y="-30%" width="110%" height="170%"><feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#000" flood-opacity=".55"/></filter></defs>']
    body.append('<g clip-path="url(#c)"><image class="kb" href="%s" xlink:href="%s" x="-10" y="-8" width="%d" height="%d" preserveAspectRatio="xMidYMid slice"/>' % (scene(p["scene"]), scene(p["scene"]), w + 20, h + 16))
    body.append('<rect width="%d" height="%d" fill="url(#fade)"/>' % (w, h))
    body.append(petals(rng, 5, w, h, (0.6, 1.0), 0.8))
    body.append('<rect x="28" y="28" width="92" height="92" rx="24" fill="#fff" fill-opacity=".9"/>')
    if p.get("draw") == "aniluma":
        body.append('<defs><linearGradient id="k" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1fb8ff"/><stop offset=".55" stop-color="#7b5cff"/><stop offset="1" stop-color="#ff4fa3"/></linearGradient></defs>'
                    '<text class="f" x="74" y="84" font-size="40" fill="url(#k)" text-anchor="middle">4K</text>'
                    '<rect x="47" y="93" width="54" height="16" rx="8" fill="#ff9d42"/><text class="f" x="74" y="105.5" font-size="11" letter-spacing="1.5" fill="#fff" text-anchor="middle">HDR</text>')
    else:
        body.append('<image href="%s" xlink:href="%s" x="36" y="36" width="76" height="76"/>' % ((icon(p["icon"]),) * 2))
    body.append('<text class="f" x="140" y="72" font-size="34" fill="#fff" filter="url(#t)">%s</text>' % esc(p["name"]))
    if p.get("badge"):
        bx = 140 + width(p["name"], 34) + 14; bw = width(p["badge"], 15) + 24
        body.append('<rect x="%.0f" y="47" width="%.0f" height="30" rx="15" fill="#ff5c9e"/><text class="f" x="%.0f" y="67" font-size="15" fill="#fff" text-anchor="middle">%s</text>' % (bx, bw, bx + bw / 2, esc(p["badge"])))
    mw = width(meta, 17) + 28
    if meta: body.append('<rect x="140" y="88" width="%.0f" height="30" rx="15" fill="#fff" fill-opacity=".88"/><text class="f" x="%.0f" y="108" font-size="17" fill="%s" text-anchor="middle">%s</text>' % (mw, 140 + mw / 2, NAVY, esc(meta)))
    for k, line in enumerate(lines):
        body.append('<text class="s" x="30" y="%d" font-size="23" font-weight="600" fill="#fff" filter="url(#t)">%s</text>' % (206 + k * 34, esc(line)))
    fw = width(foot, 16) + 46
    body.append('<rect x="28" y="%d" width="%.0f" height="32" rx="16" fill="#fff" fill-opacity=".9"/><circle cx="47" cy="%d" r="7" fill="%s"/><text class="f" x="61" y="%d" font-size="16" fill="%s">%s</text>'
                % (h - 56, fw, h - 40, LANG[p["language"]], h - 34, NAVY, esc(foot)))
    body.append("</g>")
    document("repo-%s.svg" % p["id"], w, h, "".join(body), "", text, p["name"] + COLON + p["text"].replace("\n", " " if LOCALE != "zh" else ""))

# ---- the year, month by month, down a sunset

def timeline():
    months = DATA["timeline"]
    n = len(months)
    w, top, row = 820, 96, 100
    h = top + row * n + 24
    rng = random.Random(2026)
    text = "".join(m["month"] + "".join(i["name"] for i in m["items"]) for m in months) + DATA["timelineTitle"] + DATA.get("now", "現在")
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
        if last:
            body.append('<rect x="%.0f" y="%d" width="72" height="34" rx="17" fill="#41e0b5"/><text class="f" x="%.0f" y="%d" font-size="17" fill="#063b2c" text-anchor="middle">%s</text>' % (row_end + 2, y - 17, row_end + 38, y + 6, esc(DATA.get("now", "現在"))))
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

# ---- goodbye, under the night sky

def farewell():
    w, h = 1280, 380
    rng = random.Random(99)
    words = DATA["farewell"]
    text = words["title"] + words["line"]
    body = [DEFS, '<defs><clipPath id="c"><rect width="%d" height="%d" rx="30"/></clipPath>' % (w, h),
            '<radialGradient id="glow"><stop offset="0" stop-color="#ffd9ec" stop-opacity=".55"/><stop offset="1" stop-color="#ffd9ec" stop-opacity="0"/></radialGradient>',
            '<filter id="t" x="-5%" y="-30%" width="110%" height="170%"><feDropShadow dx="0" dy="3" stdDeviation="6" flood-color="#060b2a" flood-opacity=".7"/></filter></defs>']
    body.append('<g clip-path="url(#c)"><image class="kb" href="%s" xlink:href="%s" x="-14" y="-10" width="1308" height="400" preserveAspectRatio="xMidYMid slice"/>' % ((scene("night"),) * 2))
    body.append('<rect width="%d" height="%d" fill="#0a1033" fill-opacity=".25"/>' % (w, h))
    body.append(sparkles(rng, [(rng.uniform(30, 1250), rng.uniform(16, 170)) for _ in range(22)], (0.25, 0.6)))
    # The brand logo, with its letters in white as aulama.org sets them on dark pictures.
    wide = 384
    left, high = 640 - wide / 2, 70
    body.append('<circle class="pulse" cx="%g" cy="%g" r="74" fill="url(#glow)"/>' % (left + wide * 0.116, high + wide * 0.104))
    body.append('<text class="h" x="640" y="232" font-size="58" fill="#fff" text-anchor="middle" filter="url(#t)">%s</text>' % esc(words["title"]))
    body.append('<text class="h" x="640" y="282" font-size="25" fill="#ffe1ef" text-anchor="middle" filter="url(#t)">%s</text>' % esc(words["line"]))
    body.append(petals(rng, 18, w, h, (0.8, 1.5)))
    # Last, so the petals fall behind it.
    body.append('<g class="bob"><g filter="url(#t)">%s</g></g>' % inline("aulama-logo.svg", left, high, wide, "au").replace("url(#au-word)", "#fff"))
    body.append("</g>")
    css = """
.bob{animation:bob 5s ease-in-out infinite}@keyframes bob{50%{transform:translateY(-8px)}}
.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 4s ease-in-out infinite}@keyframes pulse{50%{transform:scale(1.25);opacity:.6}}
"""
    document("farewell.svg", w, h, "".join(body), css, text, words["title"] + COMMA + words["line"])

# ---- the language switch at the top of each page: two halves of one pill, the page's own language filled in

def switch():
    halves = [("zh", "中文", 112, "left"), ("en", "English", 132, "right")]
    for code, words, w, side in halves:
        for on in (True, False):
            h, r = 44, 22
            edge = ('M%d 0H%dV%dH%dA%d %d 0 0 1 %d 0Z' % (r, w, h, r, r, r, r) if side == "left"
                    else 'M0 0H%dA%d %d 0 0 1 %d %dH0Z' % (w - r, r, r, w - r, h))
            body = ['<defs><linearGradient id="ink" x1="0" x2="1"><stop offset="0" stop-color="#ff5c9e"/><stop offset=".55" stop-color="#8a6cff"/><stop offset="1" stop-color="#2f86ff"/></linearGradient>'
                    '<linearGradient id="shine" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                    '<clipPath id="shape"><path d="%s"/></clipPath></defs>' % edge]
            if on:
                body.append('<path d="%s" fill="url(#ink)"/>' % edge)
                body.append('<g clip-path="url(#shape)"><path class="glint" d="M-60 0h34l-22 %dh-34z" fill="url(#shine)"/></g>' % h)
            else:
                # the outline is drawn twice as wide and clipped to the shape, so it shows evenly inside every edge
                body.append('<path d="%s" fill="#fff" fill-opacity=".94"/><path d="%s" fill="none" stroke="#c9d3e3" stroke-width="3" clip-path="url(#shape)"/>' % (edge, edge))
            body.append('<text class="%s" x="%.1f" y="29" font-size="18" fill="%s" text-anchor="middle">%s</text>'
                        % ("h" if code == "zh" else "f", w / 2 + (3 if side == "left" else -3), "#fff" if on else NAVY, esc(words)))
            css = ".glint{animation:glint 5s ease-in-out 1s infinite}@keyframes glint{0%%,60%%{transform:translateX(0)}100%%{transform:translateX(%dpx)}}" % (w + 80)
            document("lang-%s-%s.svg" % (code, "on" if on else "off"), w, h, "".join(body), css if on else "", words, words)

header()
for key, words in DATA["titles"].items(): title(key, words)
numbers()
for k, p in enumerate(DATA["repos"]): repo_card(p, k)
timeline()
if LOCALE == "zh":
    stack()  # the tools have the same names in every language
    switch()
farewell()
