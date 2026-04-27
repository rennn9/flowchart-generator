# ============================================================
# Flowchart Alur Pengajuan Layanan Publik — Sistem GASPUL
# ============================================================
# Cara pakai:
#   1. Install: pip install playwright && python -m playwright install chromium
#   2. Jalankan: python flowchart_layanan_publik.py
#   3. Output: flowchart_layanan_publik.svg / .png (folder yang sama)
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

W   = 2000
H   = 2900

MAS_CX  = 250
OPR_CX  = 650
OPB_CX  = 1050
SYS_CX  = 1450
DIA_HW  = 150

lane_defs = [
    ('masyarakat', 60,   380, 'Masyarakat'),
    ('operator',   460,  380, 'Operator'),
    ('op_bidang',  860,  380, 'Operator Bidang'),
    ('system',     1260, 380, 'Sistem'),
]

# ── Layer 1 — Workflow model (WHAT) ──────────────────────────────────────────

wf = WorkflowGraph()

# ── Main chain — Masyarakat side
wf.node('mulai',      'terminal',      'MULAI',                              'masyarakat', w=200, h=44)
wf.node('buka',       'process',       'Buka Form\nPengajuan Layanan Publik','masyarakat')
wf.node('nik',        'parallelogram', 'Input NIK\n(16 digit angka)',        'masyarakat')
wf.node('val_nik',    'diamond',       'NIK valid\n16 digit?',              'masyarakat')
wf.node('data',       'parallelogram', 'Input Nama, Telepon,\nEmail (opsional)', 'masyarakat')
wf.node('upload',     'parallelogram', 'Upload Berkas\n(PDF, maks 2MB)',     'masyarakat')
wf.node('val_berkas', 'diamond',       'Format PDF\n&amp; ukuran valid?',    'masyarakat')
wf.node('submit',     'parallelogram', 'Kirim Pengajuan',                   'masyarakat')

# ── System processing
wf.node('gen',        'process',       'Generate Nomor\nRegistrasi Otomatis','system')
wf.node('simpan',     'process',       'Pengajuan Tersimpan\ndi Database',  'system')
wf.node('noreg',      'parallelogram', 'Terima Nomor\nRegistrasi',          'masyarakat')

# ── Operator verification
wf.node('opr_lihat',  'process',       'Lihat Daftar\nPengajuan Masuk',     'operator')
wf.node('opr_cek',    'process',       'Cek Kelengkapan\nDokumen',          'operator')
wf.node('opr_kirim',  'process',       'Kirim ke\nVerifikasi Bidang',       'operator')

# ── Operator Bidang evaluation
wf.node('opb_lihat',  'process',       'Lihat Detail\nPengajuan Bidang',    'op_bidang')
wf.node('eval',       'diamond',       'Hasil\nEvaluasi?',                  'op_bidang')

# eval primary/down exit → Perlu Perbaikan path
wf.node('perbaikan_box', 'process',   'Perlu\nPerbaikan',  'op_bidang', w=160, h=52)
# Dashed cross-lane to Masyarakat (primary, styled dashed)
wf.node('cek',        'process',       'Cek Status\nPengajuan Berkala',     'masyarakat')
wf.node('upd',        'parallelogram', 'Upload Dokumen\nPerbaikan (PDF, 5MB)','masyarakat')
wf.node('reeval',     'process',       'Evaluasi Ulang\nDokumen Perbaikan', 'op_bidang')

# eval branch left → Diterima path  (x_override = DITERIMA_CX)
DITERIMA_CX  = OPB_CX - 200   # 850
DITOLAK_CX   = OPB_CX + 200   # 1250
wf.node('diterima_box','process',      'Diterima',          'op_bidang', w=160, h=52, x_override=DITERIMA_CX)
wf.node('surat',      'process',       'Upload\nSurat Balasan','op_bidang', w=160, h=52, x_override=DITERIMA_CX)
wf.node('selesai',    'terminal',      'SELESAI',           'op_bidang', w=160, h=44, x_override=DITERIMA_CX)

# eval branch right → Ditolak terminal
wf.node('ditolak',    'terminal',      'DITOLAK',           'op_bidang', w=160, h=44, x_override=DITOLAK_CX)

# ── Edges ─────────────────────────────────────────────────────────────────────

# Masyarakat main flow
wf.edge('mulai',     'buka')
wf.edge('buka',      'nik')
wf.edge('nik',       'val_nik')
wf.edge('val_nik',   'data',        label='Ya')
# NIK invalid: loop right back to nik input
wf.edge('val_nik',   'nik',         kind='backward', routing='loop_right',
        label='Tidak', color='#E24B4A', margin=40)
wf.edge('data',      'upload')
wf.edge('upload',    'val_berkas')
wf.edge('val_berkas','submit',      label='Ya')
# Berkas invalid: loop left back to upload
wf.edge('val_berkas','upload',      kind='backward', routing='loop_left',
        label='Tidak', color='#E24B4A', margin=50)

# Cross to System
wf.edge('submit',    'gen')
wf.edge('gen',       'simpan')
# Cross back to Masyarakat (enter noreg at parallelogram top center)
wf.edge('simpan',    'noreg')

# Cross to Operator
wf.edge('noreg',     'opr_lihat')
wf.edge('opr_lihat', 'opr_cek')
wf.edge('opr_cek',   'opr_kirim')

# Cross to Operator Bidang
wf.edge('opr_kirim', 'opb_lihat')
wf.edge('opb_lihat', 'eval')

# eval → Perbaikan (primary/down, same x as eval)
wf.edge('eval',      'perbaikan_box', label='Perlu\nPerbaikan')
# Cross-lane dashed notification to Masyarakat
wf.edge('perbaikan_box', 'cek',     color='#BA7517', dashed=True)
wf.edge('cek',       'upd')
wf.edge('upd',       'reeval')
# Backward loop: reeval → eval (right margin loop)
wf.edge('reeval',    'eval',         kind='backward', routing='loop_right',
        label='Evaluasi ulang', color='#378ADD', dashed=True, margin=70)

# eval → Diterima (branch left)
wf.edge('eval',      'diterima_box', kind='branch', label='Diterima', color='#1D9E75')
wf.edge('diterima_box','surat',      color='#1D9E75')
wf.edge('surat',     'selesai',      color='#1D9E75')

# eval → Ditolak (branch right, goes direct to terminal)
wf.edge('eval',      'ditolak',      kind='branch', label='Ditolak', color='#E24B4A')

# ── Layer 2 — Layout (WHERE) ─────────────────────────────────────────────────

engine = LayoutEngine(lane_defs, gap=25)
nodes  = engine.compute(wf)

# ── Layer 3 — Render (HOW) ───────────────────────────────────────────────────

renderer = SVGRenderer(W, H,
    title     = 'Flowchart Alur Pengajuan Layanan Publik — Sistem GASPUL',
    subtitle  = 'Kantor Wilayah Kementerian Agama Provinsi Sulawesi Barat',
    lane_defs = lane_defs,
)
renderer.draw_nodes(nodes)
renderer.draw_edges(wf.edges, nodes)

FINAL_Y  = max(n.bot for n in nodes.values())
LEG_Y    = FINAL_Y + 30
TOTAL_H  = LEG_Y + 90

renderer.legend(LEG_Y)
renderer.render(str(OUTPUT / 'flowchart_layanan_publik.svg'), str(OUTPUT / 'flowchart_layanan_publik.png'), TOTAL_H)
