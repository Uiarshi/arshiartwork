#!/usr/bin/env python3
"""Generates the monochrome SVG assets for github.com/Uiarshi.

Static lettering is converted to outlines with Space Grotesk so it renders
identically everywhere. The "magic" layer adds self-running CSS / SMIL motion:
twinkling stars, orbiting dots, a shooting star, rising dust, card sheen and a
typewriter strip. All motion is pure SVG (no scripts, no external requests) so
it works inside GitHub README images; the CSS animations are paused under
prefers-reduced-motion.

Usage:  pip install fonttools brotli
        python tools/gen.py
Output: ../assets/{banner,typing,card-safhe,card-dashto,card-salam,card-sialk,footer}.svg
"""
import math
import os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')
OUT = os.path.join(os.path.dirname(HERE), 'assets')
os.makedirs(OUT, exist_ok=True)

INK = '#050505'
PAPER = '#f1eee7'


class Face:
    def __init__(self, filename):
        self.font = TTFont(os.path.join(FONTS, filename))
        self.cmap = self.font.getBestCmap()
        self.gs = self.font.getGlyphSet()
        self.upm = self.font['head'].unitsPerEm
        self.hmtx = self.font['hmtx']

    def layout(self, text, size, tracking=0.0):
        scale = size / self.upm
        adv = []
        for c in text:
            g = self.cmap.get(ord(c))
            adv.append(self.hmtx[g][0] * scale if g else 0.0)
        total = sum(adv) + tracking * size * max(0, len(text) - 1)
        return adv, total, scale

    def width(self, text, size, tracking=0.0):
        return self.layout(text, size, tracking)[1]

    def glyph_paths(self, text, x, y, size, tracking=0.0, anchor='start'):
        """Returns (list of (d, pen_x), baseline_y, total_width)."""
        adv, total, scale = self.layout(text, size, tracking)
        if anchor == 'middle':
            x -= total / 2
        elif anchor == 'end':
            x -= total
        pen_x = x
        parts = []
        for c, a in zip(text, adv):
            g = self.cmap.get(ord(c))
            if g and c != ' ':
                pen = SVGPathPen(self.gs)
                self.gs[g].draw(pen)
                d = pen.getCommands()
                if d.strip():
                    parts.append((d, pen_x))
            pen_x += a + tracking * size
        return parts, y, total


BOLD = Face('space-grotesk-700.woff2')
MID = Face('space-grotesk-500.woff2')


def text_group(face, text, x, y, size, *, tracking=0.0, anchor='start', fill=PAPER,
               fill_opacity=1.0, id=None, extra='', stroke=None, stroke_opacity=1.0,
               stroke_width=None, stroke_width_px=None):
    """stroke_width is in font units; stroke_width_px is the visible width after scaling."""
    parts, yy, total = face.glyph_paths(text, x, y, size, tracking, anchor)
    scale = size / face.upm
    gid = f' id="{id}"' if id else ''
    attrs = [f'fill="{fill}"', f'fill-opacity="{fill_opacity}"']
    if stroke:
        attrs.append(f'stroke="{stroke}"')
        attrs.append(f'stroke-opacity="{stroke_opacity}"')
        if stroke_width_px is not None:
            sw = stroke_width_px / scale
        elif stroke_width is not None:
            sw = stroke_width
        else:
            sw = 2.0
        attrs.append(f'stroke-width="{sw:.2f}"')
        attrs.append('stroke-linejoin="round"')
    if extra:
        attrs.append(extra)
    out = [f'<g{gid} {" ".join(attrs)}>']
    for d, px in parts:
        out.append(
            f'<path transform="translate({px:.2f} {yy:.2f}) scale({scale:.5f} -{scale:.5f})" d="{d}"/>')
    out.append('</g>')
    return '\n'.join(out), total


def star(cx, cy, r, fill=PAPER, opacity=1.0, inner=0.3):
    k = r * inner
    d = (f'M{cx:.2f} {cy - r:.2f} L{cx + k:.2f} {cy - k:.2f} L{cx + r:.2f} {cy:.2f} '
         f'L{cx + k:.2f} {cy + k:.2f} L{cx:.2f} {cy + r:.2f} L{cx - k:.2f} {cy + k:.2f} '
         f'L{cx - r:.2f} {cy:.2f} L{cx - k:.2f} {cy - k:.2f} Z')
    return f'<path d="{d}" fill="{fill}" fill-opacity="{opacity}"/>'


def arrow_up_right(cx, cy, size, color, opacity=1.0, width=2.0):
    h = size / 2
    return (f'<g stroke="{color}" stroke-opacity="{opacity}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" fill="none">'
            f'<path d="M{cx - h:.2f} {cy + h:.2f} L{cx + h:.2f} {cy - h:.2f} '
            f'M{cx - h * 0.35:.2f} {cy - h:.2f} H{cx + h:.2f} V{cy + h * 0.35:.2f}"/></g>')


def crop_marks(w, h, inset=16, arm=12, color=PAPER, opacity=0.4, sw=1.4):
    p = []
    for (x, y, dx, dy) in [(inset, inset, 1, 1), (w - inset, inset, -1, 1),
                           (inset, h - inset, 1, -1), (w - inset, h - inset, -1, -1)]:
        p.append(f'M{x + dx * arm} {y} H{x} V{y + dy * arm}')
    return (f'<path d="{" ".join(p)}" stroke="{color}" stroke-opacity="{opacity}" '
            f'stroke-width="{sw}" fill="none"/>')


def tw_star(cx, cy, r, d, dl, opacity=0.9, color=PAPER):
    return f'<g class="tw" style="--d:{d}s;--dl:{dl}s">{star(cx, cy, r, color, opacity)}</g>'


def dust(cx, cy, r, d, dl, dx, color=PAPER):
    return (f'<circle class="dust" cx="{cx}" cy="{cy}" r="{r}" fill="{color}" '
            f'style="--d:{d}s;--dl:{dl}s;--dx:{dx}px"/>')


# --------------------------------------------------------------------------- magic css
BANNER_CSS = """
.tw { animation: tw var(--d, 3.6s) ease-in-out var(--dl, 0s) infinite; }
@keyframes tw { 0%, 100% { opacity: .16; } 50% { opacity: 1; } }
.box { transform-box: view-box; }
.spin48 { animation: spin 90s linear infinite; transform-box: view-box; transform-origin: 178px 150px; }
.spin30 { animation: spin 34s linear infinite reverse; transform-box: view-box; transform-origin: 178px 150px; }
.orbit { animation: spin var(--d, 17s) linear infinite; transform-box: view-box; transform-origin: 178px 150px; }
.orbitRev { animation: spin var(--d, 28s) linear infinite reverse; transform-box: view-box; transform-origin: 178px 150px; }
@keyframes spin { to { transform: rotate(360deg); } }
.ping { animation: ping var(--d, 3.4s) ease-out var(--dl, 0s) infinite; transform-box: view-box; transform-origin: 178px 150px; opacity: 0; }
@keyframes ping { 0% { transform: scale(.45); opacity: .7; } 65%, 100% { transform: scale(2.2); opacity: 0; } }
.dust { animation: dust var(--d, 12s) linear var(--dl, 0s) infinite; opacity: 0; }
@keyframes dust { 0% { transform: translate(0, 26px); opacity: 0; } 16% { opacity: .65; } 70% { opacity: .4; } 100% { transform: translate(var(--dx, 12px), -56px); opacity: 0; } }
.shoot { animation: shoot 9.5s cubic-bezier(.3, 0, .55, 1) infinite; opacity: 0; }
@keyframes shoot { 0%, 56% { transform: translate(1218px, 30px) rotate(-4deg); opacity: 0; } 59% { opacity: 1; } 72% { transform: translate(884px, 56px) rotate(-4deg); opacity: .95; } 74%, 100% { transform: translate(852px, 59px) rotate(-4deg); opacity: 0; } }
.scan { animation: scan 7.5s cubic-bezier(.4, 0, .2, 1) infinite; opacity: 0; }
@keyframes scan { 0%, 8% { transform: translateX(0); opacity: 0; } 14% { opacity: 1; } 46% { transform: translateX(824px); opacity: 0; } 100% { transform: translateX(824px); opacity: 0; } }
.echo { animation: echo 6.4s ease-in-out infinite; }
@keyframes echo { 0%, 100% { opacity: .9; } 50% { opacity: .42; } }
.spinR { animation: spin 80s linear infinite; transform-box: view-box; transform-origin: 1092px 150px; }
@media (prefers-reduced-motion: reduce) { .tw, .spin48, .spin30, .orbit, .orbitRev, .ping, .dust, .shoot, .scan, .echo, .spinR { animation: none !important; } }
"""


def magic_reticle(cx, cy, k=2.95):
    """Animated reticle mark, drawn directly in banner coordinates."""
    out = []
    # expanding sonar rings from the centre
    out.append(f'<circle class="ping" cx="{cx}" cy="{cy}" r="42" fill="none" stroke="{PAPER}" '
               f'stroke-width="1.3" vector-effect="non-scaling-stroke" style="--d:3.6s;--dl:0s"/>')
    out.append(f'<circle class="ping" cx="{cx}" cy="{cy}" r="42" fill="none" stroke="{PAPER}" '
               f'stroke-width="1.3" vector-effect="non-scaling-stroke" style="--d:3.6s;--dl:-1.8s"/>')
    # solid outer ring
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{21.5 * k:.1f}" fill="none" stroke="{PAPER}" stroke-width="{2.2 * k:.2f}"/>')
    # slowly counter-rotating dashed ring
    out.append(f'<g class="spin30"><circle cx="{cx}" cy="{cy}" r="{12.5 * k:.1f}" fill="none" stroke="{PAPER}" '
               f'stroke-width="{1.4 * k:.2f}" stroke-dasharray="{1.5 * k:.1f} {5 * k:.1f}" stroke-linecap="round"/></g>')
    # four ticks
    for sx, sy in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
        x1, y1 = cx + sx * 21.5 * k, cy + sy * 21.5 * k
        x2, y2 = cx + sx * 29.5 * k, cy + sy * 29.5 * k
        out.append(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="{PAPER}" '
                   f'stroke-width="{2.2 * k:.2f}" stroke-linecap="round"/>')
    # centre dot
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{4.8 * k:.1f}" fill="{PAPER}"/>')
    return '\n  '.join(out)


def magic_rings(cx, cy):
    """Rotating outer rings, ticks and orbiting sparks around the reticle."""
    ticks = []
    for i in range(12):
        a = math.radians(i * 30)
        x1, y1 = cx + 120 * math.cos(a), cy + 120 * math.sin(a)
        x2, y2 = cx + 127 * math.cos(a), cy + 127 * math.sin(a)
        ticks.append(f'M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}')
    out = []
    # slow forward ring with 12 dial ticks
    out.append(f'<g class="spin48"><circle cx="{cx}" cy="{cy}" r="131" fill="none" stroke="{PAPER}" '
               f'stroke-opacity=".26" stroke-width="1.3" stroke-dasharray="1 9" stroke-linecap="round"/>'
               f'<path d="{" ".join(ticks)}" stroke="{PAPER}" stroke-opacity=".3" stroke-width="1.4" stroke-linecap="round"/></g>')
    # counter-rotating dashed halo
    out.append(f'<g class="spin30"><circle cx="{cx}" cy="{cy}" r="99" fill="none" stroke="{PAPER}" '
               f'stroke-opacity=".18" stroke-width="1.3" stroke-dasharray="3 9" stroke-linecap="round"/></g>')
    # orbiting star + companion dot on r = 116
    out.append(f'<g class="orbit" style="--d:17s">{star(cx + 116, cy, 4.6, PAPER, 0.95)}'
               f'<circle cx="{cx - 116}" cy="{cy}" r="1.6" fill="{PAPER}" fill-opacity=".6"/></g>')
    # second, slower spark on r = 131 going the other way
    out.append(f'<g class="orbitRev" style="--d:28s"><circle cx="{cx}" cy="{cy - 131}" r="2.2" fill="{PAPER}" fill-opacity=".75"/></g>')
    return '\n  '.join(out)


# --------------------------------------------------------------------------- banner
def banner():
    W, H = 1280, 300
    name_size, name_track = 222, -0.01
    name_x, name_y = 318, 232
    name_parts, ny, name_w = BOLD.glyph_paths('ARSHI', 0, 0, name_size, name_track)
    s = name_size / BOLD.upm
    name_paths = '\n'.join(
        f'<path transform="translate({px:.2f} 0) scale({s:.5f} -{s:.5f})" d="{d}"/>' for d, px in name_parts)

    overline, _ = text_group(BOLD, '@UIARSHI', 341, 60, 14.5, tracking=0.34, fill=PAPER, fill_opacity=0.62)
    tag_a, wa = text_group(BOLD, 'WEB DEVELOPER', 318, 278, 13.5, tracking=0.26, fill=PAPER, fill_opacity=0.82)
    tag_b, wb = text_group(MID, 'SAFHE · DASHTO · REACT · TYPESCRIPT · SALAM', 318 + wa + 24, 278, 13.5,
                           tracking=0.2, fill=PAPER, fill_opacity=0.5)
    vertical, _ = text_group(MID, 'REACT · TYPESCRIPT · SALAM', 0, 0, 11, tracking=0.28, fill=PAPER,
                             fill_opacity=0.36)

    grid = []
    for gx in range(80, W, 80):
        grid.append(f'M{gx} 0V{H}')
    for gy in range(60, H, 60):
        grid.append(f'M0 {gy}H{W}')

    # twinkling stars (cx, cy, radius, duration, delay, opacity)
    twinkles = [
        (1210, 62, 5.2, 3.8, -1.2, 0.95), (1004, 96, 3.8, 4.6, -2.6, 0.9),
        (1146, 104, 3.0, 3.1, -0.4, 0.85), (1068, 232, 4.4, 5.2, -3.4, 0.9),
        (1228, 190, 3.0, 4.0, -2.0, 0.85), (944, 44, 3.4, 3.4, -1.6, 0.8),
        (616, 40, 3.2, 4.4, -0.8, 0.8), (742, 28, 2.6, 3.6, -2.2, 0.75),
        (72, 60, 3.2, 4.2, -1.0, 0.8), (62, 246, 2.8, 3.3, -2.4, 0.7),
        (1040, 182, 2.4, 4.8, -0.5, 0.7), (900, 264, 2.6, 3.9, -1.8, 0.7),
        (324, 54.8, 6.5, 4.4, -0.3, 0.95), (1150, 42, 2.4, 3.7, -1.4, 0.7),
        (980, 34, 2.2, 5.0, -3.0, 0.7),
    ]
    twinkle_svg = '\n  '.join(tw_star(*t) for t in twinkles)

    # rising dust (cx, cy, r, duration, delay, drift)
    dusts = [
        (1015, 242, 1.7, 12.5, -2, 14), (1070, 168, 1.4, 14, -7, -10), (1152, 258, 2.0, 11, -5, 16),
        (958, 118, 1.5, 15, -10, -8), (1198, 40, 1.6, 13, -4, 10), (1224, 146, 1.4, 16, -9, -12),
        (1040, 70, 1.5, 12, -6, 9), (146, 252, 1.8, 13, -3, 12), (242, 42, 1.4, 14, -8, -9),
        (58, 118, 1.5, 15, -1, 10), (292, 250, 1.5, 12.5, -5.5, 8), (700, 40, 1.4, 13, -2.5, -7),
        (1130, 36, 1.5, 14, -6.5, -9), (996, 276, 1.3, 11.5, -4.5, 8), (1236, 96, 1.3, 13.5, -8.5, 6),
    ]
    dust_svg = '\n  '.join(dust(*p) for p in dusts)

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="Arshi — @Uiarshi · Web developer">
<defs>
  <radialGradient id="glow" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(150 20) rotate(47) scale(640 540)">
    <stop stop-color="{PAPER}" stop-opacity=".17"/>
    <stop offset="1" stop-color="{PAPER}" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="streak" x1="0" y1="0" x2="86" y2="0" gradientUnits="userSpaceOnUse">
    <stop stop-color="{PAPER}" stop-opacity=".95"/>
    <stop offset=".3" stop-color="{PAPER}" stop-opacity=".45"/>
    <stop offset="1" stop-color="{PAPER}" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="scan" x1="0" y1="0" x2="1" y2="0">
    <stop stop-color="{PAPER}" stop-opacity="0"/>
    <stop offset=".5" stop-color="{PAPER}" stop-opacity=".95"/>
    <stop offset="1" stop-color="{PAPER}" stop-opacity="0"/>
  </linearGradient>
  <clipPath id="clip"><rect width="{W}" height="{H}" rx="22"/></clipPath>
  <g id="name">{name_paths}</g>
  <style>{BANNER_CSS}</style>
</defs>
<g clip-path="url(#clip)">
  <rect width="{W}" height="{H}" fill="#060606"/>
  <rect width="{W}" height="{H}" fill="url(#glow)"/>
  <path d="{' '.join(grid)}" stroke="{PAPER}" stroke-opacity=".04" stroke-width="1"/>
  <circle cx="178" cy="150" r="116" stroke="{PAPER}" stroke-opacity=".1" stroke-width="1.2"/>
  <path d="M178 34 A116 116 0 0 1 260.1 65" stroke="{PAPER}" stroke-opacity=".6" stroke-width="2.2" stroke-linecap="round"/>
  {magic_rings(178, 150)}
  {magic_reticle(178, 150)}
  {overline}
  <g transform="translate({name_x - 7} {name_y + 7})"><g class="echo">
    <use href="#name" xlink:href="#name" fill="none" stroke="{PAPER}" stroke-opacity=".3" stroke-width="1.4"/>
  </g></g>
  <g transform="translate({name_x} {name_y})">
    <use href="#name" xlink:href="#name" fill="{PAPER}"/>
  </g>
  <path d="M318 252H1224" stroke="{PAPER}" stroke-opacity=".2" stroke-width="1.2"/>
  <g class="scan"><rect x="318" y="251.1" width="84" height="1.9" rx=".95" fill="url(#scan)"/></g>
  {tag_a}
  {tag_b}
  <g transform="translate(1244 150) rotate(90)">
    {vertical}
  </g>
  <g class="spinR"><circle cx="1092" cy="150" r="78" stroke="{PAPER}" stroke-opacity=".12" stroke-width="1.2" stroke-dasharray="2 8" stroke-linecap="round"/></g>
  <circle cx="1092" cy="150" r="104" stroke="{PAPER}" stroke-opacity=".08" stroke-width="1.2"/>
  {twinkle_svg}
  {dust_svg}
  <g class="shoot"><path d="M0 0H84" stroke="url(#streak)" stroke-width="1.6" stroke-linecap="round"/>{star(-3, 0, 3.8, PAPER, 0.95)}</g>
  {crop_marks(W, H, 20, 13, PAPER, 0.42)}
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="22" stroke="{PAPER}" stroke-opacity=".15" stroke-width="1.5"/>
</svg>
'''
    open(os.path.join(OUT, 'banner.svg'), 'w', encoding='utf-8').write(svg)
    print('banner name width', round(name_w, 1), 'tag end', round(318 + wa + 24 + wb, 1))


# --------------------------------------------------------------------------- work cards
CARD_CSS = """
.tw { animation: tw var(--d, 4s) ease-in-out var(--dl, 0s) infinite; }
@keyframes tw { 0%, 100% { opacity: .3; } 50% { opacity: 1; } }
.nudge { animation: nudge 2.8s ease-in-out var(--dl, 0s) infinite; }
@keyframes nudge { 0%, 100% { transform: translate(0, 0); } 50% { transform: translate(3px, -3px); } }
.sheen { animation: sheen 7s ease-in-out var(--dl, 0s) infinite; opacity: 0; }
@keyframes sheen { 0%, 55% { transform: translateX(-280px) skewX(-20deg); opacity: 0; } 62% { opacity: .55; } 86%, 100% { transform: translateX(1460px) skewX(-20deg); opacity: 0; } }
.idx { animation: idx 5.6s ease-in-out var(--dl, 0s) infinite; }
@keyframes idx { 0%, 100% { opacity: .66; } 50% { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .tw, .nudge, .sheen, .idx { animation: none !important; } .sheen { opacity: 0 !important; } }
"""

CARDS = [
    dict(file='card-safhe.svg', index='01', overline='LIVE PRODUCT', title='SAFHE',
         desc='Digital menus, QR ordering and payments for cafés and restaurants.',
         tags=['REACT', 'TYPESCRIPT', 'VITE', 'NODE.JS'], link='SAFH.IR'),
    dict(file='card-dashto.svg', index='02', overline='OPEN-WORLD GAME', title='DASHTO',
         desc='A Persian open-world survival game — C++17 core, WebAssembly and Unreal.',
         tags=['C++17', 'WEBASSEMBLY', 'UNREAL'], link='DASHTO.IR'),
    dict(file='card-salam.svg', index='03', overline='PROGRAMMING LANGUAGE', title='SALAM',
         desc='A general-purpose and systems programming language with a built-in DSL.',
         tags=['SALAM', 'OPEN SOURCE', 'DSL'], link='SALAMLANG.IR'),
    dict(file='card-sialk.svg', index='04', overline='PROGRAMMING LANGUAGE', title='SIALK',
         desc='A programming language made for Persian and Arabic speakers.',
         tags=['SIALK', 'PERSIAN & ARABIC', 'C'], link='GITHUB · SIALKLANG'),
]


def card(c, i=0):
    W, H = 1200, 200
    dl = -round(0.9 + i * 1.7, 1)
    ov, _ = text_group(BOLD, c['overline'], 46, 46, 13.5, tracking=0.26, fill=INK, fill_opacity=0.6)
    ttl, tw = text_group(BOLD, c['title'], 46, 112, 54, tracking=-0.02, fill=INK)
    dsc, dw = text_group(MID, c['desc'], 46, 147, 17.5, tracking=0.0, fill=INK, fill_opacity=0.72)
    idx, _ = text_group(BOLD, c['index'], 1156, 104, 84, tracking=-0.04, anchor='end', fill='none',
                        fill_opacity=1.0, stroke=INK, stroke_opacity=0.24, stroke_width_px=1.4,
                        extra=f'class="idx" style="--dl:{dl + 1.1}s"')
    lnk_w = BOLD.width(c['link'], 14.5, 0.16)
    lnk, _ = text_group(BOLD, c['link'], 1138, 146, 14.5, tracking=0.16, anchor='end', fill=INK,
                        fill_opacity=0.9)

    pills = []
    x = 46
    pill_y, pill_h = 160, 26
    for tag in c['tags']:
        size = 11.5
        tw_ = BOLD.width(tag, size, 0.12)
        w_ = tw_ + 22
        pills.append(f'<rect x="{x:.2f}" y="{pill_y}" width="{w_:.2f}" height="{pill_h}" rx="{pill_h/2}" '
                     f'stroke="{INK}" stroke-opacity=".32" stroke-width="1.2"/>')
        t, _ = text_group(BOLD, tag, x + 11, pill_y + 17.1, size, tracking=0.12, fill=INK, fill_opacity=0.74)
        pills.append(t)
        x += w_ + 8
    tags_end = x - 8

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="{c['title']} — {c['overline']}">
<defs>
  <clipPath id="clip"><rect width="{W}" height="{H}" rx="20"/></clipPath>
  <linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0">
    <stop stop-color="#ffffff" stop-opacity="0"/>
    <stop offset=".5" stop-color="#ffffff" stop-opacity=".5"/>
    <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
  </linearGradient>
  <style>{CARD_CSS}</style>
</defs>
<g clip-path="url(#clip)">
  <rect width="{W}" height="{H}" fill="{PAPER}"/>
  <g class="tw" style="--d:4.4s;--dl:-1.2s">{star(46 + 5.5, 41.5, 5.5, INK, 0.85)}</g>
  <g transform="translate(22 0)">{ov}</g>
  {ttl}
  {dsc}
  {''.join(pills)}
  {idx}
  {lnk}
  <g class="nudge" style="--dl:{dl}s">{arrow_up_right(1154 - 4, 141, 12, INK, 0.9, 1.65)}</g>
  {crop_marks(W, H, 18, 11, INK, 0.3, 1.3)}
  <rect class="sheen" x="0" y="-60" width="170" height="320" fill="url(#sheen)" style="--dl:{dl}s"/>
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="20" stroke="{INK}" stroke-opacity=".16" stroke-width="1.5"/>
</svg>
'''
    open(os.path.join(OUT, c['file']), 'w', encoding='utf-8').write(svg)
    print(c['file'], 'title', round(tw, 0), 'desc', round(dw, 0), 'tags_end', round(tags_end, 0),
          'link_w', round(lnk_w, 0), 'desc_end', round(46 + dw, 0))


# --------------------------------------------------------------------------- footer
FOOTER_CSS = """
.tw { animation: tw var(--d, 4s) ease-in-out var(--dl, 0s) infinite; }
@keyframes tw { 0%, 100% { opacity: .3; } 50% { opacity: 1; } }
.glint { animation: glint 5.6s ease-in-out var(--dl, 0s) infinite; opacity: 0; }
@keyframes glint { 0%, 52% { transform: translateX(-80px); opacity: 0; } 60% { opacity: 1; } 88%, 100% { transform: translateX(var(--dist, 300px)); opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .tw, .glint { animation: none !important; } .glint { opacity: 0 !important; } }
"""


def footer():
    W, H = 1200, 68
    label = 'ARSHI · @UIARSHI'
    txt, tw = text_group(BOLD, label, 0, 0, 12.5, tracking=0.34, fill=PAPER, fill_opacity=0.7)
    mid = W / 2
    total_w = tw + 2 * 22 + 2 * 26
    x0 = mid - total_w / 2
    right_start = x0 + total_w + 18
    left_end = x0 - 18
    glint_dist = max(0.0, (W - 48) - right_start - 64)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="Arshi — @Uiarshi">
<defs>
  <linearGradient id="glint" x1="0" y1="0" x2="1" y2="0">
    <stop stop-color="{PAPER}" stop-opacity="0"/>
    <stop offset=".5" stop-color="{PAPER}" stop-opacity=".95"/>
    <stop offset="1" stop-color="{PAPER}" stop-opacity="0"/>
  </linearGradient>
  <style>{FOOTER_CSS}</style>
</defs>
<rect x=".75" y="10.75" width="{W - 1.5}" height="{H - 21.5}" rx="16" fill="#060606" stroke="{PAPER}" stroke-opacity=".15" stroke-width="1.5"/>
<path d="M48 34H{left_end:.2f}" stroke="{PAPER}" stroke-opacity=".18" stroke-width="1.2"/>
<path d="M{right_start:.2f} 34H{W - 48}" stroke="{PAPER}" stroke-opacity=".18" stroke-width="1.2"/>
<rect class="glint" x="{right_start:.2f}" y="33.2" width="64" height="1.6" rx=".8" fill="url(#glint)" style="--dist:{glint_dist:.1f}px"/>
<g class="tw" style="--d:3.8s;--dl:-0.8s">{star(x0 + 13, 34, 7, PAPER, 0.9)}</g>
<g class="tw" style="--d:4.5s;--dl:-2.4s">{star(x0 + total_w - 13, 34, 7, PAPER, 0.9)}</g>
<g class="tw" style="--d:3.2s;--dl:-1.5s">{star(left_end - 26, 34, 2.2, PAPER, 0.75)}</g>
<g class="tw" style="--d:4.1s;--dl:-3.0s">{star(right_start + 30, 34, 2.2, PAPER, 0.75)}</g>
<g transform="translate({x0 + 26 + 22} {34 + 4.4})">{txt}</g>
</svg>
'''
    open(os.path.join(OUT, 'footer.svg'), 'w', encoding='utf-8').write(svg)
    print('footer width', round(tw, 0), 'glint dist', round(glint_dist, 1))


# --------------------------------------------------------------------------- typing strip
TYPING_CSS = """
.tw { animation: tw var(--d, 3.8s) ease-in-out var(--dl, 0s) infinite; }
@keyframes tw { 0%, 100% { opacity: .35; } 50% { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .tw { animation: none !important; } }
"""


def typing():
    W, H = 540, 56
    size = 15.6
    adv = 9.36
    x0 = 76
    base_y = 34.0
    cycle = 24.0
    phrases = [
        'web developer — building Safhe (safh.ir)',
        'React · TypeScript · Vite · Node.js · SQLite',
        'also working on Dashto — open-world game',
        'exploring Salam & Sialk — Persian-first dev',
    ]
    ts, type_dur, tc, cs = 0.15, 1.55, 5.35, 5.5

    clips = []
    groups = []
    for i, phrase in enumerate(phrases):
        esc = phrase.replace('&', '&amp;')
        n = len(phrase)
        step = type_dur / n
        cid = f'tc{i}'

        times = [0.0, ts]
        counts = [0, 0]
        for k in range(1, n):
            times.append(ts + k * step)
            counts.append(k)
        times.append(ts + n * step)
        counts.append(n)
        times.append(tc)
        counts.append(0)
        times.append(cycle)
        counts.append(0)
        kt = ';'.join(f'{(t / cycle):.6f}' for t in times)
        xs = ';'.join(f'{x0 - (n - c) * adv:.2f}' for c in counts)
        cxs = ';'.join(f'{x0 + c * adv:.2f}' for c in counts)

        begin = f'{i * 6}s'
        common = f'dur="{cycle:g}s" begin="{begin}" repeatCount="indefinite" calcMode="discrete"'
        widths = ';'.join(f'{c * adv:.2f}' for c in counts)
        clips.append(
            f'<clipPath id="{cid}"><rect x="{x0}" y="4" width="0" height="48">'
            f'<animate attributeName="width" values="{widths}" keyTimes="{kt}" {common}/>'
            f'</rect></clipPath>')

        op_times = [0.0, ts, tc, cs, cycle]
        op_values = [0, 1, 1, 0, 0]
        op_kt = ';'.join(f'{(t / cycle):.6f}' for t in op_times)
        op_vals = ';'.join(str(v) for v in op_values)

        total_len = n * adv
        groups.append(f'''  <g opacity="0">
    <animate attributeName="opacity" values="{op_vals}" keyTimes="{op_kt}" {common}/>
    <text class="tx" x="{x0}" y="{base_y}" clip-path="url(#{cid})" textLength="{total_len:.1f}" lengthAdjust="spacing">{esc}</text>
    <rect x="{x0}" y="15.5" width="8.5" height="19.5" rx="1.5" fill="{PAPER}">
      <animate attributeName="x" values="{cxs}" keyTimes="{kt}" {common}/>
      <animate attributeName="opacity" values="1;0;1" keyTimes="0;0.5;1" dur="0.92s" repeatCount="indefinite" calcMode="discrete"/>
    </rect>
  </g>''')

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="web developer — building Safhe (safh.ir) · React · TypeScript · Node.js · Salam">
<defs>
  <style>{TYPING_CSS}</style>
  {''.join(clips)}
</defs>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="27" fill="#0b0b0a" stroke="{PAPER}" stroke-opacity=".18" stroke-width="1.5"/>
<g class="tw" style="--d:3.8s;--dl:-0.6s">{star(30, 28, 7, PAPER, 0.9)}</g>
<text class="tx" x="54" y="{base_y}" fill-opacity=".5">$</text>
<style>.tx {{ font: 500 {size}px 'DejaVu Sans Mono', 'SFMono-Regular', Menlo, Consolas, 'Liberation Mono', monospace; fill: {PAPER}; white-space: pre; }}</style>
{''.join(groups)}
<g class="tw" style="--d:4.6s;--dl:-2.2s">{star(W - 26, 28, 3.2, PAPER, 0.6)}</g>
</svg>
'''
    open(os.path.join(OUT, 'typing.svg'), 'w', encoding='utf-8').write(svg)
    print('typing.svg widths', [len(p) for p in phrases])


if __name__ == '__main__':
    banner()
    for i, card_cfg in enumerate(CARDS):
        card(card_cfg, i)
    footer()
    typing()
