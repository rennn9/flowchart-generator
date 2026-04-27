# flowchart_utils.py
# Shared helpers for SVG flowchart generation.
# No side effects on import — all state lives in the caller.

import os
import re
from dataclasses import dataclass

# ── Node dataclass ────────────────────────────────────────────────────────────

@dataclass
class Node:
    """Positioned flowchart shape with precise anchor points."""
    svg:    str
    top:    tuple   # (x, y) — center of top edge
    bottom: tuple   # (x, y) — center of bottom edge
    left:   tuple   # (x, y) — center of left edge
    right:  tuple   # (x, y) — center of right edge

    @property
    def cx(self) -> float:  return self.bottom[0]   # horizontal center
    @property
    def bot(self) -> float: return self.bottom[1]   # bottom y (for cursor)
    @property
    def top_y(self) -> float: return self.top[1]    # top y

# ── Constants ─────────────────────────────────────────────────────────────────

PARA_SKEW = 18  # parallelogram horizontal skew (px)

COLORS = {
    'masyarakat': {'fill': '#E1F5EE', 'stroke': '#1D9E75', 'text': '#085041', 'header': '#1D9E75'},
    'operator':   {'fill': '#FAECE7', 'stroke': '#D85A30', 'text': '#4A1B0C', 'header': '#D85A30'},
    'op_bidang':  {'fill': '#E6F1FB', 'stroke': '#378ADD', 'text': '#042C53', 'header': '#378ADD'},
    'admin':      {'fill': '#E0F7FA', 'stroke': '#0E7490', 'text': '#063E4E', 'header': '#0E7490'},
    'superadmin': {'fill': '#FDE8EF', 'stroke': '#BE123C', 'text': '#5A001A', 'header': '#BE123C'},
    'system':     {'fill': '#EEEDFE', 'stroke': '#7F77DD', 'text': '#3C3489', 'header': '#7F77DD'},
    'decision':   {'fill': '#FFF9E6', 'stroke': '#BA7517', 'text': '#633806'},
    'terminal':   {'fill': '#F1EFE8', 'stroke': '#5F5E5A', 'text': '#2C2C2A'},
}

ARROW_COLORS = ['5F5E5A', '1D9E75', 'E24B4A', '378ADD', 'BA7517', 'D85A30', '0E7490', 'BE123C']

LEGEND_ITEMS = [
    ('#F1EFE8', '#5F5E5A', 'Mulai / Selesai', 'terminal'),
    ('#E1F5EE', '#1D9E75', 'Proses',          'rect'),
    ('#E6F1FB', '#378ADD', 'Input / Output',  'para'),
    ('#FFF9E6', '#BA7517', 'Keputusan',       'diamond'),
    ('#E6F1FB', '#378ADD', 'Database',        'cylinder'),
]

# ── SVG text primitives ───────────────────────────────────────────────────────

def txt(x, y, label, size=12, weight='normal', color='#2C2C2A', anchor='middle'):
    lines = label.split('\n')
    if len(lines) == 1:
        return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                f'font-weight="{weight}" fill="{color}" font-family="Arial,sans-serif">{label}</text>')
    out = (f'<text text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" '
           f'fill="{color}" font-family="Arial,sans-serif">')
    base = y - (len(lines) - 1) * 9
    for i, line in enumerate(lines):
        out += f'<tspan x="{x}" dy="{base - y if i == 0 else 18}">{line}</tspan>'
    out += '</text>'
    return out

def txt_lines(cx, cy, lines, size=12, weight='bold', color='#2C2C2A'):
    n = len(lines)
    result = ''
    for i, line in enumerate(lines):
        y = cy - (n - 1) * 9 + i * 18
        result += txt(cx, y + 4, line, size=size, weight=weight, color=color)
    return result

# ── Flowchart shapes ──────────────────────────────────────────────────────────
# All return Node with precise anchor points.

def process(x, y, w, h, label, lane, colors=COLORS) -> Node:
    """Rectangle — process symbol."""
    c = colors[lane]
    lines = label.split('\n')
    svg = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{c["fill"]}" stroke="{c["stroke"]}" stroke-width="1.5"/>'
    svg += txt_lines(x + w // 2, y + h // 2, lines, color=c['text'])
    cx = x + w // 2
    return Node(svg,
                top    = (cx,    y),
                bottom = (cx,    y + h),
                left   = (x,     y + h // 2),
                right  = (x + w, y + h // 2))

def parallelogram(x, y, w, h, label, lane, colors=COLORS, skew=PARA_SKEW) -> Node:
    """Parallelogram — input/output symbol."""
    c = colors[lane]
    pts = f"{x+skew},{y} {x+w+skew},{y} {x+w},{y+h} {x},{y+h}"
    lines = label.split('\n')
    svg = f'<polygon points="{pts}" fill="{c["fill"]}" stroke="{c["stroke"]}" stroke-width="1.5"/>'
    tcx = x + w // 2 + skew // 2   # text center (slightly offset)
    svg += txt_lines(tcx, y + h // 2, lines, color=c['text'])
    # Use x+w//2 for top/bottom so same-lane vertical connections stay straight.
    # left/right account for the skew offset at mid-height.
    return Node(svg,
                top    = (x + w // 2,         y),
                bottom = (x + w // 2,         y + h),
                left   = (x + skew // 2,      y + h // 2),
                right  = (x + w + skew // 2,  y + h // 2))

def diamond(cx, cy_top, hw, hh, label, colors=COLORS) -> Node:
    """Diamond — decision symbol."""
    cy = cy_top + hh
    pts = f"{cx},{cy_top} {cx+hw},{cy} {cx},{cy+hh} {cx-hw},{cy}"
    c = colors['decision']
    lines = label.split('\n')
    svg = f'<polygon points="{pts}" fill="{c["fill"]}" stroke="{c["stroke"]}" stroke-width="1.5"/>'
    svg += txt_lines(cx, cy, lines, size=11, color=c['text'])
    return Node(svg,
                top    = (cx,        cy_top),
                bottom = (cx,        cy_top + hh * 2),
                left   = (cx - hw,   cy_top + hh),
                right  = (cx + hw,   cy_top + hh))

def terminal(x, y, w, h, label, colors=COLORS) -> Node:
    """Pill (rounded rect) — start/end symbol."""
    c = colors['terminal']
    svg = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h//2}" fill="{c["fill"]}" stroke="{c["stroke"]}" stroke-width="1.5"/>'
    svg += txt(x + w // 2, y + h // 2 + 4, label, size=12, weight='bold', color=c['text'])
    cx = x + w // 2
    return Node(svg,
                top    = (cx,    y),
                bottom = (cx,    y + h),
                left   = (x,     y + h // 2),
                right  = (x + w, y + h // 2))

def cylinder(x, y, w, h, label, lane, colors=COLORS) -> Node:
    """Cylinder — database symbol.
    Drawn as: filled body rect + top ellipse (full) + bottom ellipse (full) + side lines.
    The ellipses cap the top and bottom; side lines close the body.
    """
    c   = colors[lane]
    cx  = x + w // 2
    ry  = max(8, h // 5)   # cap y-radius

    # Filled body (no stroke — side lines drawn separately)
    svg  = f'<rect x="{x}" y="{y+ry}" width="{w}" height="{h-2*ry}" fill="{c["fill"]}" stroke="none"/>'
    # Bottom ellipse — full cap at y+h-ry, bottom tip at y+h
    svg += (f'<ellipse cx="{cx}" cy="{y+h-ry}" rx="{w//2}" ry="{ry}" '
            f'fill="{c["fill"]}" stroke="{c["stroke"]}" stroke-width="1.5"/>')
    # Top ellipse — full cap at y+ry, top tip at y
    svg += (f'<ellipse cx="{cx}" cy="{y+ry}" rx="{w//2}" ry="{ry}" '
            f'fill="{c["fill"]}" stroke="{c["stroke"]}" stroke-width="1.5"/>')
    # Side lines
    svg += (f'<line x1="{x}" y1="{y+ry}" x2="{x}" y2="{y+h-ry}" '
            f'stroke="{c["stroke"]}" stroke-width="1.5"/>')
    svg += (f'<line x1="{x+w}" y1="{y+ry}" x2="{x+w}" y2="{y+h-ry}" '
            f'stroke="{c["stroke"]}" stroke-width="1.5"/>')
    # Label centred in body
    svg += txt_lines(cx, y + h // 2, label.split('\n'), color=c['text'])

    return Node(svg,
                top    = (cx,    y),
                bottom = (cx,    y + h),
                left   = (x,     y + h // 2),
                right  = (x + w, y + h // 2))

# ── Connectors ────────────────────────────────────────────────────────────────


def convert_path_to_rounded(d: str, radius: int = 20) -> str:
    """Replace sharp L-command corners in an SVG path with quadratic bezier arcs.
    Each interior vertex is replaced with a Q arc of the given pixel radius.
    """
    tokens = re.findall(r'([ML])\s*(-?\d+(?:\.\d+)?),(-?\d+(?:\.\d+)?)', d)
    if len(tokens) < 3:
        return d  # no interior corners
    coords = [(float(x), float(y)) for _, x, y in tokens]
    result = f'M{round(coords[0][0])},{round(coords[0][1])}'
    for i in range(1, len(coords) - 1):
        px, py = coords[i - 1]
        cx, cy = coords[i]
        nx, ny = coords[i + 1]
        dx_in,  dy_in  = cx - px, cy - py
        dx_out, dy_out = nx - cx, ny - cy
        len_in  = (dx_in  ** 2 + dy_in  ** 2) ** 0.5
        len_out = (dx_out ** 2 + dy_out ** 2) ** 0.5
        if len_in < 1 or len_out < 1:
            result += f' L{round(cx)},{round(cy)}'
            continue
        r      = min(radius, len_in / 2, len_out / 2)
        pre_x  = cx - (dx_in  / len_in)  * r
        pre_y  = cy - (dy_in  / len_in)  * r
        post_x = cx + (dx_out / len_out) * r
        post_y = cy + (dy_out / len_out) * r
        result += (f' L{round(pre_x)},{round(pre_y)}'
                   f' Q{round(cx)},{round(cy)} {round(post_x)},{round(post_y)}')
    result += f' L{round(coords[-1][0])},{round(coords[-1][1])}'
    return result


def arrow(x1, y1, x2, y2, color='#5F5E5A', label='', lside='right', dashed=False,
          label_size=13, label_weight='bold'):
    """Straight line with arrowhead. lside controls label side (right/left)."""
    dash = 'stroke-dasharray="6 3"' if dashed else ''
    out = (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
           f'stroke-width="1.8" stroke-linecap="round" '
           f'{dash} marker-end="url(#arr-{color.replace("#","")})"/>')
    if label:
        mx, my = (x1 + x2) // 2, (y1 + y2) // 2
        anchor = 'start' if lside == 'right' else 'end'
        ox = 8 if lside == 'right' else -8
        out += txt(mx + ox, my - 4, label, size=label_size, weight=label_weight,
                   color=color, anchor=anchor)
    return out

def path(d, color='#5F5E5A', label='', lx=0, ly=0, anchor='middle', dashed=False,
         label_size=13, label_weight='bold'):
    """Polyline path with arrowhead. Corners auto-converted to bezier arcs."""
    d = convert_path_to_rounded(d)
    dash = 'stroke-dasharray="6 3"' if dashed else ''
    out  = (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round" '
            f'{dash} marker-end="url(#arr-{color.replace("#","")})"/>')
    if label:
        out += txt(lx, ly, label, size=label_size, weight=label_weight,
                   color=color, anchor=anchor)
    return out

# ── Canvas section builders ───────────────────────────────────────────────────
# Each returns a list of SVG strings; caller does parts += build_*(...).

def build_defs(arrow_colors=ARROW_COLORS):
    """SVG <defs> with arrowhead markers for each color."""
    defs = '<defs>'
    for ac in arrow_colors:
        defs += (f'<marker id="arr-{ac}" viewBox="0 0 10 10" refX="7" refY="5" '
                 f'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
                 f'<path d="M 1 2 L 8 5 L 1 8" fill="none" stroke="#{ac}" '
                 f'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></marker>')
    defs += '</defs>'
    return [defs]

def build_background(w, h):
    """Full-canvas background rectangle."""
    return [f'<rect width="{w}" height="{h}" fill="#F8F7F4"/>']

def build_title(w, title, subtitle=''):
    """Centered title + optional subtitle at top of canvas."""
    items = [txt(w // 2, 38, title, size=18, weight='700', color='#2C2C2A')]
    if subtitle:
        items.append(txt(w // 2, 60, subtitle, size=12, color='#5F5E5A'))
    return items

def build_swim_lanes(w, total_h, lane_defs, header_y, header_h, content_start, colors=COLORS):
    """Swim lane headers + body regions.
    lane_defs: list of (lane_key, x, width, display_label).
    """
    items = []
    for lane, lx, lw, label in lane_defs:
        c = colors[lane]
        items.append(f'<rect x="{lx}" y="{header_y}" width="{lw}" height="{header_h}" rx="6" fill="{c["header"]}"/>')
        items.append(txt(lx + lw // 2, header_y + header_h // 2 + 5, label, size=14, weight='700', color='#FFFFFF'))
        items.append(f'<rect x="{lx}" y="{content_start}" width="{lw}" height="{total_h-content_start-20}" fill="white" stroke="{c["stroke"]}" stroke-width="0.4" opacity="0.25"/>')
    return items

def build_legend(w, leg_y, legend_items=LEGEND_ITEMS):
    """Symbol legend bar at the bottom of the canvas.
    Spacing between items is dynamic — distributes evenly so all items fit.
    """
    n       = len(legend_items)
    # lx_start=80, right_pad=60 → available = w-140; no floor so narrow canvases fit too
    spacing = min(420, (w - 140) // n)
    items   = []
    items.append(f'<rect x="50" y="{leg_y}" width="{w-120}" height="70" rx="8" fill="white" stroke="#B4B2A9" stroke-width="1"/>')
    items.append(txt(w // 2, leg_y + 18, 'Keterangan Simbol', size=12, weight='700', color='#2C2C2A'))
    lx = 80
    for fill, stroke, label, shape in legend_items:
        if shape == 'rect':
            items.append(f'<rect x="{lx}" y="{leg_y+30}" width="40" height="22" rx="4" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
        elif shape == 'para':
            sk = 8
            pts = f"{lx+sk},{leg_y+30} {lx+40+sk},{leg_y+30} {lx+40},{leg_y+52} {lx},{leg_y+52}"
            items.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
        elif shape == 'terminal':
            items.append(f'<rect x="{lx}" y="{leg_y+30}" width="40" height="22" rx="11" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
        elif shape == 'diamond':
            cx2, cy2 = lx + 20, leg_y + 41
            items.append(f'<polygon points="{cx2},{leg_y+30} {lx+40},{cy2} {cx2},{leg_y+52} {lx},{cy2}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
        elif shape == 'cylinder':
            ry2 = 4
            cx2 = lx + 20
            items.append(f'<rect x="{lx}" y="{leg_y+30+ry2}" width="40" height="{22-2*ry2}" fill="{fill}" stroke="none"/>')
            items.append(f'<ellipse cx="{cx2}" cy="{leg_y+52-ry2}" rx="20" ry="{ry2}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
            items.append(f'<ellipse cx="{cx2}" cy="{leg_y+30+ry2}" rx="20" ry="{ry2}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
            items.append(f'<line x1="{lx}" y1="{leg_y+30+ry2}" x2="{lx}" y2="{leg_y+52-ry2}" stroke="{stroke}" stroke-width="1.2"/>')
            items.append(f'<line x1="{lx+40}" y1="{leg_y+30+ry2}" x2="{lx+40}" y2="{leg_y+52-ry2}" stroke="{stroke}" stroke-width="1.2"/>')
        items.append(txt(lx + 55, leg_y + 45, label, size=11, color='#5F5E5A', anchor='start'))
        lx += spacing
    return items

# ── Export ────────────────────────────────────────────────────────────────────

def build_svg(parts, w, total_h):
    """Assemble final SVG string from parts list."""
    svg = '<?xml version="1.0" encoding="UTF-8"?>\n'
    svg += f'<svg width="{w}" height="{total_h}" viewBox="0 0 {w} {total_h}" xmlns="http://www.w3.org/2000/svg">\n'
    svg += '\n'.join(parts)
    svg += '\n</svg>'
    return svg

def save_svg(svg, svg_path):
    """Write SVG string to file (UTF-8)."""
    with open(svg_path, 'w', encoding='utf-8') as f:
        f.write(svg)
    print(f'SVG saved: {svg_path}')

def export_png(svg_path, png_path, w, total_h):
    """Convert SVG to PNG via cairosvg (preferred) or playwright fallback."""
    try:
        import cairosvg
        cairosvg.svg2png(url=svg_path, write_to=png_path, scale=2)
        print(f'PNG saved: {png_path}  (resolution: {w*2} x {total_h*2})')
    except (ImportError, OSError):
        try:
            from playwright.sync_api import sync_playwright
            html_path = svg_path.replace('.svg', '_tmp.html')
            with open(html_path, 'w', encoding='utf-8') as fh:
                fh.write(
                    f'<!DOCTYPE html><html>'
                    f'<body style="margin:0;padding:0;background:#F8F7F4">'
                    f'<img src="{os.path.basename(svg_path)}" width="{w}" height="{total_h}">'
                    f'</body></html>'
                )
            abs_html = os.path.abspath(html_path).replace('\\', '/')
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page(viewport={'width': w, 'height': total_h})
                page.goto(f'file:///{abs_html}', wait_until='load')
                page.wait_for_timeout(1000)
                page.screenshot(path=png_path, full_page=True, timeout=60000)
                browser.close()
            os.remove(html_path)
            print(f'PNG saved: {png_path}  (via playwright, resolution: {w} x {total_h})')
        except ImportError:
            print('SVG tersimpan. Install: pip install playwright && python -m playwright install chromium')
