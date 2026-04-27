# flowchart_model.py
# Pure workflow data model — zero SVG, zero coordinates.
# Defines WHAT the flowchart contains, not WHERE or HOW it looks.

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class WFNode:
    """A single node in the workflow graph."""
    key:   str
    type:  str          # 'process' | 'parallelogram' | 'diamond' | 'terminal'
    label: str
    lane:  str          # swim lane key (must exist in lane_defs)
    w:     Optional[int] = None   # override default width
    h:     Optional[int] = None   # override default height
    x_override: Optional[int] = None  # explicit cx (skips lane_cx lookup)
    y_override: Optional[int] = None  # explicit top-y (skips cursor)


@dataclass
class WFEdge:
    """A directed connection between two nodes."""
    from_key: str
    to_key:   str
    label:    str  = ''
    kind:     str  = 'primary'    # 'primary' | 'branch' | 'horizontal' | 'backward'
    color:    str  = '#5F5E5A'
    dashed:   bool = False
    routing:  str  = 'auto'       # 'auto' | 'loop_left' | 'loop_right'
    from_anchor: str = 'auto'     # 'auto' | 'top' | 'bottom' | 'left' | 'right'
    to_anchor:   str = 'auto'     # 'auto' | 'top' | 'bottom' | 'left' | 'right'
    margin:   int  = 40           # loop margin (px) for loop_left / loop_right
    lx:       Optional[int] = None   # explicit label x
    ly:       Optional[int] = None   # explicit label y
    anchor:   str  = 'middle'        # label text-anchor
    via_y:    Optional[int] = None   # explicit y for VHV horizontal segment


class WorkflowGraph:
    """Directed graph of WFNodes and WFEdges. Fluent API for chain-building."""

    def __init__(self):
        self.nodes:  dict[str, WFNode] = {}
        self.edges:  list[WFEdge]      = []
        self._order: list[str]         = []   # insertion order

    def node(self, key: str, type: str, label: str, lane: str, **kw) -> 'WorkflowGraph':
        """Add a node. Returns self for chaining."""
        self.nodes[key] = WFNode(key, type, label, lane, **kw)
        self._order.append(key)
        return self

    def edge(self, from_key: str, to_key: str, **kw) -> 'WorkflowGraph':
        """Add a directed edge. Returns self for chaining."""
        self.edges.append(WFEdge(from_key, to_key, **kw))
        return self
