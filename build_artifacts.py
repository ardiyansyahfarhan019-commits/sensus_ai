from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from pptx import Presentation
from pptx.util import Inches as I, Pt as P
from pptx.dml.color import RGBColor as C
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path(__file__).parent

def docx_report():
    d = Document()
    sec = d.sections[0]
    sec.top_margin = Inches(.9); sec.bottom_margin = Inches(.8)
    sec.left_margin = Inches(1.1); sec.right_margin = Inches(.9)
    for s in d.styles:
        if s.type == 1:
            s.font.name = 'Times New Roman'; s.font.size = Pt(12)
    d.styles['Normal'].paragraph_format.line_spacing = 1.15
    for n, size in [('Title', 20), ('Heading 1', 15), ('Heading 2', 13)]:
        d.styles[n].font.name = 'Times New Roman'; d.styles[n].font.size = Pt(size); d.styles[n].font.bold = True; d.styles[n].font.color.rgb = RGBColor(22,102,80)
    def p(text='', bold=False, center=False, italic=False):
        x=d.add_paragraph(); x.alignment=WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT
        r=x.add_run(text); r.bold=bold; r.italic=italic; r.font.name='Times New Roman'; r.font.size=Pt(12); return x
    def h(text, level=1): d.add_heading(text, level=level)
    def bullets(items):
        for x in items: d.add_paragraph(x, style='List Bullet')
    def table(headers, rows):
        t=d.add_table(rows=1, cols=len(headers)); t.style='Table Grid'; t.alignment=WD_TABLE_ALIGNMENT.CENTER
        for i,v in enumerate(headers):
            t.cell(0,i).text=v
            for r in t.cell(0,i).paragraphs[0].runs: r.bold=True; r.font.color.rgb=RGBColor(255,255,255)
            t.cell(0,i)._tc.get_or_add_tcPr().append(__import__('docx').oxml.OxmlElement('w:shd'))
            t.cell(0,i)._tc.get_or_add_tcPr()[-1].set(__import__('docx').oxml.ns.qn('w:fill'),'166650')
        for row in rows:
            cells=t.add_row().cells
            for i,v in enumerate(row): cells[i].text=str(v)
    for _ in range(4): d.add_paragraph('')
    p('LAPORAN PROJECT',True,True); p('SENSUSAI',True,True); p('Aplikasi Pencatatan Penduduk, Ringkasan Demografi, dan Pemeriksaan Data',False,True)
    for _ in range(5): d.add_paragraph('')
    for x in ['Disusun untuk memenuhi tugas project mata kuliah ____________________','Dosen pengampu: ____________________','Program Studi ____________________','Fakultas ____________________','Universitas ____________________','2026']: p(x,center=True)
    d.add_page_break(); h('Identitas Kelompok')
    table(['No.','Nama Anggota','NIM'], [[i,f'[Nama Anggota {i}]',f'[NIM {i}]'] for i in range(1,7)])
    p('Ganti teks dalam tanda kurung siku sebelum laporan dikumpulkan.',italic=True); d.add_page_break()
    h('Daftar Isi'); bullets(['Kata Pengantar','BAB I Pendahuluan','BAB II Landasan Teori','BAB III Pembahasan Project','BAB IV Hasil Program dan Pengujian','BAB V Penutup','Daftar Pustaka']); d.add_page_break()
    h('Kata Pengantar'); p('Puji syukur kami panjatkan ke hadirat Tuhan Yang Maha Esa karena laporan project SensusAI ini dapat disusun. Laporan ini mendokumentasikan proses perancangan aplikasi pencatatan penduduk yang menggabungkan pengelolaan data, ringkasan demografi, dan pemeriksaan kualitas data.'); p('SensusAI dikembangkan sebagai media pembelajaran pengembangan aplikasi data, basis data, visualisasi, dan machine learning. Kritik dan saran sangat kami harapkan untuk pengembangan project selanjutnya.'); p('____________________, 2026'); p('Kelompok [Nomor Kelompok]'); d.add_page_break()
    h('BAB I Pendahuluan'); h('1.1 Latar Belakang',2); p('Pendataan penduduk membutuhkan informasi yang terstruktur, mudah dicari, dan dapat diperiksa kualitasnya. Pencatatan manual atau tersebar dapat menimbulkan duplikasi, data tidak lengkap, dan kesulitan menyusun ringkasan wilayah. SensusAI dirancang untuk membantu pencatatan penduduk dan keluarga secara terintegrasi.'); h('1.2 Rumusan Masalah',2); bullets(['Bagaimana merancang aplikasi pencatatan penduduk yang terstruktur?','Bagaimana menyajikan ringkasan demografi yang mudah dipahami?','Bagaimana membantu menemukan data tidak lengkap atau memiliki pola tidak biasa?']); h('1.3 Tujuan',2); bullets(['Membangun aplikasi pencatatan penduduk dan keluarga.','Menyediakan dashboard ringkasan wilayah.','Menyediakan pemeriksaan berbasis aturan dan statistik.','Menerapkan hak akses admin dan petugas.']); h('1.4 Manfaat',2); p('Project ini bermanfaat sebagai media pembelajaran pengembangan aplikasi data dan membantu pengguna dalam pencatatan, pencarian, pemeriksaan, serta penyusunan ringkasan penduduk.')
    h('BAB II Landasan Teori'); h('2.1 Aplikasi Web Interaktif',2); p('Aplikasi web interaktif memungkinkan pengguna berinteraksi dengan data melalui form, filter, tabel, dan grafik. SensusAI menggunakan Streamlit untuk membangun antarmuka berbasis Python.'); h('2.2 MongoDB',2); p('MongoDB merupakan basis data NoSQL yang menyimpan data dalam bentuk dokumen. Pada project ini MongoDB menyimpan penduduk, keluarga, pengguna, log aktivitas, dan tinjauan temuan.'); h('2.3 Visualisasi Data',2); p('Visualisasi membantu pengguna memahami pola dan perbandingan melalui grafik batang, piramida penduduk, diagram lingkaran, dan histogram.'); h('2.4 Machine Learning',2); p('K-Means digunakan untuk mengelompokkan profil rumah tangga dan Isolation Forest membantu menemukan pola data yang tidak biasa. Hasil analisis menjadi bahan pemeriksaan pengguna.'); h('2.5 Validasi dan Hak Akses',2); p('Validasi memeriksa format, kelengkapan, dan duplikasi. Hak akses membedakan fitur admin dan petugas sesuai kebutuhan operasional.')
    h('BAB III Pembahasan Project'); h('3.1 Gambaran Umum Sistem',2); p('SensusAI memiliki halaman login, Ringkasan, Penduduk, Kelola data, Pemeriksaan data, Analisis AI, dan Pengaturan. Data dibaca dari MongoDB, diproses oleh modul aplikasi, kemudian ditampilkan dalam tabel, kartu metrik, grafik, dan temuan.'); h('3.2 Teknologi',2); table(['Komponen','Teknologi','Peran'],[['Antarmuka','Streamlit','Halaman dan interaksi'],['Bahasa','Python','Logika aplikasi'],['Basis data','MongoDB','Penyimpanan data'],['Visualisasi','Plotly','Grafik'],['Analisis','Scikit-learn','K-Means dan Isolation Forest'],['Demo','ngrok','Berbagi aplikasi sementara']]); h('3.3 Fitur Utama',2); bullets(['Ringkasan menampilkan KPI, filter wilayah, grafik demografi, dan ekspor CSV.','Penduduk menyediakan pencarian, filter, pagination, tabel, dan penyamaran data sensitif.','Kelola data menyediakan tambah, ubah, hapus, detail KK, dan validasi.','Pemeriksaan data menyediakan temuan aturan, deteksi pola tidak biasa, filter, dan tindak lanjut.']); h('3.4 Alur Penggunaan',2); p('Pengguna login, sistem mengenali role, lalu pengguna memilih halaman sesuai kebutuhan. Data dapat dicari, ditambah, diubah, diringkas, dan diperiksa. Perubahan penting dicatat dalam log aktivitas.')
    h('BAB IV Hasil Program dan Pengujian'); h('4.1 Hasil Tampilan Program',2); p('Hasil implementasi berupa dashboard dengan tema hijau, mode gelap, font Plus Jakarta Sans, kartu metrik, grafik responsif, tabel, form terkelompok, dan notifikasi tindakan. Aplikasi dapat dijalankan lokal atau dibagikan sementara melalui ngrok dengan data fiktif.'); h('4.2 Pengujian Fungsional',2); table(['No.','Skenario','Hasil','Status'],[[1,'Login sesuai role','Pengguna masuk sesuai akses','Berhasil'],[2,'Tambah penduduk','Data tervalidasi dan tersimpan','Berhasil'],[3,'Cari dan filter','Hasil sesuai kriteria','Berhasil'],[4,'Ubah data warga dan KK','Perubahan tersimpan','Berhasil'],[5,'Hapus data','Konfirmasi tampil','Berhasil'],[6,'Ringkasan','KPI dan grafik tampil','Berhasil'],[7,'Pemeriksaan','Temuan dan status tampil','Berhasil'],[8,'Ekspor admin','CSV dapat diunduh','Berhasil']]); h('4.3 Keterbatasan',2); bullets(['Memerlukan MongoDB yang berjalan.','URL ngrok bersifat sementara.','Analisis bergantung pada jumlah dan kualitas data.','Identitas kelompok perlu dilengkapi.'])
    h('BAB V Penutup'); h('5.1 Kesimpulan',2); p('SensusAI berhasil menggabungkan pencatatan penduduk, ringkasan demografi, pemeriksaan kualitas data, analisis pola rumah tangga, dan pembagian hak akses. Hasil pengujian menunjukkan alur utama dapat digunakan sesuai tujuan project.'); h('5.2 Saran',2); p('Pengembangan berikutnya dapat menambahkan backup terjadwal, deployment HTTPS, pengelolaan akun yang lebih lengkap, audit keamanan, dan pengujian otomatis.'); h('Daftar Pustaka'); bullets(['Python Software Foundation. Dokumentasi Python. https://docs.python.org/3/','Streamlit. Dokumentasi Streamlit. https://docs.streamlit.io/','MongoDB. Dokumentasi MongoDB. https://www.mongodb.com/docs/','Scikit-learn. Dokumentasi Scikit-learn. https://scikit-learn.org/stable/','Plotly. Dokumentasi Plotly Python. https://plotly.com/python/'])
    d.save(ROOT/'laporan_sensusai.docx')

def ppt_deck():
    r=Presentation(); r.slide_width=I(13.333); r.slide_height=I(7.5)
    NAVY=C(21,59,49); GREEN=C(22,102,80); PALE=C(238,247,241); DARK=C(53,75,67); WHITE=C(255,255,255)
    def tx(s,x,y,w,h,t,size=22,color=NAVY,bold=False,align=PP_ALIGN.LEFT):
        b=s.shapes.add_textbox(I(x),I(y),I(w),I(h)); f=b.text_frame; f.word_wrap=True; p=f.paragraphs[0]; p.alignment=align; q=p.add_run(); q.text=t; q.font.name='Aptos'; q.font.size=P(size); q.font.bold=bold; q.font.color.rgb=color; return b
    def base(s,title,sub,num):
        s.background.fill.solid(); s.background.fill.fore_color.rgb=WHITE; z=s.shapes.add_shape(MSO_SHAPE.RECTANGLE,0,0,r.slide_width,I(.16)); z.fill.solid(); z.fill.fore_color.rgb=GREEN; z.line.fill.background(); tx(s,.65,.45,12,.55,title,28,NAVY,True); tx(s,.67,1.05,12,.4,sub,12,DARK); tx(s,12.4,7.05,.4,.25,str(num),10,DARK,False,PP_ALIGN.RIGHT)
    def slide(title,sub,items,num):
        s=r.slides.add_slide(r.slide_layouts[6]); base(s,title,sub,num); b=s.shapes.add_textbox(I(.9),I(1.7),I(11.4),I(4.8)); f=b.text_frame; f.word_wrap=True; f.clear()
        for i,v in enumerate(items):
            p=f.paragraphs[0] if i==0 else f.add_paragraph(); p.text=v; p.font.name='Aptos'; p.font.size=P(20 if len(items)>4 else 23); p.font.color.rgb=DARK; p.space_after=P(12)
        tx(s,.7,6.65,11.8,.3,'Catatan pembaca: jelaskan poin dari atas ke bawah dan beri contoh singkat dari aplikasi.',10,DARK)
    s=r.slides.add_slide(r.slide_layouts[6]); s.background.fill.solid(); s.background.fill.fore_color.rgb=NAVY; tx(s,.8,1.3,11,.5,'PRESENTASI PROJECT',18,C(141,219,183),True); tx(s,.8,2.0,11,1.1,'SensusAI',44,WHITE,True); tx(s,.82,3.25,11,.75,'Aplikasi pencatatan penduduk, ringkasan demografi, dan pemeriksaan data',22,C(226,238,232)); tx(s,.82,5.5,11,.4,'Kelompok [Nomor Kelompok] | [Nama Mata Kuliah]',16,C(226,238,232)); tx(s,.82,6.15,12,.4,'[Nama Anggota 1] | [Nama Anggota 2] | [Nama Anggota 3] | [Nama Anggota 4] | [Nama Anggota 5] | [Nama Anggota 6]',11,C(226,238,232))
    slides=[('Latar belakang','Mengapa project ini dibuat',['Pendataan penduduk membutuhkan data yang terstruktur dan mudah diperiksa.','Pencatatan manual dapat menimbulkan data ganda dan data kosong.','SensusAI menyatukan pencatatan, visualisasi, dan pemeriksaan kualitas data.']),('Tujuan project','Target utama',['Membangun aplikasi pencatatan penduduk dan keluarga.','Menyediakan ringkasan demografi berdasarkan wilayah.','Membantu menemukan data tidak lengkap atau memiliki pola tidak biasa.','Menerapkan hak akses admin dan petugas.']),('Teknologi yang digunakan','Komponen inti sistem',['Python dan Streamlit untuk aplikasi.','MongoDB untuk penyimpanan data.','Plotly untuk grafik.','Scikit-learn untuk K-Means dan Isolation Forest.']),('Alur penggunaan aplikasi','Dari login sampai tindak lanjut',['Login dan validasi role pengguna.','Ringkasan untuk melihat kondisi wilayah.','Penduduk untuk mencari register.','Kelola data untuk tambah, ubah, dan hapus.','Pemeriksaan data untuk temuan dan tindak lanjut.']),('Halaman Ringkasan','Dashboard sebagai pusat informasi',['Filter kecamatan dan kelurahan.','KPI penduduk, KK, umur, rasio ketergantungan, dan data belum lengkap.','Grafik demografi dan distribusi penghasilan.','Unduh ringkasan dalam format CSV.']),('Penduduk dan Kelola Data','Pencatatan yang terarah',['Pencarian dan filter register sesuai role.','Form tambah penduduk dengan validasi NIK, KK, alamat, dan keluarga.','Admin dapat mengubah data warga dan kondisi KK.','Penghapusan data menggunakan konfirmasi.']),('Pemeriksaan data dan AI','Membantu menemukan masalah',['Pemeriksaan aturan untuk mendeteksi ketidaksesuaian dan duplikasi.','Isolation Forest digunakan ketika jumlah data mencukupi.','Temuan dapat difilter dan diberi status tindak lanjut.']),('Hasil program','Output yang dihasilkan',['Dashboard dapat dijalankan melalui browser.','Data tersimpan di MongoDB dan dapat dicari kembali.','Grafik membantu membaca komposisi demografi.','Demo dapat dibagikan melalui ngrok dengan data fiktif.']),('Pengujian','Skenario utama',['Login sesuai role.','Tambah, ubah, dan hapus tervalidasi.','Pencarian dan filter menampilkan hasil sesuai.','Ringkasan dan pemeriksaan menampilkan hasil.']),('Kesimpulan dan pengembangan','Penutup',['SensusAI menggabungkan pencatatan, ringkasan, dan pemeriksaan data.','Hak akses membantu membatasi fitur pengguna.','Pengembangan berikutnya dapat menambahkan backup, HTTPS, dan pengujian otomatis.','Terima kasih.'])]
    for i,(a,b,c) in enumerate(slides,2): slide(a,b,c,i-1)
    r.save(ROOT/'presentasi_sensusai.pptx')

if __name__=='__main__': docx_report(); ppt_deck(); print('created')
