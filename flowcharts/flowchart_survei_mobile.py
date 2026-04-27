# ============================================================
# Flowchart Alur Survei Mobile — Sistem GASPUL
# ============================================================
# Cara pakai:
#   1. Install: pip install playwright && python -m playwright install chromium
#   2. Jalankan: python flowchart_survei_mobile.py
#   3. Output: flowchart_survei_mobile.svg / .png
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

W, H = 900, 2200

lane_defs = [
    ('masyarakat', 60,  380, 'Masyarakat'),
    ('system',     460, 380, 'Sistem'),
]

MAS_CX = 250
SYS_CX = 650
DIA_HW = 150

# ── Layer 1 — Workflow model (WHAT) ──────────────────────────────────────────

wf = WorkflowGraph()

# ── Nodes ─────────────────────────────────────────────────────────────────────

wf.node('mulai',           'terminal',      'MULAI',
        'masyarakat', w=160, h=44)

# Cek template aktif
wf.node('cek_template',    'process',       'Cek Template Survei Aktif\n(GET /api/survey-templates/active)',
        'system')
wf.node('dec_template',    'diamond',       'Template\nAda?',
        'system')
wf.node('out_no_template', 'parallelogram', 'Output: Survei\nTidak Tersedia',
        'masyarakat')
wf.node('selesai_1',       'terminal',      'SELESAI',
        'masyarakat', w=130, h=44)

# Ambil daftar antrian selesai
wf.node('ambil_antrian',   'process',       'Ambil Daftar Antrian Selesai Hari Ini\n(GET /api/antrian/selesai-hari-ini)',
        'system')
wf.node('dec_antrian',     'diamond',       'Antrian\nAda?',
        'system')
wf.node('out_kosong',      'parallelogram', 'Output: Belum Ada\nAntrian Selesai Hari Ini',
        'masyarakat')
wf.node('selesai_2',       'terminal',      'SELESAI',
        'masyarakat', w=130, h=44)

# Tampil dropdown & isi data
wf.node('tampil_dropdown', 'parallelogram', 'Output: Tampil Dropdown\nNomor Antrian',
        'system')
wf.node('pilih_antrian',   'parallelogram', 'Pilih Nomor Antrian\ndari Dropdown',
        'masyarakat')
wf.node('auto_isi',        'parallelogram', 'Auto-isi (readOnly):\nNama, No WA, Bidang, Tanggal',
        'system')
wf.node('input_data',      'parallelogram', 'Input: Usia, Jenis Kelamin,\nPendidikan, Pekerjaan',
        'masyarakat')

# Validasi data
wf.node('dec_validasi',    'diamond',       'Semua Field\nValid?',
        'system')
wf.node('mulai_survey',    'parallelogram', 'Tekan\n"Mulai Survey"',
        'masyarakat')

# Loop jawab pertanyaan
wf.node('jawab_pilihan',   'parallelogram', 'Jawab Pertanyaan\nPilihan Ganda (Berpoin)',
        'masyarakat')
wf.node('input_saran',     'parallelogram', 'Input Saran / Masukan\n(Teks Bebas, Opsional)',
        'masyarakat')
wf.node('dec_selesai',     'diamond',       'Semua Pertanyaan\nWajib Terjawab?',
        'system')

# Submit & simpan
wf.node('submit_survey',   'process',       'Submit Survey\n(POST /api/survey)',
        'system')
wf.node('simpan_ikm',      'process',       'Simpan Survey\n+ Hitung IKM',
        'system')
wf.node('out_sukses',      'parallelogram', 'Output: Konfirmasi\nSurvei Berhasil',
        'masyarakat')
wf.node('selesai_3',       'terminal',      'SELESAI',
        'masyarakat', w=160, h=44)

# ── Edges ─────────────────────────────────────────────────────────────────────

# Start
wf.edge('mulai',           'cek_template')
wf.edge('cek_template',    'dec_template')

# Template check branches
wf.edge('dec_template',    'out_no_template', kind='horizontal',
        label='Tidak', color='#E24B4A')
wf.edge('out_no_template', 'selesai_1')
wf.edge('dec_template',    'ambil_antrian',   label='Ya')

# Antrian check branches
wf.edge('ambil_antrian',   'dec_antrian')
wf.edge('dec_antrian',     'out_kosong',       kind='horizontal',
        label='Kosong', color='#E24B4A')
wf.edge('out_kosong',      'selesai_2')
wf.edge('dec_antrian',     'tampil_dropdown',  label='Ada')

# Data entry flow
wf.edge('tampil_dropdown', 'pilih_antrian')
wf.edge('pilih_antrian',   'auto_isi')
wf.edge('auto_isi',        'input_data')
wf.edge('input_data',      'dec_validasi')

# Validation loop
wf.edge('dec_validasi',    'input_data',       kind='backward', routing='loop_left',
        label='Tidak', color='#E24B4A', margin=40)
wf.edge('dec_validasi',    'mulai_survey',     label='Ya')

# Survey answering flow — two sequential input steps
wf.edge('mulai_survey',    'jawab_pilihan')
wf.edge('jawab_pilihan',   'input_saran')
wf.edge('input_saran',     'dec_selesai')

# Completion check
wf.edge('dec_selesai',     'jawab_pilihan',    kind='backward', routing='loop_left',
        label='Belum', color='#E24B4A', margin=40)
wf.edge('dec_selesai',     'submit_survey',    label='Ya')

# Submit & done
wf.edge('submit_survey',   'simpan_ikm')
wf.edge('simpan_ikm',      'out_sukses')
wf.edge('out_sukses',      'selesai_3')

# ── Layer 2 — Layout (WHERE) ─────────────────────────────────────────────────

engine = LayoutEngine(lane_defs, gap=25)
nodes  = engine.compute(wf)

# ── Layer 3 — Render (HOW) ───────────────────────────────────────────────────

renderer = SVGRenderer(W, H,
    title     = 'Flowchart Alur Pengisian Survei — Mobile GASPUL',
    subtitle  = 'Kantor Wilayah Kementerian Agama Provinsi Sulawesi Barat',
    lane_defs = lane_defs,
)
renderer.draw_nodes(nodes)
renderer.draw_edges(wf.edges, nodes)

FINAL_Y = max(n.bot for n in nodes.values())
LEG_Y   = FINAL_Y + 30
TOTAL_H = LEG_Y + 90

renderer.legend(LEG_Y)
renderer.render(str(OUTPUT / 'flowchart_survei_mobile.svg'), str(OUTPUT / 'flowchart_survei_mobile.png'), TOTAL_H)
