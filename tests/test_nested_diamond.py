# test_nested_diamond.py — verifies nested diamond inside branch subtree
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'core'))

from flowchart_model    import WorkflowGraph
from flowchart_layout   import LayoutEngine
from flowchart_renderer import SVGRenderer

OUTPUT = Path(__file__).parent.parent / 'output'
OUTPUT.mkdir(exist_ok=True)

lane_defs = [
    ('masyarakat', 60,  380, 'Masyarakat'),
    ('system',     460, 380, 'Sistem'),
]
W, H = 900, 1400

wf = WorkflowGraph()

# Primary chain
wf.node('mulai',     'terminal',  'MULAI',          'masyarakat', w=160, h=44)
wf.node('proses_a',  'process',   'Proses A',        'masyarakat')
wf.node('keputusan', 'diamond',   'Keputusan?',      'system')
# Branch left: contains a nested diamond
wf.node('cabang_b',  'process',   'Cabang B',        'system')
wf.node('nested_d',  'diamond',   'Sub-keputusan?',  'system')
wf.node('sub_ya',    'process',   'Sub Ya',          'system')
wf.node('sub_tidak', 'process',   'Sub Tidak',       'masyarakat')
wf.node('selesai_b', 'terminal',  'SELESAI B',       'system',     w=160, h=44)
# Primary: continues from keputusan
wf.node('lanjut',    'process',   'Lanjut',          'masyarakat')
wf.node('selesai',   'terminal',  'SELESAI',         'masyarakat', w=160, h=44)

# Edges
wf.edge('mulai',     'proses_a')
wf.edge('proses_a',  'keputusan')
# keputusan: left branch → cabang_b → nested_d
wf.edge('keputusan', 'cabang_b',  kind='branch',  label='Cabang')
wf.edge('cabang_b',  'nested_d')
# nested diamond exits
wf.edge('nested_d',  'sub_ya',    kind='branch',  label='Ya',    color='#1D9E75')
wf.edge('nested_d',  'sub_tidak', kind='branch',  label='Tidak', color='#E24B4A')
wf.edge('sub_ya',    'selesai_b')
# keputusan: primary → lanjut
wf.edge('keputusan', 'lanjut',    label='Lanjut')
wf.edge('lanjut',    'selesai')

engine = LayoutEngine(lane_defs, gap=25)
nodes  = engine.compute(wf)

print(f"Nodes placed: {list(nodes.keys())}")
for k, n in nodes.items():
    print(f"  {k:15s} top_y={n.top_y:.0f}  bot={n.bot:.0f}  cx={n.cx:.0f}")

renderer = SVGRenderer(W, H,
    title='Test Nested Diamond',
    subtitle='Verify nested diamond in branch subtree',
    lane_defs=lane_defs,
)
renderer.draw_nodes(nodes)
renderer.draw_edges(wf.edges, nodes)
FINAL_Y = max(n.bot for n in nodes.values())
renderer.legend(FINAL_Y + 30)
renderer.render(str(OUTPUT / 'test_nested_diamond.svg'), str(OUTPUT / 'test_nested_diamond.png'), FINAL_Y + 120)
print("OK — nested diamond test passed.")
