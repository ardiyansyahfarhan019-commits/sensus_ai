# SensusAI

Aplikasi pembelajaran untuk mencatat penduduk dan keluarga, menampilkan ringkasan demografi, serta meninjau temuan dari pemeriksaan aturan dan analisis statistik.

## Jalankan demo di Windows

Siapkan Python 3.14 dan MongoDB yang berjalan di localhost. Dari PowerShell pada folder proyek:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:MONGO_URI = 'mongodb://127.0.0.1:27017'
$env:DB_NAME = 'sensus_demo'
$env:SENSUS_DEMO = '1'
.\.venv\Scripts\python.exe generate_data.py --jumlah 800
.\.venv\Scripts\python.exe -m streamlit run app.py --server.runOnSave true
```

Jalankan pengisian hanya saat database demo kosong. Generator mencatat KK secara utuh sehingga jumlah warga bisa sedikit melampaui target. Buka [SensusAI lokal](http://localhost:8501). Untuk demo lokal, akun awalnya adalah `admin` / `admin123` dan `user` / `user123`.

## Alur dan hak akses

| Fitur | Petugas | Admin |
|---|---|---|
| Ringkasan wilayah dan analisis AI agregat | Ya | Ya |
| Register | Kolom terbatas, NIK dan nomor KK tersamarkan | Detail warga |
| Mencatat warga | Ya | Ya |
| Detail/edit KK dan koreksi warga | | Ya |
| Pemeriksaan data dan tindak lanjut | | Ya |
| Ekspor detail dan log aktivitas | | Ya |
| Penggantian data fiktif | | Mode demo |

Setelah menyimpan warga, gunakan **Tambah anggota KK ini** untuk membuka isian baru pada nomor KK yang sama. Admin dapat memilih **Detail KK** pada **Kelola data** untuk mengubah atribut rumah tangga sekaligus. Pada **Pemeriksaan data**, buka temuan dan simpan status tindak lanjut beserta alasan bila diperlukan. Catatan terakhir menjadi kedaluwarsa ketika isi warga yang relevan atau hasil pemeriksaannya berubah.

Filter wilayah pada **Ringkasan** berlaku untuk grafik, analisis, dan CSV agregat di halaman itu. Label kelompok K-Means relatif terhadap data pada cakupan aktif. Isolation Forest berjalan ketika ada minimal 50 warga pada halaman pemeriksaan.

## Basis data dan akses

Koleksi utama adalah `penduduk`, `keluarga`, `pengguna`, `log_aktivitas`, `tinjauan_temuan`, dan `percobaan_login`. Gunakan basis data terpisah untuk demo dan kegiatan operasional. Untuk database operasional yang kosong, set `SENSUS_DEMO=0` dan isi variabel lingkungan `SENSUS_ADMIN_PASSWORD` melalui pengelola rahasia server. Kata sandi admin awal harus minimal 12 karakter. Untuk migrasi dari demo, ganti atau hapus akun bawaan sebelum memindahkan basis data. Nama basis data lama `sensus_live` dianggap demo untuk kompatibilitas, kecuali `SENSUS_DEMO=0` ditetapkan eksplisit.

Jalankan penggantian demo saat petugas lain sedang tidak mencatat data. Penggantian membuat koleksi `cadangan_<waktu>_*` dan mencoba memulihkan dari koleksi itu bila penulisan gagal. Identitas cadangan dicatat di log aktivitas setelah penggantian berhasil. Untuk penggunaan operasional, buat cadangan MongoDB terjadwal di penyimpanan terpisah dan uji pemulihannya di database kosong. Siapkan kebijakan akses, retensi cadangan, dan konfigurasi HTTPS sebelum membuka layanan ke pengguna.

## Pengujian

```powershell
.\.venv\Scripts\python.exe -m pip install mongomock==4.3.0
.\.venv\Scripts\python.exe -B test_run.py
```

Uji memakai Streamlit AppTest dan MongoDB tiruan yang terisolasi dari database demo.

##