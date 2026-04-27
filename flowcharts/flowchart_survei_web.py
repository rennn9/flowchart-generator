# ============================================================
# Flowchart Alur Survei Web — Sistem GASPUL
# ============================================================
# Cara pakai:
#   1. Install: pip install playwright && python -m playwright install chromium
#   2. Jalankan: python flowchart_survei_web.py
#   3. Output: flowchart_survei_web.svg / .png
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

W, H = 900, 2400

lane_defs = [
    ('masyarakat', 60,  380, 'Masyarakat'),
    ('system',     460, 380, 'Sistem'),
]

# ── Layer 1 — Workflow model (WHAT) ──────────────────────────────────────────

wf = WorkflowGraph()

# ── Nodes ─────────────────────────────────────────────────────────────────────

wf.node('mulai',            'terminal',      'MULAI',
        'masyarakat', w=160, h=44)

# Input & cari data
wf.node('input_noreg',      'parallelogram', 'Input Nomor\nRegistrasi',
        'masyarakat')
wf.node('cari_data',        'process',       'Cari Data\nPengajuan',
        'system')
wf.node('dec_ditemukan',    'diamond',       'Data\nDitemukan?',
        'system')
wf.node('out_tdk_ditemukan','parallelogram', 'Data Tidak\nDitemukan',
        'masyarakat')
wf.node('selesai_1',        'terminal',      'SELESAI',
        'masyarakat', w=130, h=44)

# Cek surat balasan
wf.node('tampil_status',    'parallelogram', 'Tampil Hasil\nStatus Pengajuan',
        'system')
wf.node('dec_surat',        'diamond',       'Surat Balasan\nTerbit?',
        'system')
wf.node('out_belum_terbit', 'parallelogram', 'Surat Belum\nTerbit',
        'masyarakat')
wf.node('selesai_2',        'terminal',      'SELESAI',
        'masyarakat', w=130, h=44)

# Cek survei sudah diisi
wf.node('dec_diisi',        'diamond',       'Survei Sudah\nDiisi?',
        'system')
wf.node('out_surat_1',      'parallelogram', 'Surat Balasan\nDapat Diunduh',
        'masyarakat')
wf.node('selesai_3',        'terminal',      'SELESAI',
        'masyarakat', w=130, h=44)

# Form survei
wf.node('klik_survei',      'parallelogram', 'Klik "Isi Survei\nUntuk Akses"',
        'masyarakat')
wf.node('ambil_pertanyaan', 'process',       'Ambil Pertanyaan\nSurvei',
        'system')
wf.node('auto_isi',         'parallelogram', 'Data Pemohon Terisi\nOtomatis\n(Nama, Bidang, Telepon)',
        'system')
wf.node('input_data',       'parallelogram', 'Input: Usia, Jenis Kelamin,\nPendidikan, Pekerjaan',
        'masyarakat')
wf.node('dec_validasi',     'diamond',       'Semua Field\nValid?',
        'system')

# Jawab pertanyaan
wf.node('jawab_pilihan',    'parallelogram', 'Jawab Semua Pertanyaan\nPilihan Ganda',
        'masyarakat')
wf.node('input_saran',      'parallelogram', 'Input Saran / Masukan\n(Opsional)',
        'masyarakat')
wf.node('dec_selesai',      'diamond',       'Semua Pertanyaan\nWajib Terjawab?',
        'system')

# Kirim & simpan
wf.node('kirim_survei',     'parallelogram', 'Kirim Jawaban\nSurvei',
        'masyarakat')
wf.node('simpan_db',        'cylinder',      'Simpan Survei\n&amp; Hitung IKM',
        'system', h=60)
wf.node('perbarui_status',  'process',       'Perbarui Status\nSurvei',
        'system')
wf.node('out_surat_2',      'parallelogram', 'Surat Balasan\nDapat Diunduh',
        'masyarakat')
wf.node('selesai_5',        'terminal',      'SELESAI',
        'masyarakat', w=160, h=44)

# ── Edges ─────────────────────────────────────────────────────────────────────

# Awal
wf.edge('mulai',           'input_noreg')
wf.edge('input_noreg',     'cari_data')
wf.edge('cari_data',       'dec_ditemukan')

# Cek data ditemukan
wf.edge('dec_ditemukan',   'out_tdk_ditemukan', kind='horizontal',
        label='Tidak', color='#E24B4A')
wf.edge('out_tdk_ditemukan','selesai_1')
wf.edge('dec_ditemukan',   'tampil_status',     label='Ya')

# Tampil status → cek surat
wf.edge('tampil_status',   'dec_surat')
wf.edge('dec_surat',       'out_belum_terbit',  kind='horizontal',
        label='Tidak', color='#E24B4A')
wf.edge('out_belum_terbit','selesai_2')
wf.edge('dec_surat',       'dec_diisi',         label='Ya')

# Cek survei sudah diisi
wf.edge('dec_diisi',       'out_surat_1',       kind='horizontal',
        label='Ya', color='#1D9E75')
wf.edge('out_surat_1',     'selesai_3')
wf.edge('dec_diisi',       'klik_survei',       label='Tidak')

# Form survei
wf.edge('klik_survei',     'ambil_pertanyaan')
wf.edge('ambil_pertanyaan','auto_isi')
wf.edge('auto_isi',        'input_data')
wf.edge('input_data',      'dec_validasi')
wf.edge('dec_validasi',    'input_data',        kind='backward', routing='loop_left',
        label='Tidak', color='#E24B4A', margin=40)
wf.edge('dec_validasi',    'jawab_pilihan',     label='Ya')

# Jawab & kirim
wf.edge('jawab_pilihan',   'input_saran')
wf.edge('input_saran',     'dec_selesai')
wf.edge('dec_selesai',     'jawab_pilihan',     kind='backward', routing='loop_left',
        label='Belum', color='#E24B4A', margin=40)
wf.edge('dec_selesai',     'kirim_survei',      label='Ya')

# Simpan & selesai
wf.edge('kirim_survei',    'simpan_db')
wf.edge('simpan_db',       'perbarui_status')
wf.edge('perbarui_status', 'out_surat_2')
wf.edge('out_surat_2',     'selesai_5')

# ── Layer 2 — Layout (WHERE) ─────────────────────────────────────────────────

engine = LayoutEngine(lane_defs, gap=25)
nodes  = engine.compute(wf)

# ── Layer 3 — Render (HOW) ───────────────────────────────────────────────────

renderer = SVGRenderer(W, H,
    title     = 'Flowchart Alur Pengisian Survei — Web GASPUL',
    subtitle  = 'Kantor Wilayah Kementerian Agama Provinsi Sulawesi Barat',
    lane_defs = lane_defs,
)
renderer.draw_nodes(nodes)
renderer.draw_edges(wf.edges, nodes)

FINAL_Y = max(n.bot for n in nodes.values())
LEG_Y   = FINAL_Y + 30
TOTAL_H = LEG_Y + 90

renderer.legend(LEG_Y)
renderer.render(
    str(OUTPUT / 'flowchart_survei_web.svg'),
    str(OUTPUT / 'flowchart_survei_web.png'),
    TOTAL_H,
)
