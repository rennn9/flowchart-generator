# ============================================================
# Flowchart Alur Antrian — Sistem GASPUL
# ============================================================
# Cara pakai:
#   1. Install: pip install playwright && python -m playwright install chromium
#   2. Jalankan: python flowchart_antrian.py
#   3. Output: flowchart_antrian.svg / .png (folder yang sama)
# ============================================================

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / 'core'))

from flowchart_model    import WorkflowGraph
from flowchart_layout   import LayoutEngine
from flowchart_renderer import SVGRenderer

OUTPUT = Path(__file__).parent.parent / 'output'
OUTPUT.mkdir(exist_ok=True)

# ── Canvas & lane config ──────────────────────────────────────────────────────

W   = 1300
H   = 1600

MAS_CX = 250
SYS_CX = 650
OPR_CX = 1050
DIA_HW = 150

lane_defs = [
    ('masyarakat', 60,  380, 'Masyarakat'),
    ('system',     460, 380, 'Sistem'),
    ('operator',   860, 380, 'Operator'),
]

# ── Layer 1 — Workflow model (WHAT) ──────────────────────────────────────────

wf = WorkflowGraph()

# Nodes
wf.node('mulai',    'terminal',      'MULAI',                                  'masyarakat', w=180, h=44)
wf.node('buka',     'process',       'Buka Form Antrian',                      'masyarakat')
wf.node('pilih',    'parallelogram', 'Pilih Bidang Layanan\n&amp; Tanggal (Hari ini / Besok)', 'masyarakat')
wf.node('cek_hari', 'diamond',       'Hari Kerja?\n(Senin–Jumat)',        'system')
wf.node('err',      'process',       'Tampil Pesan:\nTanggal Tidak Tersedia',  'masyarakat')
wf.node('selesai1', 'terminal',      'SELESAI',                                'masyarakat', w=180, h=44)
wf.node('input',    'parallelogram', 'Input Nama, No. HP,\nAlamat, Email, Keterangan', 'masyarakat')
wf.node('val',      'diamond',       'Semua\nField Valid?',                    'system')
wf.node('gen',      'process',       'Generate Nomor\nAntrian Otomatis',       'system')
wf.node('simpan',   'process',       'Simpan Antrian\nke Database',            'system')
wf.node('tiket',    'parallelogram', 'Output: Tiket PDF\n+ QR Code diterima',  'masyarakat')
wf.node('lihat',    'process',       'Lihat Daftar\nAntrian',                  'operator')
wf.node('panggil',  'process',       'Panggil Nomor\nAntrian',                 'operator')
wf.node('update',   'process',       'Update Status\nAntrian',                 'operator')
wf.node('status',   'diamond',       'Status?',                                'operator')
# Terminals sit at diamond left/right tips — use x_override
wf.node('selesai2', 'terminal', 'SELESAI', 'operator', w=130, h=44, x_override=OPR_CX - DIA_HW)
wf.node('batal',    'terminal', 'BATAL',   'operator', w=130, h=44, x_override=OPR_CX + DIA_HW)

# Edges
wf.edge('mulai',    'buka')
wf.edge('buka',     'pilih')
wf.edge('pilih',    'cek_hari')
# Tidak: horizontal exit to error message in MAS lane
wf.edge('cek_hari', 'err',      kind='horizontal', label='Tidak', color='#E24B4A')
wf.edge('err',      'selesai1')
# Ya: via_y set after layout so horizontal segment clears SELESAI_1 terminal
wf.edge('cek_hari', 'input',    label='Ya')
wf.edge('input',    'val')
wf.edge('val',      'gen',      label='Ya')
# Tidak: feedback loop left back to input
wf.edge('val',      'input',    kind='backward', routing='loop_left',
        label='Tidak', color='#E24B4A', margin=44)
wf.edge('gen',      'simpan')
wf.edge('simpan',   'tiket')
wf.edge('tiket',    'lihat')
wf.edge('lihat',    'panggil')
wf.edge('panggil',  'update')
wf.edge('update',   'status')
wf.edge('status',   'selesai2', kind='branch', label='Selesai', color='#1D9E75')
wf.edge('status',   'batal',    kind='branch', label='Batal',   color='#E24B4A')

# ── Layer 2 — Layout (WHERE) ─────────────────────────────────────────────────

engine = LayoutEngine(lane_defs, gap=25)
nodes  = engine.compute(wf)

# Patch via_y for cek_hari→input: route horizontal below SELESAI_1 terminal
# so the path doesn't visually cross through the SELESAI_1 node.
for edge in wf.edges:
    if edge.from_key == 'cek_hari' and edge.to_key == 'input':
        edge.via_y = int(nodes['selesai1'].bot) + 10
        break

# ── Layer 3 — Render (HOW) ───────────────────────────────────────────────────

renderer = SVGRenderer(W, H,
    title    = 'Flowchart Alur Antrian — Sistem GASPUL',
    subtitle = 'Kantor Wilayah Kementerian Agama Provinsi Sulawesi Barat',
    lane_defs = lane_defs,
)
renderer.draw_nodes(nodes)
renderer.draw_edges(wf.edges, nodes)

FINAL_Y  = max(n.bot for n in nodes.values())
LEG_Y    = FINAL_Y + 30
TOTAL_H  = LEG_Y + 90

renderer.legend(LEG_Y)
renderer.render(str(OUTPUT / 'flowchart_antrian.svg'), str(OUTPUT / 'flowchart_antrian.png'), TOTAL_H)
