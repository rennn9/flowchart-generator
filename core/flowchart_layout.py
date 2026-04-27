# flowchart_layout.py
# Assigns (x, y) positions to WorkflowGraph nodes, returning a dict of Node objects.

from flowchart_utils import Node, process, parallelogram, diamond, terminal, cylinder, PARA_SKEW
from flowchart_engine import LayoutCursor
from flowchart_model  import WorkflowGraph, WFNode, WFEdge


class LayoutEngine:
    """Converts a WorkflowGraph into positioned Node objects.

    Algorithm:
      1. Walk the primary chain from root.
      2. Non-diamond: place at cursor, advance cursor.
      3. Diamond: delegate to _process_diamond_exits() which handles the
         3-phase ordering (horizontal → branch → primary-after-horiz-max).
      4. Cursor advances past the deepest subtree bot after a diamond.
      5. 'backward' edges are ignored in layout — handled only by renderer.
      6. Already-placed nodes (from subtree recursion) are skipped.
    """

    def __init__(self, lane_defs,
                 header_y: int = 75, header_h: int = 50,
                 box_w: int = 280, box_h: int = 52,
                 dia_hw: int = 150, dia_hh: int = 45,
                 para_skew: int = PARA_SKEW, gap: int = 25):
        self.lane_cx   = {lane: x + w // 2 for lane, x, w, _ in lane_defs}
        self.box_w     = box_w
        self.box_h     = box_h
        self.dia_hw    = dia_hw
        self.dia_hh    = dia_hh
        self.para_skew = para_skew
        self.gap       = gap
        self.start_y   = header_y + header_h + 10 + 30

    # ── Public ────────────────────────────────────────────────────────────────

    def compute(self, wf: WorkflowGraph) -> dict[str, Node]:
        nodes: dict[str, Node] = {}

        outgoing: dict[str, list[WFEdge]] = {k: [] for k in wf.nodes}
        for edge in wf.edges:
            if edge.from_key in outgoing:
                outgoing[edge.from_key].append(edge)

        incoming = {e.to_key for e in wf.edges if e.kind != 'backward'}
        root     = next(k for k in wf._order if k not in incoming)

        chain  = self._walk_primary(root, outgoing)
        cursor = LayoutCursor(y=self.start_y, gap=self.gap)

        for key in chain:
            if key in nodes:
                continue

            wf_node = wf.nodes[key]
            y  = wf_node.y_override if wf_node.y_override is not None else cursor.y
            cx = wf_node.x_override if wf_node.x_override is not None else self.lane_cx.get(wf_node.lane, 0)

            node = self._draw(wf_node, cx, y)
            nodes[key] = node

            all_fwd = [e for e in outgoing.get(key, []) if e.kind != 'backward']

            if wf_node.type == 'diamond':
                max_bot  = self._process_diamond_exits(key, node, nodes, wf, outgoing)
                cursor.y = max_bot + self.gap

            elif all_fwd:
                sides   = [e for e in all_fwd if e.kind != 'primary']
                max_bot = node.bot
                for edge in sides:
                    sk = edge.to_key
                    if sk in nodes:
                        continue
                    sw  = wf.nodes[sk]
                    sx  = sw.x_override if sw.x_override is not None else self.lane_cx.get(sw.lane, 0)
                    sh  = sw.h or self._default_h(sw.type)
                    sy  = node.left[1] - sh // 2 if edge.kind == 'horizontal' else \
                          (sw.y_override if sw.y_override is not None else node.bot + self.gap)
                    sn  = self._draw(sw, sx, sy)
                    nodes[sk] = sn
                    sub = self._place_with_exits(sk, sn, nodes, wf, outgoing, sn.bot + self.gap)
                    max_bot = max(max_bot, sub)
                cursor.y = max_bot + self.gap
            else:
                cursor.advance(node)

        return nodes

    # ── Private: diamond exit processing (shared by compute + _place_with_exits) ──

    def _process_diamond_exits(self, key: str, node: Node, nodes: dict,
                                wf: WorkflowGraph, outgoing: dict) -> float:
        """Place all forward exits of a diamond node using 3-phase ordering.

        Phase 1: horizontal exits — centred at diamond mid-y, may sit ABOVE y_branch.
                 Track their subtree max_bot in horiz_max.
        Phase 2: branch exits    — all placed at y_branch.
        Phase 3: primary exit    — placed at max(y_branch, horiz_max + gap) so it
                 never overlaps with horizontal subtrees.

        Returns: max_bot across all placed subtrees.
        """
        all_fwd   = [e for e in outgoing.get(key, []) if e.kind != 'backward']
        y_branch  = node.bot + self.gap
        max_bot   = node.bot
        horiz_max = node.bot

        for edge in [e for e in all_fwd if e.kind == 'horizontal']:
            sk = edge.to_key
            if sk in nodes: continue
            sw = wf.nodes[sk]
            sx = sw.x_override if sw.x_override is not None else self.lane_cx.get(sw.lane, 0)
            sh = sw.h or self._default_h(sw.type)
            sy = sw.y_override if sw.y_override is not None else (node.left[1] - sh // 2)
            sn = self._draw(sw, sx, sy)
            nodes[sk] = sn
            sub = self._place_with_exits(sk, sn, nodes, wf, outgoing, sn.bot + self.gap)
            horiz_max = max(horiz_max, sub)
            max_bot   = max(max_bot, sub)

        for edge in [e for e in all_fwd if e.kind == 'branch']:
            sk = edge.to_key
            if sk in nodes: continue
            sw = wf.nodes[sk]
            sx = sw.x_override if sw.x_override is not None else self.lane_cx.get(sw.lane, 0)
            sy = sw.y_override if sw.y_override is not None else y_branch
            sn = self._draw(sw, sx, sy)
            nodes[sk] = sn
            sub = self._place_with_exits(sk, sn, nodes, wf, outgoing, sn.bot + self.gap)
            max_bot = max(max_bot, sub)

        prim_y = max(y_branch, horiz_max + self.gap)
        prim   = next((e for e in all_fwd if e.kind == 'primary'), None)
        if prim and prim.to_key not in nodes:
            pk = prim.to_key
            pw = wf.nodes[pk]
            px = pw.x_override if pw.x_override is not None else self.lane_cx.get(pw.lane, 0)
            py = pw.y_override if pw.y_override is not None else prim_y
            pn = self._draw(pw, px, py)
            nodes[pk] = pn
            sub = self._place_with_exits(pk, pn, nodes, wf, outgoing, pn.bot + self.gap)
            max_bot = max(max_bot, sub)

        return max_bot

    def _place_with_exits(self, key: str, node: Node, nodes: dict,
                          wf: WorkflowGraph, outgoing: dict, next_y: float) -> float:
        """Recursively place all primary descendants of `key` and their side exits.
        Diamond nodes within the subtree use _process_diamond_exits() for correct
        3-phase exit ordering.
        Returns the maximum bot-y reached across the entire subtree.
        """
        max_bot  = node.bot
        cursor_y = next_y
        current  = key

        while True:
            cur_node = nodes[current]
            cur_wf   = wf.nodes[current]

            if cur_wf.type == 'diamond':
                # Diamond within a subtree: use same 3-phase logic
                sub      = self._process_diamond_exits(current, cur_node, nodes, wf, outgoing)
                max_bot  = max(max_bot, sub)
                cursor_y = sub + self.gap
                # Primary of this diamond is already placed inside _process_diamond_exits
                break   # primary is the next 'current'; it's already in nodes → outer loop ends

            sides = [e for e in outgoing.get(current, [])
                     if e.kind in ('branch', 'horizontal') and e.to_key not in nodes]

            for edge in sides:
                sk = edge.to_key
                sw = wf.nodes[sk]
                sx = sw.x_override if sw.x_override is not None else self.lane_cx.get(sw.lane, 0)
                sh = sw.h or self._default_h(sw.type)
                sy = cur_node.left[1] - sh // 2 if edge.kind == 'horizontal' else \
                     (sw.y_override if sw.y_override is not None else cur_node.bot + self.gap)
                sn = self._draw(sw, sx, sy)
                nodes[sk] = sn
                sub = self._place_with_exits(sk, sn, nodes, wf, outgoing, sn.bot + self.gap)
                max_bot = max(max_bot, sub)

            nxt = next((e for e in outgoing.get(current, []) if e.kind == 'primary'), None)
            if not nxt or nxt.to_key in nodes:
                break

            nk  = nxt.to_key
            nw  = wf.nodes[nk]
            nx  = nw.x_override if nw.x_override is not None else self.lane_cx.get(nw.lane, 0)
            ny  = nw.y_override if nw.y_override is not None else cursor_y
            nn  = self._draw(nw, nx, ny)
            nodes[nk] = nn
            cursor_y  = nn.bot + self.gap
            max_bot   = max(max_bot, nn.bot)
            current   = nk

        return max_bot

    def _walk_primary(self, root: str, outgoing: dict) -> list[str]:
        chain, current, seen = [], root, set()
        while current and current not in seen:
            chain.append(current)
            seen.add(current)
            current = next(
                (e.to_key for e in outgoing.get(current, []) if e.kind == 'primary'),
                None,
            )
        return chain

    def _draw(self, wf_node: WFNode, cx: float, y: float) -> Node:
        w = wf_node.w or self.box_w
        h = wf_node.h or self._default_h(wf_node.type)
        x = cx - w // 2

        if wf_node.type == 'process':
            return process(x, y, w, h, wf_node.label, wf_node.lane)
        if wf_node.type == 'parallelogram':
            return parallelogram(x, y, w, h, wf_node.label, wf_node.lane, skew=self.para_skew)
        if wf_node.type == 'diamond':
            return diamond(cx, y, self.dia_hw, self.dia_hh, wf_node.label)
        if wf_node.type == 'terminal':
            return terminal(x, y, w, h, wf_node.label)
        if wf_node.type == 'cylinder':
            return cylinder(x, y, w, h, wf_node.label, wf_node.lane)
        raise ValueError(f'Unknown node type: {wf_node.type!r}')

    def _default_h(self, node_type: str) -> int:
        return 44 if node_type == 'terminal' else self.box_h


# ── Post-layout collision resolution ─────────────────────────────────────────

def resolve_collisions(nodes: dict[str, Node], wf: WorkflowGraph,
                       engine: LayoutEngine, padding: int = 10,
                       max_passes: int = 10) -> dict[str, Node]:
    """Detect AABB overlaps between placed nodes and shift colliding nodes down.

    Safe to call after engine.compute(). Most useful when x_override nodes
    could overlap auto-placed nodes.

    The node with the LOWER top_y is treated as the obstacle; the other is
    shifted downward. SVG is regenerated via engine._draw() using the stored
    WFNode and the node's current cx.

    Limitation: arrows are not re-routed after shifting — this is a visual
    safety net, not a full re-layout.
    """
    for _ in range(max_passes):
        sorted_keys = sorted(nodes, key=lambda k: nodes[k].top_y)
        shifted     = False

        for i, ka in enumerate(sorted_keys):
            na = nodes[ka]
            for kb in sorted_keys[i + 1:]:
                nb = nodes[kb]
                # AABB check
                x_overlap = na.left[0] < nb.right[0] and nb.left[0] < na.right[0]
                y_overlap = na.top_y   < nb.bot       and nb.top_y   < na.bot
                if not (x_overlap and y_overlap):
                    continue
                # Shift kb downward
                shift   = na.bot - nb.top_y + padding
                new_y   = nb.top_y + shift
                wf_node = wf.nodes.get(kb)
                if wf_node is None:
                    continue
                nodes[kb] = engine._draw(wf_node, nb.cx, new_y)
                shifted   = True

        if not shifted:
            break

    return nodes
