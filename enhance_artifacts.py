from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.util import Inches as I, Pt as P
from pptx.dml.color import RGBColor as C
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

ROOT=Path(__file__).parent
GREEN='166650'; DARK='153b31'; PALE='eef7f1'; GOLD='d68a31'; INK='38554b'

def fill_cell(cell, color):
    tc=cell._tc.get_or_add_tcPr(); sh=OxmlElement('w:shd'); sh.set(qn('w:fill'),color); tc.append(sh)
def set_repeat_header(row):
    trPr=row._tr.get_or_add_trPr(); el=OxmlElement('w:tblHeader'); el.set(qn('w:val'),'true'); trPr.append(el)
def enhance_docx():
    path=ROOT/'laporan_sensusai.docx'; d=Document(path)
    sec=d.sections[0]; sec.top_margin=Inches(.85); sec.bottom_margin=Inches(.75); sec.left_margin=Inches(1.0); sec.right_margin=Inches(.85)
    for style in d.styles:
        if style.type==1:
            style.font.name='Aptos'; style._element.rPr.rFonts.set(qn('w:eastAsia'),'Aptos')
    normal=d.styles['Normal']; normal.font.name='Aptos'; normal.font.size=Pt(11); normal.font.color.rgb=RGBColor(45,64,57); normal.paragraph_format.line_spacing=1.12; normal.paragraph_format.space_after=Pt(7)
    for name,size in [('Heading 1',16),('Heading 2',13),('Title',25)]:
        s=d.styles[name]; s.font.name='Aptos Display'; s.font.size=Pt(size); s.font.bold=True; s.font.color.rgb=RGBColor(22,102,80); s.paragraph_format.space_before=Pt(12); s.paragraph_format.space_after=Pt(6)
    # cover title treatment
    for p in d.paragraphs[:20]:
        txt=p.text.strip()
        if txt=='LAPORAN PROJECT':
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs: r.font.name='Aptos Display'; r.font.size=Pt(16); r.font.bold=True; r.font.color.rgb=RGBColor(214,138,49)
        if txt=='SENSUSAI':
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs: r.font.name='Aptos Display'; r.font.size=Pt(34); r.font.bold=True; r.font.color.rgb=RGBColor(22,102,80)
    # style tables
    for table in d.tables:
        table.alignment=WD_TABLE_ALIGNMENT.CENTER
        table.autofit=True
        set_repeat_header(table.rows[0])
        for i,row in enumerate(table.rows):
            for cell in row.cells:
                cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                for p in cell.paragraphs:
                    p.paragraph_format.space_after=Pt(2)
                    for r in p.runs: r.font.name='Aptos'; r.font.size=Pt(9.5)
                if i==0:
                    fill_cell(cell,GREEN)
                    for p in cell.paragraphs:
                        for r in p.runs: r.font.bold=True; r.font.color.rgb=RGBColor(255,255,255)
                elif i%2==0: fill_cell(cell,'F3F8F4')
    # Header/footer
    header=sec.header.paragraphs[0]; header.text='SENSUSAI  |  LAPORAN PROJECT'; header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    for r in header.runs: r.font.name='Aptos'; r.font.size=Pt(8); r.font.bold=True; r.font.color.rgb=RGBColor(22,102,80)
    footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    footer.text='SensusAI  •  Kelompok [Nomor Kelompok]  •  2026'
    for r in footer.runs: r.font.name='Aptos'; r.font.size=Pt(8); r.font.color.rgb=RGBColor(90,108,100)
    d.save(path)

def deck():
    out=ROOT/'presentasi_sensusai.pptx'; prs=Presentation(); prs.slide_width=I(13.333); prs.slide_height=I(7.5)
    NAVY=C(21,59,49); GREEN=C(22,102,80); PALEC=C(238,247,241); GOLD=C(214,138,49); INK=C(56,85,75); WHITE=C(255,255,255); LIGHT=C(226,238,232)
    def text(s,x,y,w,h,t,size=18,color=INK,bold=False,align=PP_ALIGN.LEFT):
        b=s.shapes.add_textbox(I(x),I(y),I(w),I(h)); tf=b.text_frame; tf.word_wrap=True; tf.margin_left=I(.03); tf.margin_right=I(.03); p=tf.paragraphs[0]; p.alignment=align; r=p.add_run(); r.text=t; r.font.name='Aptos'; r.font.size=P(size); r.font.bold=bold; r.font.color.rgb=color; return b
    def rect(s,x,y,w,h,color,rad=True,line=None):
        sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rad else MSO_SHAPE.RECTANGLE,I(x),I(y),I(w),I(h)); sh.fill.solid(); sh.fill.fore_color.rgb=color; sh.line.color.rgb=line or color; return sh
    def base(title,sub,num):
        s=prs.slides.add_slide(prs.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb=WHITE
        rect(s,0,0,13.333,.14,GREEN,False); text(s,.7,.4,12,.45,title,28,NAVY,True); text(s,.72,.92,11.5,.35,sub,12,INK)
        text(s,12.25,7.04,.45,.22,f'{num:02}',10,INK,True,PP_ALIGN.RIGHT); text(s,.72,7.04,4,.22,'SENSUSAI  /  PROJECT PRESENTATION',9,INK)
        return s
    def card(s,x,y,w,h,kicker,title,body,accent=GREEN):
        rect(s,x,y,w,h,PALEC,True,PALEC); rect(s,x,y,.08,h,accent,False,accent); text(s,x+.25,y+.25,w-.45,.22,kicker.upper(),10,accent,True); text(s,x+.25,y+.62,w-.45,.45,title,18,NAVY,True); text(s,x+.25,y+1.18,w-.45,h-1.35,body,13,INK)
    # cover
    s=prs.slides.add_slide(prs.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb=NAVY
    rect(s,8.7,0,4.633,7.5,GREEN,False,GREEN); rect(s,10.05,1.05,2.15,2.15,C(141,219,183),True,C(141,219,183)); rect(s,10.48,1.48,1.3,1.3,NAVY,True,NAVY)
    text(s,.8,1.1,5.5,.3,'PROJECT REPORT  /  2026',12,C(141,219,183),True); text(s,.8,1.75,7.2,1.4,'SensusAI',46,WHITE,True); text(s,.82,3.35,6.7,1.0,'Aplikasi pencatatan penduduk, ringkasan demografi, dan pemeriksaan data',22,LIGHT); text(s,.82,5.55,6.8,.35,'Kelompok [Nomor Kelompok]  |  [Nama Mata Kuliah]',13,LIGHT); text(s,.82,6.18,7.1,.65,'[Nama Anggota 1]  •  [Nama Anggota 2]  •  [Nama Anggota 3]\n[Nama Anggota 4]  •  [Nama Anggota 5]  •  [Nama Anggota 6]',11,LIGHT)
    # agenda
    s=base('Alur presentasi','Urutan pembahasan project',2); card(s,.8,1.65,3.7,3.8,'01','Masalah dan tujuan','Mengapa aplikasi ini dibuat dan masalah data yang ingin dibantu.'); card(s,4.82,1.65,3.7,3.8,'02','Cara kerja sistem','Teknologi, alur pengguna, dan pembagian role.'); card(s,8.84,1.65,3.7,3.8,'03','Hasil dan evaluasi','Fitur utama, pengujian, dan pengembangan berikutnya.',GOLD)
    slides=[('Latar belakang','Masalah yang melandasi project', [('KONTEKS','Pendataan penduduk','Data perlu terstruktur, mudah dicari, dan dapat diperiksa.'),('RISIKO','Pencatatan tersebar','Duplikasi dan data kosong menyulitkan ringkasan wilayah.'),('RESPONS','SensusAI','Satu aplikasi untuk pencatatan, visualisasi, dan pemeriksaan.')]),('Tujuan project','Target yang ingin dicapai',[('01','Pencatatan','Mencatat penduduk dan keluarga secara terstruktur.'),('02','Ringkasan','Menyajikan demografi berdasarkan wilayah.'),('03','Validasi','Menemukan data tidak lengkap atau memiliki pola tidak biasa.')]),('Teknologi','Komponen inti sistem',[('FRONTEND','Streamlit','Membangun halaman, form, navigasi, tabel, dan grafik.'),('DATABASE','MongoDB','Menyimpan penduduk, keluarga, pengguna, dan log.'),('ANALYTICS','Scikit-learn','K-Means untuk kelompok dan Isolation Forest untuk outlier.')]),('Alur penggunaan','Dari login sampai tindak lanjut',[('01','Login','Sistem memvalidasi akun dan mengenali role.'),('02','Kelola','Pengguna mencari, menambah, atau mengubah data.'),('03','Periksa','Temuan ditinjau dan diberi status tindak lanjut.')]),('Ringkasan penduduk','Dashboard untuk membaca kondisi wilayah',[('KPI','Indikator utama','Total penduduk, jumlah KK, rata-rata umur, rasio ketergantungan, dan data belum lengkap.'),('FILTER','Cakupan wilayah','Kecamatan dan kelurahan dapat dipilih untuk mempersempit analisis.'),('VISUAL','Grafik','Piramida umur, pendidikan, pekerjaan, agama, dan penghasilan.')]),('Penduduk dan Kelola data','Pencatatan yang terarah',[('REGISTER','Cari dan filter','Pencarian, filter, pagination, dan tabel register.'),('FORM','Input terstruktur','Identitas, keluarga, pendidikan, pekerjaan, dan alamat.'),('CONTROL','Aman digunakan','Validasi, simulasi, konfirmasi hapus, dan hak akses.')]),('Pemeriksaan data','Membantu menemukan masalah',[('RULES','Pemeriksaan aturan','Mendeteksi ketidaksesuaian, data ganda, dan isian yang perlu diperiksa.'),('AI','Analisis pola','Isolation Forest digunakan ketika data mencukupi.'),('FOLLOW-UP','Tindak lanjut','Status, catatan pemeriksa, dan waktu tinjauan disimpan.')]),('Hasil program','Apa yang dihasilkan',[('OUTPUT','Dashboard interaktif','Data tersaji dalam kartu metrik, tabel, dan grafik.'),('ACCESS','Role pengguna','Fitur admin dan petugas mengikuti kebutuhan akses.'),('DEMO','Berbagi sementara','Aplikasi dapat dibuka melalui ngrok menggunakan data fiktif.')]),('Pengujian','Skenario utama yang diuji',[('LOGIN','Login','Admin dan petugas masuk sesuai role.'),('CRUD','Data','Tambah, ubah, hapus, pencarian, dan filter berjalan.'),('CHECK','Pemeriksaan','Temuan dan status tindak lanjut tampil.')]),('Penutup','Kesimpulan dan pengembangan',[('KESIMPULAN','Satu alur data','SensusAI menyatukan pencatatan, ringkasan, dan pemeriksaan.'),('NILAI','Mudah ditinjau','Dashboard dan status temuan membantu membaca kondisi data.'),('LANJUTAN','Tahap berikutnya','Backup terjadwal, HTTPS, dan pengujian otomatis.')])]
    for num,(title,sub,cards) in enumerate(slides,3):
        s=base(title,sub,num)
        for i,(k,t,b) in enumerate(cards): card(s,.8+i*4.05,1.65,3.65,4.25,k,t,b,[GREEN,C(55,122,164),GOLD][i])
    prs.save(out)

if __name__=='__main__': enhance_docx(); deck(); print('enhanced')
