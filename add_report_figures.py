from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.shared import Inches, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph

ROOT=Path(__file__).parent
ASSET=ROOT/'report_figures'; ASSET.mkdir(exist_ok=True)
try:
    FONT='/Windows/Fonts/arial.ttf'; BOLD='/Windows/Fonts/arialbd.ttf'
    f=lambda n,b=False: ImageFont.truetype(BOLD if b else FONT,n)
except Exception:
    f=lambda n,b=False: ImageFont.load_default()

GREEN='#166650'; PALE='#EEF7F1'; DARK='#153B31'; MUTED='#64766D'; GOLD='#D68A31'; LINE='#D8E4DC'; WHITE='#FFFFFF'

def frame(title,subtitle):
    im=Image.new('RGB',(1400,800),'#F8FAF7'); d=ImageDraw.Draw(im)
    d.rectangle((0,0,1400,70),fill=WHITE); d.line((0,69,1400,69),fill=LINE,width=2)
    d.rounded_rectangle((34,18,66,50),radius=7,fill=GREEN); d.polygon([(50,24),(60,32),(60,49),(40,49),(40,32)],fill=WHITE)
    d.text((85,20),'SensusAI',font=f(24,True),fill=DARK); d.text((930,22),'Ringkasan   Penduduk   Kelola data   Pemeriksaan',font=f(14),fill=MUTED)
    d.text((48,102),title,font=f(34,True),fill=DARK); d.text((48,148),subtitle,font=f(16),fill=MUTED)
    return im,d
def card(d,x,y,w,h,label,value,accent=GREEN):
    d.rounded_rectangle((x,y,x+w,y+h),radius=10,fill=WHITE,outline=LINE,width=2); d.text((x+20,y+16),label,font=f(14),fill=MUTED); d.text((x+20,y+47),value,font=f(27,True),fill=accent)
def save_dashboard():
    im,d=frame('Ringkasan penduduk','Pantau jumlah penduduk, keluarga, dan kondisi data berdasarkan wilayah.')
    d.rounded_rectangle((48,190,390,245),radius=8,fill=WHITE,outline=LINE,width=2); d.text((65,205),'Kecamatan: Semua kecamatan',font=f(15),fill=DARK)
    d.rounded_rectangle((410,190,752,245),radius=8,fill=WHITE,outline=LINE,width=2); d.text((427,205),'Kelurahan: Semua kelurahan',font=f(15),fill=DARK)
    d.rounded_rectangle((1030,190,1350,245),radius=8,fill=GREEN); d.text((1095,205),'Unduh ringkasan CSV',font=f(15,True),fill=WHITE)
    for i,(lab,val) in enumerate([('Total Penduduk','800'),('Jumlah KK','245'),('Rata-rata Umur','34.8 th'),('Rasio Ketergantungan','48.2%'),('Data belum lengkap','12')]): card(d,48+i*264,275,240,105,lab,val,[GREEN,'#377AA4',GOLD,'#C26144','#893D32'][i])
    d.rounded_rectangle((48,420,790,735),radius=12,fill=WHITE,outline=LINE,width=2); d.text((70,445),'Penduduk per Kecamatan',font=f(20,True),fill=DARK)
    for i,(lab,val) in enumerate([('Kecamatan A',380),('Kecamatan B',270),('Kecamatan C',150)]):
        y=515+i*65; d.text((72,y),lab,font=f(15),fill=MUTED); d.rounded_rectangle((210,y+2,700,y+27),radius=6,fill='#E4EEE8'); d.rounded_rectangle((210,y+2,210+val,y+27),radius=6,fill=GREEN); d.text((715,y),str(val),font=f(15,True),fill=DARK)
    d.rounded_rectangle((820,420,1350,735),radius=12,fill=WHITE,outline=LINE,width=2); d.text((845,445),'Piramida Penduduk',font=f(20,True),fill=DARK)
    for i in range(5):
        y=515+i*42; d.rectangle((1090-70+i*5,y,1090,y+22),fill='#197A75'); d.rectangle((1090,y,1090+90-i*8,y+22),fill='#DB8258')
    im.save(ASSET/'tampilan_ringkasan.png')
def save_register():
    im,d=frame('Penduduk','Telusuri register berdasarkan nama dan wilayah, lalu buka data untuk ditinjau.')
    d.rounded_rectangle((48,190,850,245),radius=8,fill=WHITE,outline=LINE,width=2); d.text((68,205),'Cari nama, NIK, atau nomor KK',font=f(15),fill=MUTED)
    d.rounded_rectangle((875,190,1040,245),radius=8,fill=PALE,outline=GREEN,width=2); d.text((920,205),'Filter',font=f(15,True),fill=GREEN)
    d.rounded_rectangle((1060,190,1350,245),radius=8,fill=GREEN); d.text((1145,205),'Unduh CSV',font=f(15,True),fill=WHITE)
    d.text((50,280),'Menampilkan 50 dari 800 hasil  ·  halaman 1 dari 16',font=f(14),fill=MUTED)
    d.rounded_rectangle((48,315,1350,715),radius=12,fill=WHITE,outline=LINE,width=2)
    cols=[('Nama',80),('Kelurahan',330),('Kecamatan',540),('Umur',770),('NIK',875),('Nomor KK',1080)]
    d.rectangle((48,315,1350,365),fill=GREEN)
    for lab,x in cols: d.text((x,330),lab,font=f(15,True),fill=WHITE)
    rows=[('Siti Aminah','Sukamaju','Cempaka','34','3276••••••••1234','3276••••••••5678'),('Budi Santoso','Mekarsari','Cempaka','42','3276••••••••2281','3276••••••••9981'),('Dewi Lestari','Sukamaju','Melati','28','3276••••••••3088','3276••••••••4412'),('Andi Pratama','Harapan','Melati','51','3276••••••••4020','3276••••••••5531')]
    for i,row in enumerate(rows):
        y=365+i*75
        if i%2==0:d.rectangle((48,y,1350,y+75),fill='#F3F8F4')
        for (lab,x),v in zip(cols,row): d.text((x,y+27),v,font=f(14,lab=='Nama'),fill=DARK)
    im.save(ASSET/'tampilan_penduduk.png')
def save_check():
    im,d=frame('Pemeriksaan data','Temukan ketidaksesuaian dan simpan tindak lanjut pemeriksaan.')
    for i,(lab,val,col) in enumerate([('Total diperiksa','800',GREEN),('Pelanggaran aturan','14','#C26144'),('Pola tidak biasa','7',GOLD),('Sudah ditinjau','9','#377AA4')]): card(d,48+i*320,190,295,105,lab,val,col)
    d.text((50,340),'Temuan data',font=f(22,True),fill=DARK); d.rounded_rectangle((230,330,480,380),radius=8,fill=PALE,outline=GREEN,width=2); d.text((280,347),'Semua (21)',font=f(14,True),fill=GREEN); d.rounded_rectangle((500,330,770,380),radius=8,fill=WHITE,outline=LINE,width=2); d.text((530,347),'Pelanggaran aturan (14)',font=f(14),fill=MUTED)
    d.rounded_rectangle((48,410,1350,715),radius=12,fill=WHITE,outline=LINE,width=2)
    d.rectangle((48,410,1350,460),fill=GREEN)
    for lab,x in [('Jenis temuan',75),('Warga terdampak',370),('Status tindak lanjut',700),('Aksi',1110)]: d.text((x,425),lab,font=f(15,True),fill=WHITE)
    rows=[('NIK tidak cocok tanggal lahir','6 warga','Perlu diperiksa','Tinjau'),('Data ganda','5 warga','Diperbaiki','Buka'),('Pola pendapatan tidak biasa','7 warga','Dikonfirmasi benar','Tinjau')]
    for i,row in enumerate(rows):
        y=460+i*80
        if i%2==0:d.rectangle((48,y,1350,y+80),fill='#F3F8F4')
        for (lab,x),v in zip([('x',75),('x',370),('x',700),('x',1110)],row): d.text((x,y+28),v,font=f(14,lab=='x' and x==1110),fill=DARK)
    im.save(ASSET/'tampilan_pemeriksaan.png')

def save_extra():
    # Login
    im=Image.new('RGB',(1400,800),'#F8FAF7'); d=ImageDraw.Draw(im)
    d.rounded_rectangle((405,90,995,710),radius=18,fill=WHITE,outline=LINE,width=2); d.rounded_rectangle((405,90,995,98),radius=5,fill=GREEN)
    d.rounded_rectangle((655,140,745,230),radius=16,fill=GREEN); d.polygon([(700,155),(728,177),(728,218),(672,218),(672,177)],fill=WHITE)
    d.text((580,270),'Selamat datang di SensusAI',font=f(28,True),fill=DARK); d.text((550,320),'Masuk untuk melanjutkan pengelolaan data',font=f(15),fill=MUTED)
    for y,txt in [(390,'Nama pengguna'),(500,'Kata sandi')]: d.text((500,y-28),txt,font=f(14,True),fill=DARK); d.rounded_rectangle((500,y,900,y+55),radius=8,fill='#F3F8F4',outline=LINE,width=2); d.text((520,y+18),'Masukkan '+txt.lower(),font=f(14),fill=MUTED)
    d.rounded_rectangle((500,610,900,670),radius=8,fill=GREEN); d.text((670,628),'Masuk',font=f(16,True),fill=WHITE)
    im.save(ASSET/'tampilan_login.png')
    # Form tambah/ubah data
    im,d=frame('Kelola data','Tambah penduduk dan ubah data keluarga secara terarah.')
    d.rounded_rectangle((48,190,1350,720),radius=12,fill=WHITE,outline=LINE,width=2); d.text((75,220),'Tambah penduduk',font=f(23,True),fill=DARK); d.text((75,262),'Identitas penduduk',font=f(17,True),fill=GREEN)
    fields=[('Nama lengkap',75,310),('Nomor KK',470,310),('NIK',865,310),('Jenis kelamin',75,430),('Tanggal lahir',470,430),('Hubungan keluarga',865,430)]
    for lab,x,y in fields: d.text((x,y),lab,font=f(13,True),fill=DARK); d.rounded_rectangle((x,y+28,x+330,y+78),radius=7,fill='#F3F8F4',outline=LINE,width=2); d.text((x+14,y+45),'Isi data...',font=f(13),fill=MUTED)
    d.text((75,570),'Pendidikan dan pekerjaan',font=f(17,True),fill=GREEN); d.rounded_rectangle((75,610,405,660),radius=7,fill='#F3F8F4',outline=LINE,width=2); d.rounded_rectangle((470,610,800,660),radius=7,fill='#F3F8F4',outline=LINE,width=2); d.rounded_rectangle((1050,625,1280,680),radius=7,fill=GREEN); d.text((1110,642),'Simpan penduduk',font=f(14,True),fill=WHITE)
    im.save(ASSET/'tampilan_kelola_data.png')
    # Filter/pencarian state
    im,d=frame('Pencarian dan filter penduduk','Gunakan pencarian atau filter untuk mempersempit hasil register.')
    d.rounded_rectangle((48,190,1350,720),radius=12,fill=WHITE,outline=LINE,width=2); d.text((78,225),'Filter aktif',font=f(22,True),fill=DARK)
    for i,(lab,val) in enumerate([('Pencarian','Siti'),('Kecamatan','Cempaka'),('Jenis kelamin','Perempuan'),('Kelompok umur','25-44 tahun')]):
        x=78+(i%2)*610; y=290+(i//2)*150; d.text((x,y),lab,font=f(14,True),fill=DARK); d.rounded_rectangle((x,y+32,x+500,y+90),radius=8,fill='#F3F8F4',outline=GREEN,width=2); d.text((x+18,y+52),val,font=f(16),fill=DARK)
    d.rounded_rectangle((78,625,300,680),radius=8,fill=WHITE,outline=LINE,width=2); d.text((140,642),'Reset filter',font=f(14,True),fill=GREEN); d.text((920,645),'Menampilkan 4 hasil dari 800 data',font=f(15),fill=MUTED)
    im.save(ASSET/'tampilan_filter.png')
    # deletion confirmation
    im,d=frame('Konfirmasi penghapusan','Aplikasi meminta konfirmasi sebelum data dihapus.')
    d.rounded_rectangle((370,200,1030,585),radius=16,fill=WHITE,outline=LINE,width=2); d.ellipse((650,245,750,345),fill='#FBE9E5'); d.text((686,266),'!',font=f(46,True),fill='#C26144'); d.text((515,380),'Hapus catatan penduduk?',font=f(26,True),fill=DARK); d.text((485,430),'Data yang dihapus tidak dapat dikembalikan.',font=f(15),fill=MUTED); d.rounded_rectangle((510,500,700,555),radius=8,fill=WHITE,outline=LINE,width=2); d.text((570,517),'Batal',font=f(15,True),fill=GREEN); d.rounded_rectangle((720,500,890,555),radius=8,fill='#C26144'); d.text((758,517),'Ya, hapus',font=f(15,True),fill=WHITE)
    im.save(ASSET/'tampilan_hapus.png')
    # limitations infographic
    im=Image.new('RGB',(1400,800),'#F8FAF7'); d=ImageDraw.Draw(im); d.text((70,70),'Keterbatasan Program',font=f(34,True),fill=DARK); d.text((70,125),'Hal yang perlu diperhatikan sebelum penggunaan operasional',font=f(16),fill=MUTED)
    items=[('01','MongoDB lokal','Aplikasi memerlukan database yang aktif.'),('02','Data demo','Ngrok sebaiknya memakai data fiktif.'),('03','Jumlah data','AI memerlukan data yang cukup.'),('04','Keamanan','Deployment operasional membutuhkan HTTPS dan backup.')]
    for i,(n,t,b) in enumerate(items):
        x=70+(i%2)*650; y=220+(i//2)*230; d.rounded_rectangle((x,y,x+570,y+170),radius=14,fill=WHITE,outline=LINE,width=2); d.ellipse((x+28,y+32,x+100,y+104),fill=GREEN); d.text((x+50,y+52),n,font=f(17,True),fill=WHITE); d.text((x+125,y+35),t,font=f(20,True),fill=DARK); d.text((x+125,y+78),b,font=f(15),fill=MUTED)
    im.save(ASSET/'keterbatasan_program.png')

def add_after(paragraph, text='', image=None, caption=None):
    new=OxmlElement('w:p'); paragraph._p.addnext(new); p=Paragraph(new,paragraph._parent)
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    if image: p.add_run().add_picture(str(image),width=Inches(6.5))
    if caption:
        p2=OxmlElement('w:p'); p._p.addnext(p2); cp=Paragraph(p2,p._parent); cp.alignment=WD_ALIGN_PARAGRAPH.CENTER; rr=cp.add_run(caption); rr.italic=True; rr.font.name='Aptos'; rr.font.size=Pt(9); rr.font.color.rgb=__import__('docx').shared.RGBColor(90,108,100)
    return p

def add_figures_to_doc():
    save_dashboard(); save_register(); save_check(); save_extra()
    d=Document(ROOT/'laporan_sensusai.docx')
    target=None
    for p in d.paragraphs:
        if p.text.strip()=='4.1 Hasil Tampilan Program': target=p; break
    if not target: raise RuntimeError('heading not found')
    # insert after the paragraph that follows the heading
    idx=next(i for i,p in enumerate(d.paragraphs) if p.text.strip()=='4.1 Hasil Tampilan Program'); body=d.paragraphs[idx+1]
    body.text += ' Selain penjelasan tekstual, berikut contoh tampilan utama program.'
    add_figures=[]
    for img,cap in [(ASSET/'tampilan_login.png','Gambar 4.1 Tampilan halaman login'),(ASSET/'tampilan_ringkasan.png','Gambar 4.2 Tampilan halaman Ringkasan penduduk'),(ASSET/'tampilan_penduduk.png','Gambar 4.3 Tampilan halaman Penduduk'),(ASSET/'tampilan_kelola_data.png','Gambar 4.4 Tampilan form Kelola data'),(ASSET/'tampilan_filter.png','Gambar 4.5 Tampilan pencarian dan filter'),(ASSET/'tampilan_hapus.png','Gambar 4.6 Tampilan konfirmasi penghapusan'),(ASSET/'tampilan_pemeriksaan.png','Gambar 4.7 Tampilan halaman Pemeriksaan data'),(ASSET/'keterbatasan_program.png','Gambar 4.8 Infografik keterbatasan program')]:
        add_figures.append((img,cap))
    anchor=body
    for img,cap in add_figures:
        anchor=add_after(anchor,image=img,caption=cap)
    d.save(ROOT/'laporan_sensusai.docx')

if __name__=='__main__': add_figures_to_doc(); print('figures added')
