# flowchart_engine.py
# Layout cursor and routing helpers built on top of flowchart_utils primitives.

from flowchart_utils import Node, arrow, path


# ── Layout cursor ─────────────────────────────────────────────────────────────

class LayoutCursor:
    """Tracks current y position, auto-advances after each node."""

    def __init__(self, y: float, gap: int = 25):
        self.y = y
        self.gap = gap

    def advance(self, node: Node, extra: int = 0) -> Node:
        """Register node, move cursor below it. Returns node unchanged."""
        self.y = node.bot + self.gap + extra
        return node

    def skip(self, extra: int) -> 'LayoutCursor':
        """Add extra vertical space without placing a node."""
        self.y += extra
        return self


# ── Routing helpers ───────────────────────────────────────────────────────────

_PATH_ONLY  = {'anchor', 'lx', 'ly', 'via_y'}   # not accepted by arrow()
_ARROW_ONLY = {'lside'}                          # not accepted by path()

def _arrow_kw(kwargs: dict) -> dict:
    return {k: v for k, v in kwargs.items() if k not in _PATH_ONLY}

def _path_kw(kwargs: dict) -> dict:
    return {k: v for k, v in kwargs.items() if k not in _ARROW_ONLY}


def _safe_mid(x1: float, y1: float, x2: float, y2: float,
              nodes: dict = None, buffer: int = 12) -> int:
    """Compute a safe y for the VHV horizontal segment.

    Scans placed nodes whose bounding box overlaps the path's x-range AND
    sits between y1 and y2.  If the default midpoint would pass through any
    such node, it is pushed below the node's bottom edge.
    """
    mid   = (y1 + y2) // 2
    if not nodes:
        return int(mid)
    x_min, x_max = min(x1, x2), max(x1, x2)
    y_lo,  y_hi  = min(y1, y2), max(y1, y2)
    for node in nodes.values():
        # Ignore nodes outside the horizontal x-range
        if node.right[0] < x_min or node.left[0] > x_max:
            continue
        # Ignore nodes outside the path's y-range
        if node.bot < y_lo or node.top_y > y_hi:
            continue
        # If horizontal at current mid passes through this node, push below it
        if node.top_y <= mid <= node.bot:
            mid = node.bot + buffer
    return int(mid)


def connect(a: tuple, b: tuple, nodes: dict = None, **kwargs) -> str:
    """Route between two anchor points.
    Straight line if x or y match; VHV Manhattan otherwise.
    nodes: placed Node dict — used to auto-avoid horizontal crossing through shapes.
    via_y: optional explicit y for the horizontal segment (overrides auto-avoidance).
    Labels on VHV paths auto-position on the horizontal segment.
    """
    x1, y1 = a
    x2, y2 = b
    if x1 == x2:
        return arrow(x1, y1, x2, y2, **_arrow_kw(kwargs))
    if y1 == y2:
        return arrow(x1, y1, x2, y2, **_arrow_kw(kwargs))
    via_y = kwargs.pop('via_y', None)
    mid   = int(via_y) if via_y is not None else _safe_mid(x1, y1, x2, y2, nodes)
    pk = dict(kwargs)
    if pk.get('label') and 'lx' not in pk:
        pk['lx']     = (x1 + x2) // 2
        pk['ly']     = mid - 10
        pk.setdefault('anchor', 'middle')
    return path(f'M{x1},{y1} L{x1},{mid} L{x2},{mid} L{x2},{y2}', **_path_kw(pk))


def _auto_margin_left(x_ref: float, y1: float, y2: float,
                      nodes: dict, buffer: int = 15) -> int:
    """Scan nodes overlapping y-range [min(y1,y2), max(y1,y2)].
    Return margin that clears their leftmost x by `buffer` px.
    """
    y_min, y_max = min(y1, y2), max(y1, y2)
    leftmost = x_ref
    for node in nodes.values():
        if node.top_y <= y_max and node.bot >= y_min:
            leftmost = min(leftmost, node.left[0])
    return max(0, int(x_ref - leftmost) + buffer)


def _auto_margin_right(x_ref: float, y1: float, y2: float,
                       nodes: dict, buffer: int = 15) -> int:
    """Scan nodes overlapping y-range [min(y1,y2), max(y1,y2)].
    Return margin that clears their rightmost x by `buffer` px.
    """
    y_min, y_max = min(y1, y2), max(y1, y2)
    rightmost = x_ref
    for node in nodes.values():
        if node.top_y <= y_max and node.bot >= y_min:
            rightmost = max(rightmost, node.right[0])
    return max(0, int(rightmost - x_ref) + buffer)


def loop_left(a: tuple, b: tuple, margin: int = 40, nodes: dict = None, **kwargs) -> str:
    """Route going left of both points: a → left → up/down → right → b.
    Arrowhead at b points rightward → enters b from the left.
    If nodes dict provided, auto-calculates margin to clear all node bounding
    boxes within the y-range of the loop.
    """
    x1, y1 = a
    x2, y2 = b
    if nodes is not None:
        margin = max(margin, _auto_margin_left(min(x1, x2), y1, y2, nodes))
    lx = min(x1, x2) - margin
    if 'label' in kwargs and kwargs['label'] and 'lx' not in kwargs:
        kwargs.setdefault('lx', (x1 + lx) // 2)
        kwargs.setdefault('ly', y1 - 10)
        kwargs.setdefault('anchor', 'middle')
    return path(f'M{x1},{y1} L{lx},{y1} L{lx},{y2} L{x2},{y2}', **_path_kw(kwargs))


def loop_right(a: tuple, b: tuple, margin: int = 40, nodes: dict = None, **kwargs) -> str:
    """Route going right of both points: a → right → up/down → left → b.
    Arrowhead at b points leftward → enters b from the right.
    If nodes dict provided, auto-calculates margin to clear all node bounding
    boxes within the y-range of the loop.
    """
    x1, y1 = a
    x2, y2 = b
    if nodes is not None:
        margin = max(margin, _auto_margin_right(max(x1, x2), y1, y2, nodes))
    rx = max(x1, x2) + margin
    if 'label' in kwargs and kwargs['label'] and 'lx' not in kwargs:
        kwargs.setdefault('lx', (x1 + rx) // 2)
        kwargs.setdefault('ly', y1 - 10)
        kwargs.setdefault('anchor', 'middle')
    return path(f'M{x1},{y1} L{rx},{y1} L{rx},{y2} L{x2},{y2}', **_path_kw(kwargs))
