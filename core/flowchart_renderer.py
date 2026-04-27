# flowchart_renderer.py
# Converts positioned nodes + workflow edges into SVG/PNG output.

from flowchart_utils   import Node, build_defs, build_background, build_title, \
                              build_swim_lanes, build_legend, build_svg, save_svg, export_png, path
from flowchart_engine  import connect, loop_left, loop_right, _path_kw
from flowchart_model   import WorkflowGraph, WFEdge


class SVGRenderer:
    """Draws SVG from a WorkflowGraph + pre-computed Node positions.

    Typical usage:
        renderer = SVGRenderer(W, H, title, subtitle, lane_defs)
        renderer.draw_nodes(nodes)
        renderer.draw_edges(wf.edges, nodes)
        renderer.legend(leg_y)
        renderer.render('out.svg', 'out.png', total_h)
    """

    def __init__(self, w: int, h: int, title: str, subtitle: str,
                 lane_defs: list, header_y: int = 75, header_h: int = 50):
        self.w = w
        self.h = h
        self.parts: list[str] = []
        cs = header_y + header_h + 10
        self.parts += build_defs()
        self.parts += build_background(w, h)
        self.parts += build_title(w, title, subtitle)
        self.parts += build_swim_lanes(w, h, lane_defs, header_y, header_h, cs)

    def draw_nodes(self, nodes: dict[str, Node]) -> None:
        """Append SVG for every positioned node. Stores nodes for loop auto-margin."""
        self._nodes = nodes
        for node in nodes.values():
            self.parts.append(node.svg)

    def draw_edges(self, edges: list[WFEdge], nodes: dict[str, Node]) -> None:
        """Route and append SVG for every edge."""
        for edge in edges:
            if edge.from_key not in nodes or edge.to_key not in nodes:
                continue   # skip edges whose endpoints weren't placed (e.g. cross-diagram refs)
            a = nodes[edge.from_key]
            b = nodes[edge.to_key]
            self.parts.append(self._route(edge, a, b))

    def draw_raw(self, svg: str) -> None:
        """Append a raw SVG string (escape hatch for custom elements)."""
        self.parts.append(svg)

    def legend(self, leg_y: int) -> None:
        """Append the standard symbol legend at leg_y."""
        self.parts += build_legend(self.w, leg_y)

    def render(self, svg_path: str, png_path: str, total_h: int) -> None:
        """Assemble SVG, write to disk, convert to PNG."""
        svg = build_svg(self.parts, self.w, total_h)
        save_svg(svg, svg_path)
        export_png(svg_path, png_path, self.w, total_h)

    # ── Edge routing ──────────────────────────────────────────────────────────

    def _route(self, edge: WFEdge, a: Node, b: Node) -> str:
        kw = dict(color=edge.color, dashed=edge.dashed)
        if edge.label:
            kw['label'] = edge.label
        if edge.lx is not None:
            kw['lx'] = edge.lx
        if edge.ly is not None:
            kw['ly'] = edge.ly
        if edge.via_y is not None:
            kw['via_y'] = edge.via_y
        kw['anchor'] = edge.anchor

        if edge.kind == 'backward':
            return self._route_backward(edge, a, b, kw)
        if edge.kind == 'branch':
            return self._route_branch(edge, a, b, kw)
        if edge.kind == 'horizontal':
            return self._route_horizontal(edge, a, b, kw)
        # primary (default) — pass nodes for VHV obstacle avoidance
        n_dict = getattr(self, '_nodes', None)
        return connect(self._anchor(a, edge.from_anchor, 'from'),
                       self._anchor(b, edge.to_anchor,   'to'),
                       nodes=n_dict, **kw)

    def _route_backward(self, edge, a, b, kw) -> str:
        routing = edge.routing
        if routing == 'auto':
            routing = 'loop_left' if b.right[0] < a.left[0] else 'loop_right'
        fa = self._anchor(a, edge.from_anchor if edge.from_anchor != 'auto'
                          else ('left' if routing == 'loop_left' else 'right'), 'from')
        ta = self._anchor(b, edge.to_anchor if edge.to_anchor != 'auto'
                          else ('left' if routing == 'loop_left' else 'right'), 'to')
        fn      = loop_left if routing == 'loop_left' else loop_right
        n_dict  = getattr(self, '_nodes', None)   # populated by draw_nodes()
        return fn(fa, ta, margin=edge.margin, nodes=n_dict, **kw)

    def _route_branch(self, edge, a, b, kw) -> str:
        """From diamond tip to branch node.
        Left/right: 2-segment HV path. Down: straight connect.
        Labels auto-positioned outside the horizontal segment.
        """
        if b.cx < a.cx - 5:
            tip = a.left
        elif b.cx > a.cx + 5:
            tip = a.right
        else:
            n_dict = getattr(self, '_nodes', None)
            return connect(a.bottom, b.top, nodes=n_dict, **kw)
        d  = f'M{tip[0]},{tip[1]} L{b.top[0]},{tip[1]} L{b.top[0]},{b.top[1]}'
        pk = dict(kw)
        if pk.get('label') and 'lx' not in pk:
            if tip[0] == b.top[0]:
                # Degenerate: zero-length horizontal → straight vertical from tip.
                # Place label beside the vertical segment.
                mid_y = (tip[1] + b.top[1]) // 2
                if tip[0] < a.cx:       # left tip → label to the LEFT
                    pk['lx']     = tip[0] - 8
                    pk['anchor'] = 'end'
                else:                   # right tip → label to the RIGHT
                    pk['lx']     = tip[0] + 8
                    pk['anchor'] = 'start'
                pk['ly'] = mid_y
            else:
                mid_x = (tip[0] + b.top[0]) // 2
                if tip[0] > b.top[0]:   # going left
                    pk['lx']     = mid_x - 25
                    pk['anchor'] = 'end'
                else:                   # going right
                    pk['lx']     = mid_x + 25
                    pk['anchor'] = 'start'
                pk['ly'] = tip[1] - 10
        return path(d, **_path_kw(pk))

    def _route_horizontal(self, edge, a, b, kw) -> str:
        """Same-y connection from diamond left/right tip to box right/left edge."""
        if b.cx < a.cx:  # target is to the left
            return connect(a.left, b.right, **kw)
        return connect(a.right, b.left, **kw)

    @staticmethod
    def _anchor(node: Node, which: str, role: str) -> tuple:
        if which == 'auto':
            return node.bottom if role == 'from' else node.top
        return getattr(node, which)
