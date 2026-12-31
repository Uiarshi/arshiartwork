#!/usr/bin/env python3
"""Generates the monochrome SVG assets for github.com/Uiarshi (banner, cards, footer).
Text is converted to outlines with Space Grotesk so the SVGs render identically everywhere.

Usage:  pip install fonttools brotli
        python tools/gen.py
Output: ../assets/*.svg (banner.svg, card-*.svg, footer.svg)
"""
import os
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')
OUT = os.path.join(os.path.dirname(HERE), 'assets')
os.makedirs(OUT, exist_ok=True)

INK = '#050505'
PAPER = '#f1eee7'
PAPER_RGB = '241,238,231'
INK_RGB = '5,5,5'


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


def reticle(cx, cy, scale, color=PAPER, accent=PAPER):
    """The focus / aperture mark: ring, dashed ring, centre dot and four ticks."""
    return f'''<g transform="translate({cx} {cy}) scale({scale}) translate(-32 -32)" fill="none" stroke="{color}">
  <circle cx="32" cy="32" r="21.5" stroke-width="2.2"/>
  <circle cx="32" cy="32" r="12.5" stroke-width="1.4" stroke-dasharray="1.5 5" stroke-linecap="round"/>
  <circle cx="32" cy="32" r="4.8" fill="{accent}" stroke="none"/>
  <path d="M32 2.5v8.2M32 53.3v8.2M2.5 32h8.2M53.3 32h8.2" stroke-width="2.2" stroke-linecap="round"/>
</g>'''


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


# --------------------------------------------------------------------------- banner
def banner():
    W, H = 1280, 300
    name_size, name_track = 222, -0.01
    name_x, name_y = 318, 232
    # build name as reusable group (outline echo + solid)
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

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="Arshi — @Uiarshi · Web developer">
<defs>
  <radialGradient id="glow" cx="0" cy="0" r="1" gradientUnits="userSpaceOnUse" gradientTransform="translate(150 20) rotate(47) scale(640 540)">
    <stop stop-color="{PAPER}" stop-opacity=".17"/>
    <stop offset="1" stop-color="{PAPER}" stop-opacity="0"/>
  </radialGradient>
  <clipPath id="clip"><rect width="{W}" height="{H}" rx="22"/></clipPath>
  <g id="name">{name_paths}</g>
</defs>
<g clip-path="url(#clip)">
  <rect width="{W}" height="{H}" fill="#060606"/>
  <rect width="{W}" height="{H}" fill="url(#glow)"/>
  <path d="{' '.join(grid)}" stroke="{PAPER}" stroke-opacity=".04" stroke-width="1"/>
  {reticle(178, 150, 2.95)}
  <g stroke="{PAPER}" fill="none">
    <circle cx="178" cy="150" r="116" stroke-opacity=".09"/>
    <circle cx="178" cy="150" r="116" stroke-opacity=".16" stroke-dasharray="2 9" stroke-linecap="round"/>
    <path d="M178 34 A116 116 0 0 1 260.1 65" stroke-opacity=".6" stroke-width="2.2" stroke-linecap="round"/>
  </g>
  {star(324, 54.8, 6.5, PAPER, 0.9)}
  {overline}
  <g transform="translate({name_x - 7} {name_y + 7})" opacity=".85">
    <use href="#name" xlink:href="#name" fill="none" stroke="{PAPER}" stroke-opacity=".3" stroke-width="1.4"/>
  </g>
  <g transform="translate({name_x} {name_y})">
    <use href="#name" xlink:href="#name" fill="{PAPER}"/>
  </g>
  <path d="M318 252H1224" stroke="{PAPER}" stroke-opacity=".2" stroke-width="1.2"/>
  {tag_a}
  {tag_b}
  <g transform="translate(1244 150) rotate(90)">
    {vertical}
  </g>
  {star(1210, 62, 5, PAPER, 0.55)}
  {star(1004, 96, 3.5, PAPER, 0.4)}
  <circle cx="1092" cy="150" r="104" stroke="{PAPER}" stroke-opacity=".08" stroke-width="1.2"/>
  <circle cx="1092" cy="150" r="78" stroke="{PAPER}" stroke-opacity=".12" stroke-width="1.2" stroke-dasharray="2 8" stroke-linecap="round"/>
  {crop_marks(W, H, 20, 13, PAPER, 0.42)}
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="22" stroke="{PAPER}" stroke-opacity=".15" stroke-width="1.5"/>
</svg>
'''
    open(os.path.join(OUT, 'banner.svg'), 'w', encoding='utf-8').write(svg)
    print('banner name width', round(name_w, 1), 'tag end', round(318 + wa + 24 + wb, 1))


# --------------------------------------------------------------------------- work cards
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


def card(c):
    W, H = 1200, 200
    body = []
    ov, _ = text_group(BOLD, c['overline'], 46, 46, 13.5, tracking=0.26, fill=INK, fill_opacity=0.6)
    ttl, tw = text_group(BOLD, c['title'], 46, 112, 54, tracking=-0.02, fill=INK)
    dsc, dw = text_group(MID, c['desc'], 46, 147, 17.5, tracking=0.0, fill=INK, fill_opacity=0.72)
    idx, _ = text_group(BOLD, c['index'], 1156, 104, 84, tracking=-0.04, anchor='end', fill='none',
                        fill_opacity=1.0, stroke=INK, stroke_opacity=0.24, stroke_width_px=1.4)
    lnk_w = BOLD.width(c['link'], 14.5, 0.16)
    lnk, _ = text_group(BOLD, c['link'], 1138, 146, 14.5, tracking=0.16, anchor='end', fill=INK,
                        fill_opacity=0.9)

    # tag pills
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
</defs>
<g clip-path="url(#clip)">
  <rect width="{W}" height="{H}" fill="{PAPER}"/>
  <path d="M46 22H1154" stroke="{INK}" stroke-opacity=".0"/>
  {star(46 + 5.5, 41.5, 5.5, INK, 0.85)}
  <g transform="translate(22 0)">{ov}</g>
  {ttl}
  {dsc}
  {''.join(pills)}
  {idx}
  {lnk}
  {arrow_up_right(1154 - 4, 141, 12, INK, 0.9, 1.65)}
  {crop_marks(W, H, 18, 11, INK, 0.3, 1.3)}
</g>
<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="20" stroke="{INK}" stroke-opacity=".16" stroke-width="1.5"/>
</svg>
'''
    open(os.path.join(OUT, c['file']), 'w', encoding='utf-8').write(svg)
    print(c['file'], 'title', round(tw, 0), 'desc', round(dw, 0), 'tags_end', round(tags_end, 0),
          'link_w', round(lnk_w, 0), 'desc_end', round(46 + dw, 0))


# --------------------------------------------------------------------------- footer
def footer():
    W, H = 1200, 68
    label = 'ARSHI · @UIARSHI'
    txt, tw = text_group(BOLD, label, 0, 0, 12.5, tracking=0.34, fill=PAPER, fill_opacity=0.7)
    mid = W / 2
    total_w = tw + 2 * 22 + 2 * 26
    x0 = mid - total_w / 2
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" role="img" aria-label="Arshi — @Uiarshi">
<rect x=".75" y="10.75" width="{W - 1.5}" height="{H - 21.5}" rx="16" fill="#060606" stroke="{PAPER}" stroke-opacity=".15" stroke-width="1.5"/>
<path d="M48 34H{x0 - 18:.2f}" stroke="{PAPER}" stroke-opacity=".18" stroke-width="1.2"/>
<path d="M{x0 + total_w + 18:.2f} 34H{W - 48}" stroke="{PAPER}" stroke-opacity=".18" stroke-width="1.2"/>
{star(x0 + 13, 34, 7, PAPER, 0.85)}
<g transform="translate({x0 + 26 + 22} {34 + 4.4})">{txt}</g>
{star(x0 + total_w - 13, 34, 7, PAPER, 0.85)}
</svg>
'''
    open(os.path.join(OUT, 'footer.svg'), 'w', encoding='utf-8').write(svg)
    print('footer width', round(tw, 0))


if __name__ == '__main__':
    banner()
    for card_cfg in CARDS:
        card(card_cfg)
    footer()
