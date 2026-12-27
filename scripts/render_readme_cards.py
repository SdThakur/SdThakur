#!/usr/bin/env python3
"""
Render the profile README's cards as animated SVGs into cards/.

Design: Editorial "Three Worlds" matched to Satya Thakur:
  - Paper background, rich ink, and three world accent colors
  - Embedded subset fonts: Instrument Serif, Geist, Geist Mono
  - Pure SVG animations (inline CSS & SMIL) compatible with GitHub <img> rendering
"""
import base64
import io
import datetime
import json
import os
import re
from html import escape, unescape

from fontTools import subset as ft_subset
from fontTools.ttLib import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DATA = os.path.join(ROOT, "data", "contributions.json")
OUT = os.path.join(ROOT, "cards")
FONTS = os.path.join(ROOT, "fonts")
PORTRAIT = os.path.join(ROOT, "satya-ascii.svg")

# ---- brand tokens -----------------------------------------------------------
PAPER = "#f3f3f1"
PAPER_DEEP = "#e2e2de"
INK = "#111111"
INK_SOFT = "#3a3a3c"
MUTED = "#6e6e73"
RULE = "#dcdcd7"
TECH = "#2f55ff"      # Systems blue
STUDIO = "#ef3b2d"    # Backend red
LEARN = "#ffc81a"     # Goals / Open roles yellow
W = 880               # GitHub's full card width column

SERIF = "'Instrument Serif', Georgia, serif"
SANS = "Geist, system-ui, -apple-system, sans-serif"
MONO = "'Geist Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

FONT_FILES = {
    "serif": ("Instrument Serif", "normal", 400, "serif-400.woff"),
    "serif-i": ("Instrument Serif", "italic", 400, "serif-italic.woff"),
    "sans": ("Geist", "normal", 400, "geist-400.woff"),
    "sans-b": ("Geist", "normal", 600, "geist-600.woff"),
    "mono": ("Geist Mono", "normal", 400, "geistmono-400.woff"),
}

BASE_CSS = """
@keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes grow{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes pop{0%{opacity:0;transform:scale(.3)}70%{opacity:1;transform:scale(1.15)}100%{opacity:1;transform:none}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}
@keyframes nudge{0%,100%{transform:none}50%{transform:translateX(4px)}}
@keyframes nudgeup{0%,100%{transform:none}50%{transform:translate(3px,-3px)}}
.r{opacity:0;animation:rise .8s cubic-bezier(.2,.7,.2,1) both;transform-box:fill-box}
.f{opacity:0;animation:fade .9s ease-out both}
.g{transform-box:fill-box;transform-origin:bottom;transform:scaleY(0);animation:grow .8s cubic-bezier(.2,.7,.2,1) both}
.p{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .4s ease-out both}
@keyframes tilein{0%{opacity:0;transform:translateY(90px) scale(.6) rotate(-9deg)}55%{opacity:1;transform:translateY(-10px) scale(1.05) rotate(2deg)}75%{transform:translateY(3px) scale(.98) rotate(-.8deg)}90%{transform:translateY(-1px) scale(1.01) rotate(.2deg)}100%{opacity:1;transform:none}}
@keyframes slidein{from{opacity:0;transform:translateX(-26px)}to{opacity:1;transform:none}}
@keyframes arrowin{0%{opacity:0;transform:translateX(-30px)}60%{opacity:1;transform:translateX(6px)}100%{opacity:1;transform:none}}
@keyframes roll{from{transform:translateY(60px)}to{transform:none}}
@keyframes sheen{0%{transform:translateX(-260px) skewX(-20deg)}22%,100%{transform:translateX(420px) skewX(-20deg)}}
@keyframes ring{0%{opacity:.7;transform:scale(.2)}100%{opacity:0;transform:scale(2.4)}}
.ti{opacity:0;transform-box:fill-box;transform-origin:50% 60%;animation:tilein 1.1s cubic-bezier(.2,.8,.2,1) both}
.sl{opacity:0;transform-box:fill-box;animation:slidein .6s cubic-bezier(.2,.7,.2,1) both}
.ai{opacity:0;transform-box:fill-box;animation:arrowin .7s cubic-bezier(.2,.7,.2,1) both}
.ro{transform-box:fill-box;animation:roll .8s cubic-bezier(.15,.8,.2,1) both}
.rg{opacity:0;transform-box:fill-box;transform-origin:center;animation:ring 1s ease-out both}
@media (prefers-reduced-motion: reduce){.r,.f,.g,.p,.live,.n,.nu,.ti,.sl,.ai,.ro,.rg{animation:none!important;opacity:1!important;transform:none!important}.sh,.rg{display:none}}
"""


def subset_font(path, chars):
    """Keep only the glyphs this card draws: one card no longer ships whole fonts."""
    font = TTFont(path)
    opts = ft_subset.Options()
    opts.flavor = "woff"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    opts.notdef_outline = False
    sub = ft_subset.Subsetter(opts)
    sub.populate(text=chars)
    sub.subset(font)
    buf = io.BytesIO()
    font.flavor = "woff"
    font.save(buf)
    return buf.getvalue()


def font_face(keys, chars):
    out = []
    for k in keys:
        fam, style, weight, fn = FONT_FILES[k]
        fpath = os.path.join(FONTS, fn)
        if os.path.exists(fpath):
            b64 = base64.b64encode(subset_font(fpath, chars)).decode()
            out.append(
                f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
                f"src:url(data:font/woff;base64,{b64}) format('woff')}}"
            )
    return "".join(out)


GAP = 12
BOTTOM = 12
COL = W / 3


def svg(w, h, body, fonts, label, extra_css="", left=0, right=0, bottom=BOTTOM):
    if left:
        body = f'<g transform="translate({left:.3f} 0)">{body}</g>'
    w, h = w + left + right, h + bottom
    chars = unescape(re.sub(r"<[^>]+>", "", body)) + " 0123456789"
    css = font_face(fonts, chars) + BASE_CSS + extra_css
    if os.environ.get("STATIC"):
        css += ".r,.f,.g,.p,.live,.n,.nu,.ti,.sl,.ai,.ro{animation:none!important;opacity:1!important;transform:none!important}.sh,.rg{display:none}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.3f}" height="{h}" viewBox="0 0 {w:.3f} {h}" '
        f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
        f"<style>{css}</style>{body}</svg>"
    )


def write(name, content):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"wrote cards/{name} ({len(content) // 1024} KB)")


def d(s):
    return f'style="animation-delay:{s:.2f}s"'


def wrap(text, n):
    lines, line = [], ""
    for word in text.split():
        if line and len(line) + 1 + len(word) > n:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return lines + [line] if line else lines


def text_lines(x, y, lines, lh, attrs):
    return "".join(
        f'<text x="{x}" y="{y + i * lh}" {attrs}>{escape(l)}</text>' for i, l in enumerate(lines)
    )



def chip_w(label, size=11):
    return len(label) * size * 0.6 + 18


def chip(x, y, label, fg, bg, stroke=None, size=11, h=22):
    w = chip_w(label, size)
    st = f' stroke="{stroke}" stroke-width="1"' if stroke else ""
    return (f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{h / 2}" fill="{bg}"{st}/>'
            f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + size * 0.36:.1f}" text-anchor="middle" '
            f'font-family="{MONO}" font-size="{size}" fill="{fg}">{escape(label)}</text>'), w


def hero_chips():
    out, x = [], 48
    for label, color, on in (("AI ENGINEERING", TECH, "#ffffff"), ("BACKEND", STUDIO, "#ffffff"), ("SYSTEMS", LEARN, INK)):
        c, w = chip(x, 362, label, on, color)
        out.append(c)
        x += w + 8
    out.append(f'<text x="48" y="404" font-family="{MONO}" font-size="13" fill="{INK}">'
               f'Seeking AI, backend &amp; systems roles · US citizen</text>')
    return "".join(out)


# ---- 1 · hero -----------------------------------------------------------------
def hero():
    h = 420
    portrait = []
    if os.path.exists(PORTRAIT):
        src = open(PORTRAIT, encoding="utf-8").read()
        rows = re.findall(r'<text xml:space="preserve"[^>]*\by="([\d.]+)"[^>]*>(.*?)</text>', src, re.S)
        for i, (y, txt) in enumerate(rows):
            portrait.append(
                f'<text xml:space="preserve" x="20" y="{y}" fill="{INK}" font-size="7.2" '
                f'textLength="800" lengthAdjust="spacing">{txt}</text>'
            )
    s = 0.41
    body = f"""
<defs>
  <linearGradient id="shine" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="600" y2="0">
    <stop offset="0" stop-color="{INK}"/><stop offset=".42" stop-color="{INK}"/>
    <stop offset=".5" stop-color="{TECH}"/><stop offset=".58" stop-color="{INK}"/>
    <stop offset="1" stop-color="{INK}"/>
    <animateTransform attributeName="gradientTransform" type="translate" values="-600 0;600 0"
      dur="1.4s" begin="0.6s" fill="freeze"/>
  </linearGradient>
</defs>
<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>
<g class="f" {d(0)}>
  <rect class="live" x="48" y="49" width="8" height="8" rx="2" fill="{TECH}"/>
  <text x="66" y="57" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{MUTED}">CS SENIOR AT UMBC · NEW GRAD DEC 2026 · OPEN TO ROLES</text>
</g>
<text class="r" {d(0.15)} x="44" y="180" font-family="{SERIF}" font-size="116" letter-spacing="-2.5" fill="{INK}">Satya</text>
<text class="r" {d(0.3)} x="44" y="278" font-family="{SERIF}" font-style="italic" font-size="116" letter-spacing="-2.5" fill="url(#shine)">Thakur</text>
<g class="r" {d(0.55)}>
  {text_lines(48, 322, ["I build AI services, backends and systems software,", "from LLM gateways and RAG to Linux kernel modules."], 27, f'font-family="{SANS}" font-size="18" fill="{INK_SOFT}"')}
</g>
<g class="f" {d(0.8)}>{hero_chips()}</g>
<g class="f" {d(0.2)}><g transform="translate(520 46) scale({s}) translate(-20 -37)" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace">
  {''.join(portrait)}
</g></g>
"""
    write("hero.svg", svg(W, h, body, ["serif", "serif-i", "sans", "mono"],
                          "Satya Thakur. CS Senior at UMBC. I build backend services and systems-level software."))


# ---- 2 · world tiles ----------------------------------------------------------
TILE_W, TILE_H = 880 / 3 - 8, 210


def count_up(num, word, x, y, attrs, begin, dur=1.1, frames=18):
    m = re.match(r"([\d.]+)(.*)", num)
    if not m:
        return f'<text x="{x}" y="{y}" {attrs}>{escape(num)} <tspan font-style="italic">{escape(word)}</tspan></text>'
    val, suf = float(m.group(1)), m.group(2)
    dec = len(m.group(1).split(".")[1]) if "." in m.group(1) else 0
    tail = f' <tspan font-style="italic">{escape(word)}</tspan>'
    if True:  # count-up frames were costly to paint; the slot roll-in still animates
        return f'<text x="{x}" y="{y}" {attrs}>{escape(num)}{tail}</text>'
    out = []
    for i in range(frames + 1):
        e = 1 - (1 - i / frames) ** 3
        txt = num if i == frames else f"{val * e:.{dec}f}{suf}"
        on = begin + dur * i / frames
        off = "" if i == frames else f'<set attributeName="opacity" to="0" begin="{begin + dur * (i + 1) / frames:.3f}s"/>'
        out.append(f'<text x="{x}" y="{y}" {attrs} opacity="0">{escape(txt)}{tail}'
                   f'<set attributeName="opacity" to="1" begin="{on:.3f}s"/>{off}</text>')
    return "".join(out)


def tile(name, label, color, on, num, word, blurb, delay, pos):
    lines = wrap(blurb, 34)
    blurb_svg = "".join(
        f'<text class="r" {d(delay + 0.5 + i * 0.08)} x="24" y="{150 + i * 20}" font-family="{SANS}" '
        f'font-size="14" fill="{on}" opacity=".92">{escape(l)}</text>'
        for i, l in enumerate(lines)
    )
    body = f"""
<defs>
  <clipPath id="card"><rect width="{TILE_W}" height="{TILE_H}" rx="14"/></clipPath>
  <clipPath id="slot"><rect x="0" y="62" width="{TILE_W}" height="62"/></clipPath>
  <linearGradient id="gl" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>
    <stop offset=".5" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>
<g class="ti" {d(delay)}>
  <g clip-path="url(#card)">
    <rect width="{TILE_W}" height="{TILE_H}" fill="{color}"/>
    <circle class="rg" {d(delay + 0.5)} cx="{TILE_W - 40}" cy="{TILE_H - 40}" r="60" fill="none" stroke="{on}" stroke-opacity=".5" stroke-width="2"/>
  </g>
  <text class="sl" {d(delay + 0.35)} x="24" y="38" font-family="{MONO}" font-size="12" letter-spacing="1.2" fill="{on}">{label}</text>
  <g class="ai" {d(delay + 0.5)}><text class="n" style="animation-delay:{delay + 1.3:.2f}s" x="250" y="38" font-family="{MONO}" font-size="14" fill="{on}">&#8594;</text></g>
  <g clip-path="url(#slot)"><g class="ro" {d(delay + 0.45)}>
    {count_up(num, word, 22, 112, f'font-family="{SERIF}" font-size="44" fill="{on}"', delay + 0.45)}
  </g></g>
  {blurb_svg}
</g>
"""
    write(f"{name}.svg", svg(TILE_W, TILE_H, body, ["serif", "serif-i", "sans", "mono"],
                             f"{label}: {num} {word}. {blurb}", left=4 * pos, right=8 - 4 * pos))


# ---- 3 · activity (monthly bars) ------------------------------------------------
def activity(data):
    h = 340
    monthly = data.get("monthly", [])[-12:]
    if not monthly:
        monthly = [{"month": "2026-01", "total": 0}]
    best = max(monthly[:-1] or monthly, key=lambda m: m["total"])
    top = max(1, best["total"])
    x0, x1, base, maxh, gap = 40, 600, 292, 140, 10
    bw = (x1 - x0 - gap * (len(monthly) - 1)) / len(monthly)
    bars = []
    for i, m in enumerate(monthly):
        partial = i == len(monthly) - 1
        is_best = m is best and m["total"] > 0
        bh = max(4, round(m["total"] / top * maxh))
        x = x0 + i * (bw + gap)
        fill = TECH if is_best else ("#c9c9c4" if partial else INK)
        try:
            label = datetime.date.fromisoformat(m["month"] + "-01").strftime("%b")
        except Exception:
            label = m["month"][-2:]
        bars.append(
            f'<rect class="g" style="animation-delay:{0.3 + i * 0.04:.2f}s" x="{x:.1f}" y="{base - bh}" '
            f'width="{bw:.1f}" height="{bh}" rx="4" fill="{fill}"><title>{label}: {m["total"]:,}</title></rect>'
            f'<text class="f" style="animation-delay:{0.3 + i * 0.04:.2f}s" x="{x + bw / 2:.1f}" y="{base + 22}" '
            f'text-anchor="middle" font-family="{MONO}" font-size="11" fill="{MUTED}">{label}</text>'
        )
        if is_best:
            bars.append(
                f'<text class="p" style="animation-delay:.9s" x="{x + bw / 2:.1f}" y="{base - bh - 10}" '
                f'text-anchor="middle" font-family="{MONO}" font-size="11" fill="{TECH}">{m["total"]:,}</text>'
            )
    cs = data.get("current_streak", {}).get("length", 0)
    ls = data.get("longest_streak", {}).get("length", 0)
    streak_note = "current streak, and the longest" if cs >= ls else f"current streak, longest {ls}"
    total_days = len(data.get("days", [])) or 365
    stats = [
        (f'{cs} <tspan font-style="italic">days</tspan>', streak_note),
        (f'{data.get("active_days", 0)}<tspan fill="#8e8e93"> / {total_days}</tspan>', "days with a commit"),
        (f'{data.get("best_day", {}).get("count", 0)}', "on the busiest day"),
    ]
    side = []
    for i, (big, small) in enumerate(stats):
        y = 104 + i * 92
        side.append(
            f'<g class="r" {d(0.5 + i * 0.1)}>'
            f'<text x="650" y="{y}" font-family="{SERIF}" font-size="40" fill="{INK}">{big}</text>'
            f'<text x="650" y="{y + 24}" font-family="{SANS}" font-size="13" fill="{MUTED}">{small}</text></g>'
        )
        if i < 2:
            side.append(f'<rect class="f" {d(0.5)} x="650" y="{y + 44}" width="190" height="1" fill="{RULE}"/>')
    tot = data.get("total_contributions", 0)
    body = f"""
<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>
<text class="f" {d(0)} x="40" y="58" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{MUTED}">THE LAST 12 MONTHS ON GITHUB</text>
<text class="r" {d(0.1)} x="38" y="114" font-family="{SERIF}" font-size="52" fill="{INK}">{tot:,} <tspan font-style="italic">contributions</tspan></text>
{''.join(bars)}
{''.join(side)}
"""
    write("activity.svg", svg(W, h, body, ["serif", "serif-i", "sans", "mono"],
                              f'{tot:,} contributions in the last year, {cs}-day streak'))


# ---- 4 · project cards -------------------------------------------------------
REPO_W, REPO_H = 880 / 3 - 8, 232
GITHUB = "https://github.com/SdThakur/"

# (card file key, display name, repo slug, description, proof point, stack chips, accent, live?)
PROJECT_GROUPS = [
    ("ai", "AI", "engineering", [
        ("LLM-Gateway", "LLM Gateway", "Service",
         "FastAPI gateway in front of an LLM: SSE streaming, rate limits, response cache, fallback model.",
         "p95 first token 127-162 ms", ["FastAPI", "asyncio", "SSE"], TECH, False),
        ("Hybrid-RAG", "Hybrid RAG", "RAG",
         "BM25 written from scratch, fused with dense embeddings via RRF, cited answers, benchmarked.",
         "SciFact hit@10: 0.979", ["Python", "BGE", "Claude API"], TECH, False),
        ("KidneyAI", "KidneyAI", "KidneyDiseaseClassification",
         "CT-scan classifier on VGG16 transfer learning, DVC pipeline, MLflow tracking, Grad-CAM in Flask.",
         "96.8% val accuracy", ["TensorFlow", "DVC", "MLflow"], TECH, False),
    ]),
    ("backend", "Backend", "services", [
        ("CivicFix", "CivicFix", "CivicFix",
         "311 dispatch platform: 202-async report intake, Celery triage worker, Gemini Vision classification.",
         "100 m PostGIS dedup", ["FastAPI", "PostGIS", "Next.js"], STUDIO, True),
        ("PunchList", "PunchList Pro", "CMSC-447-Project",
         "Construction punch-list app: pins on floor plans, role-scoped API, offline queue, full audit log.",
         "primary dev · team of 3", ["FastAPI", "Postgres", "React"], STUDIO, True),
        ("RAG-Pipeline", "RAG-Pipeline", "RAG-Pipeline",
         "Document Q&A API: async ingestion with status polling, hybrid search, cited Gemini answers.",
         "44 pytest tests", ["FastAPI", "SQLite", "Streamlit"], STUDIO, False),
    ]),
    ("systems", "Systems", "in C", [
        ("Task-Scheduler", "TaskScheduler", "TaskScheduler",
         "Priority scheduler built twice: POSIX user space and a Linux kernel module, with deadlock detection.",
         "aging stops starvation", ["C", "kthreads", "pthreads"], LEARN, False),
        ("MEMEFS", "MEMEFS", "Multimedia-Embedded-Memory-Encapsulation-File-System",
         "FAT-style filesystem mounted with FUSE 3: redundant superblock and FAT, big-endian on-disk format.",
         "128 KB image · 256 blocks", ["C", "FUSE 3"], LEARN, False),
        ("Connect-Four", "Connect-Four LKM", "Connect-Four-Kernel-Module",
         "Linux character device /dev/fourinarow with a kernel-side AI opponent and mutex-guarded state.",
         "kernel 6.4+ ready", ["C", "Linux kernel"], LEARN, False),
    ]),
]

LIVE_GREEN = "#16a34a"


def repo_card(i, key, name, desc, proof, stack, color, live, base):
    delay = base + i * 0.12
    lines = wrap(desc, 33)
    if len(lines) > 4:
        raise SystemExit(f"{name}: description wraps to {len(lines)} lines, keep it to 4")
    badge = ""
    if live:
        badge = (f'<rect x="{REPO_W - 74}" y="22" width="52" height="22" rx="11" fill="#ffffff" stroke="{RULE}"/>'
                 f'<circle class="live" cx="{REPO_W - 61}" cy="33" r="3.5" fill="{LIVE_GREEN}"/>'
                 f'<text x="{REPO_W - 52}" y="37" font-family="{MONO}" font-size="11" fill="{INK}">LIVE</text>')
    else:
        badge = (f'<text class="nu" x="{REPO_W - 36}" y="39" font-family="{MONO}" font-size="15" '
                 f'fill="{MUTED}">&#8599;</text>')
    chips, x = [], 24
    for label in stack:
        c, w = chip(x, REPO_H - 46, label, INK, "#ffffff", stroke=RULE)
        chips.append(c)
        x += w + 6
    body = f"""
<defs><clipPath id="rc"><rect width="{REPO_W}" height="{REPO_H}" rx="14"/></clipPath></defs>
<g clip-path="url(#rc)"><rect width="{REPO_W}" height="{REPO_H}" fill="{PAPER}"/>
<rect width="{REPO_W}" height="4" fill="{color}"/></g>
<g class="r" {d(delay)}>
  <rect x="24" y="28" width="9" height="9" rx="2" fill="{color}"/>
  <text x="42" y="38" font-family="{SANS}" font-weight="600" font-size="18" fill="{INK}">{escape(name)}</text>
  {badge}
  {text_lines(24, 72, lines, 21, f'font-family="{SANS}" font-size="14" fill="{INK_SOFT}"')}
  <text x="24" y="{REPO_H - 62}" font-family="{MONO}" font-size="12" fill="{color if color != LEARN else "#9a6b00"}">&#8594; {escape(proof)}</text>
  {''.join(chips)}
</g>
"""
    label = f"{name}: {desc} {proof}. Built with {', '.join(stack)}." + (" Live demo available." if live else "")
    write(f"repo-{key}.svg", svg(REPO_W, REPO_H, body, ["sans", "sans-b", "mono"], label,
                                 left=4 * i, right=8 - 4 * i))


def section_title(slug, text, italic, theme, delay=0):
    fg = "#e6edf3" if theme == "dark" else INK
    body = (
        f'<text class="r" {d(delay)} x="2" y="46" font-family="{SERIF}" font-size="34" fill="{fg}">{escape(text)} '
        f'<tspan font-style="italic">{escape(italic)}</tspan></text>'
    )
    write(f"title-{slug}-{theme}.svg", svg(W, 64, body, ["serif", "serif-i"], f"{text} {italic}", bottom=0))


# ---- 4c · now building ---------------------------------------------------------
NOW = {
    "name": "SoundRoute",
    "tagline": "Home isn't 23 minutes away. It's eight songs away.",
    "blurb": ["A web app that slices your Mapbox route into songs and paints",
              "each one onto the road. Skip a track and the road ahead recolors."],
    "proof": "20 test files · CI green · live preview",
    "stack": ["React 19", "TypeScript", "Mapbox GL", "Supabase", "Cloudflare Workers"],
    "url": "soundroute.tsatya487.workers.dev",
}
SONG_COLORS = [TECH, STUDIO, LEARN, "#16a34a", "#8b5cf6", "#0ea5e9", "#f97316", "#ec4899"]
SONG_LENGTHS = [14, 11, 13, 10, 15, 12, 9, 16]  # share of the route each song covers


def now_building():
    h = 268
    road = "M 572 222 C 650 222, 628 150, 700 150 S 800 168, 806 116 S 742 58, 822 40"
    segs, start = [], 0
    for i, (ln, col) in enumerate(zip(SONG_LENGTHS, SONG_COLORS)):
        segs.append(
            f'<path class="f" style="animation-delay:{0.5 + i * 0.12:.2f}s" d="{road}" pathLength="100" fill="none" '
            f'stroke="{col}" stroke-width="10" stroke-dasharray="{ln - 0.6} {100 - ln + 0.6}" '
            f'stroke-dashoffset="{-start}"/>'
        )
        start += ln
    chips, x = [], 42
    for label in NOW["stack"]:
        c, w = chip(x, 200, label, INK, "#ffffff", stroke=RULE)
        chips.append(c)
        x += w + 6
    body = f"""
<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>
<g class="f" {d(0)}>
  <circle cx="47" cy="44" r="4" fill="{LIVE_GREEN}"/>
  <text x="58" y="48" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{MUTED}">NOW BUILDING · PREVIEW</text>
</g>
<g class="r" {d(0.1)}>
  <text x="40" y="102" font-family="{SERIF}" font-size="52" fill="{INK}">{NOW["name"]}</text>
  <text x="42" y="132" font-family="{SERIF}" font-style="italic" font-size="21" fill="{INK_SOFT}">{escape(NOW["tagline"])}</text>
</g>
<g class="r" {d(0.25)}>
  {text_lines(42, 162, NOW["blurb"], 19, f'font-family="{SANS}" font-size="14" fill="{INK_SOFT}"')}
</g>
<g class="f" {d(0.4)}>{''.join(chips)}</g>
<g class="f" {d(0.45)}>
  <text x="42" y="248" font-family="{MONO}" font-size="12" fill="{TECH}">&#8594; {escape(NOW["proof"])}</text>
  <text x="{W - 42}" y="248" text-anchor="end" font-family="{MONO}" font-size="12" fill="{INK}">{NOW["url"]} &#8599;</text>
</g>
<path d="{road}" fill="none" stroke="{PAPER_DEEP}" stroke-width="18" stroke-linecap="round"/>
{''.join(segs)}
<g class="p" {d(1.5)}>
  <circle cx="572" cy="222" r="7" fill="{INK}"/><circle cx="572" cy="222" r="3" fill="#ffffff"/>
  <path d="M822 40 m0 -22 a10 10 0 0 1 10 10 c0 8 -10 16 -10 16 s-10 -8 -10 -16 a10 10 0 0 1 10 -10 z" fill="{INK}"/>
  <circle cx="822" cy="28" r="3.5" fill="#ffffff"/>
  <text x="836" y="64" font-family="{MONO}" font-size="11" fill="{MUTED}">home</text>
  <text x="600" y="92" font-family="{MONO}" font-size="11" fill="{MUTED}">23 min = 8 songs</text>
</g>
"""
    alt = (f'Now building: {NOW["name"]}. {NOW["tagline"]} {" ".join(NOW["blurb"])} '
           f'Built with {", ".join(NOW["stack"])}. {NOW["proof"]}. Live preview at {NOW["url"]}.')
    write("now-building.svg", svg(W, h, body, ["serif", "serif-i", "sans", "mono"], alt))



# ---- 4b · toolbox -------------------------------------------------------------
TOOLBOX = [
    ("LANGUAGES", INK, ["Python", "C", "TypeScript", "JavaScript", "SQL", "Bash"]),
    ("AI & LLMS", TECH, ["Claude API", "Gemini API", "RAG", "BM25 + RRF", "embeddings", "TensorFlow", "MLflow"]),
    ("BACKEND & DATA", STUDIO, ["FastAPI", "PostgreSQL", "PostGIS", "SQLAlchemy", "Celery", "Supabase", "REST", "JWT"]),
    ("SYSTEMS", "#d9a400", ["Linux kernel modules", "FUSE 3", "pthreads", "kthreads", "POSIX", "Make"]),
    ("SHIPPING", MUTED, ["Docker", "GitHub Actions", "Vercel", "pytest", "Git"]),
]


def toolbox():
    row_h, top = 40, 104
    h = top + len(TOOLBOX) * row_h + 20
    rows = []
    for i, (label, color, items) in enumerate(TOOLBOX):
        y = top + i * row_h
        dl = 0.4 + i * 0.1
        parts = [f'<rect x="42" y="{y + 7}" width="8" height="8" rx="2" fill="{color}"/>'
                 f'<text x="60" y="{y + 15}" font-family="{MONO}" font-size="11" letter-spacing="1" fill="{MUTED}">{escape(label)}</text>']
        x = 210
        for item in items:
            c, w = chip(x, y, item, INK, "#ffffff", stroke=RULE, size=12, h=24)
            parts.append(c)
            x += w + 8
        if x > W - 30:
            raise SystemExit(f"toolbox row {label} overflows ({x:.0f}px)")
        rows.append(f'<g class="sl" {d(dl)}>{"".join(parts)}</g>')
        if i < len(TOOLBOX) - 1:
            rows.append(f'<rect class="f" {d(dl)} x="42" y="{y + row_h - 8}" width="{W - 84}" height="1" fill="{RULE}"/>')
    body = f"""
<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>
<text class="r" {d(0.2)} x="42" y="62" font-family="{SERIF}" font-size="34" fill="{INK}">The <tspan font-style="italic">toolbox</tspan></text>
<text class="f" {d(0.2)} x="{W - 42}" y="60" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{MUTED}">USED IN SHIPPED PROJECTS</text>
{''.join(rows)}
"""
    alt = "Toolbox. " + " ".join(f"{l.title()}: {', '.join(it)}." for l, _, it in TOOLBOX)
    write("toolbox.svg", svg(W, h, body, ["serif", "serif-i", "mono"], alt))


# ---- 5 · blue contribution graph -----------------------------------------------
BLUE = [PAPER_DEEP, "#c8d3ff", "#94a8ff", "#6280ff", TECH, "#1a3be0"]


def level_for(c):
    return 0 if c == 0 else 1 if c <= 5 else 2 if c <= 15 else 3 if c <= 30 else 4 if c <= 50 else 5


def heatmap(data):
    days = data.get("days", [])
    if not days:
        return
    first = datetime.date.fromisoformat(days[0]["date"])
    lead = (first.weekday() + 1) % 7
    cell, step, gx, gy = 12, 15, 44, 96
    cols, months, seen = {}, [], set()
    for i, day in enumerate(days):
        k = i + lead
        col, row = divmod(k, 7)
        date = datetime.date.fromisoformat(day["date"])
        if date.day <= 7 and (date.year, date.month) not in seen and row == 0:
            seen.add((date.year, date.month))
            months.append((col, date.strftime("%b")))
        c = day["count"]
        cols.setdefault(col, []).append(
            f'<rect x="{gx + col * step}" y="{gy + row * step}" '
            f'width="{cell}" height="{cell}" rx="3" fill="{BLUE[level_for(c)]}"/>'
        )
    cells = [f'<g class="f" style="animation-delay:{0.15 + col * 0.012:.3f}s;animation-duration:.4s">{"".join(r)}</g>'
             for col, r in sorted(cols.items())]
    ncols = (len(days) + lead + 6) // 7
    right = gx + ncols * step - 3
    labels = "".join(
        f'<text x="{gx + col * step}" y="{gy + 7 * step + 16}" font-family="{MONO}" font-size="11" fill="{MUTED}">{m}</text>'
        for col, m in months if col < ncols - 12
    )
    legend_x = right - len(BLUE) * 14
    legend = "".join(
        f'<rect x="{legend_x + i * 14}" y="{gy + 7 * step + 6}" width="11" height="11" rx="2.5" fill="{c}"/>'
        for i, c in enumerate(BLUE)
    )
    h = gy + 7 * step + 44
    tot = data.get("total_contributions", 0)
    body = f"""
<rect width="{W}" height="{h}" rx="14" fill="{PAPER}"/>
<text class="r" {d(0)} x="42" y="62" font-family="{SERIF}" font-size="34" fill="{INK}">Every day, <tspan font-style="italic" fill="{TECH}">in blue</tspan></text>
<text class="f" {d(0)} x="{right}" y="60" text-anchor="end" font-family="{MONO}" font-size="12" letter-spacing="1" fill="{MUTED}">REFRESHED DAILY</text>
{''.join(cells)}
<g class="f" {d(0.5)}>{labels}
<text x="{legend_x - 8}" y="{gy + 7 * step + 16}" text-anchor="end" font-family="{MONO}" font-size="11" fill="{MUTED}">less</text>
{legend}
<text x="{legend_x + len(BLUE) * 14 + 2}" y="{gy + 7 * step + 16}" font-family="{MONO}" font-size="11" fill="{MUTED}">more</text></g>
"""
    write("heatmap.svg", svg(W, h, body, ["serif", "serif-i", "mono"],
                             f'Contribution graph: {tot:,} contributions in the last year'))


if __name__ == "__main__":
    if os.path.exists(DATA):
        with open(DATA) as f:
            data = json.load(f)
    else:
        data = {"days": [], "total_contributions": 0, "current_streak": {"length": 0}, "longest_streak": {"length": 0}}

    hero()
    tile("ai", "AI ENGINEERING", TECH, "#ffffff", "3", "AI projects",
         "LLM gateway, hybrid RAG with a benchmark, and a CT-scan classifier.", 0.1, 0)
    tile("backend", "BACKEND", STUDIO, "#ffffff", "5", "services",
         "FastAPI, PostgreSQL & PostGIS, Celery, Socket.IO, Docker. Two live on Vercel.", 0.2, 1)
    tile("systems", "SYSTEMS", LEARN, INK, "3", "C projects",
         "Kernel-module scheduler, FUSE filesystem, and a Linux character device.", 0.3, 2)
    activity(data)
    now_building()
    toolbox()
    for slug, text, italic, projects in PROJECT_GROUPS:
        for theme in ("dark", "light"):
            section_title(slug, text, italic, theme)
        for i, (key, name, _repo, desc, proof, stack, color, live) in enumerate(projects):
            repo_card(i, key, name, desc, proof, stack, color, live, base=0.1)
    heatmap(data)
