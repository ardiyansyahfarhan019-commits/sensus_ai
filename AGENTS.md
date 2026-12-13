# Panduan Pengembangan SensusAI

## Ringkasan project

SensusAI adalah aplikasi Streamlit untuk pencatatan penduduk dan keluarga, ringkasan demografi, pemeriksaan kualitas data, serta analisis statistik. Aplikasi memakai MongoDB sebagai database.

## Menjalankan project

Gunakan virtual environment `.venv` pada Windows.

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:MONGO_URI = "mongodb://127.0.0.1:27017"
$env:DB_NAME = "sensus_demo"
$env:SENSUS_DEMO = "1"
python generate_data.py --jumlah 800
python -m streamlit run app.py --server.runOnSave true
```

Untuk membagikan demo sementara melalui ngrok, jalankan aplikasi terlebih dahulu lalu gunakan terminal kedua.

```powershell
ngrok http 8501
```

Gunakan database demo dan data fiktif ketika URL dibagikan ke pihak lain. Jangan menyimpan authtoken ngrok di source code, screenshot, atau commit Git.

## Prinsip UI/UX

- Pertahankan font Plus Jakarta Sans, palet hijau, kartu, tombol, dan status visual yang sudah digunakan di `style.py`.
- Pastikan halaman tetap mudah dipakai pada layar sekitar 375–430 px.
- Pastikan navigasi, tombol aksi, grafik, tabel, dan form tidak terpotong pada layar kecil.
- Gunakan istilah yang konsisten di seluruh halaman, termasuk “Penduduk”, “Keluarga”, “Pemeriksaan data”, dan “Register”.
- Letakkan ringkasan utama di bagian atas dashboard.
- Pertimbangkan kartu untuk data belum lengkap, jumlah temuan pemeriksaan, dan waktu pembaruan terakhir.
- Kelompokkan form panjang menjadi bagian identitas, pendidikan dan pekerjaan, serta alamat dan kondisi rumah.
- Tandai kolom wajib secara konsisten dan berikan contoh format untuk NIK serta nomor KK.
- Tampilkan validasi sedekat mungkin dengan input yang bermasalah.
- Pertahankan konfirmasi untuk tindakan yang menghapus data.
- Gunakan notifikasi yang jelas setelah penyimpanan, pengubahan, dan penghapusan data.
- Pastikan grafik memiliki judul, label, legenda, dan warna yang tetap terbaca pada mode terang serta gelap.
- Pastikan tabel pada perangkat mobile memiliki cara yang jelas untuk digeser secara horizontal.
- Halaman login sebaiknya memiliki identitas aplikasi, penjelasan singkat, pesan error yang jelas, dan kontrol tampilkan password.

## Prioritas peningkatan

1. Uji dan rapikan tampilan mobile.
2. Perjelas navigasi dan halaman login.
3. Tambahkan ringkasan temuan pada dashboard.
4. Sederhanakan form panjang dengan pembagian bagian atau indikator progres.
5. Tampilkan waktu pembaruan data.
6. Pastikan demo melalui ngrok hanya memakai data fiktif dan kredensial yang aman.

## Review halaman utama

### Ringkasan penduduk

Halaman ini akan menjadi halaman yang paling sering dilihat, sehingga informasi terpenting perlu terbaca tanpa banyak scroll.

- Pertahankan empat KPI utama, lalu tambahkan jumlah data belum lengkap, jumlah temuan pemeriksaan, dan waktu pembaruan terakhir.
- Beri kalimat kesimpulan singkat di bawah KPI, misalnya wilayah dengan jumlah penduduk terbanyak atau jumlah temuan yang perlu ditindaklanjuti.
- Letakkan filter kecamatan dan kelurahan dekat judul halaman dan tampilkan cakupan filter yang sedang aktif.
- Sediakan tombol reset filter yang selalu mudah ditemukan.
- Pastikan setiap grafik memiliki satu tujuan yang jelas dan label yang mudah dibaca.
- Tambahkan keadaan kosong ketika database belum memiliki data.
- Sediakan unduhan ringkasan dengan nama file yang mencantumkan wilayah dan tanggal ekspor.
- Hindari menampilkan terlalu banyak grafik sekaligus pada layar kecil. Gunakan tab atau susunan vertikal ketika lebar layar terbatas.

### Penduduk

Halaman ini sudah memiliki pencarian, filter, pagination, tabel, dan akses detail. Beberapa penyempurnaan akan membantu petugas bekerja lebih cepat.

- Tampilkan jumlah hasil setelah filter dan pertahankan filter ketika pengguna berpindah halaman.
- Beri placeholder pencarian yang menjelaskan apakah pencarian menerima nama, NIK, atau nomor KK sesuai hak akses.
- Gunakan badge atau warna yang halus untuk data yang belum lengkap atau memiliki peringatan.
- Sediakan aksi yang jelas untuk melihat detail warga dan menambahkan anggota KK.
- Pastikan tabel memiliki kolom identitas utama yang tetap terlihat ketika digeser.
- Tambahkan keadaan kosong yang menjelaskan cara menghapus filter atau menambah data baru.
- Tampilkan pesan setelah ekspor yang menjelaskan jumlah baris yang berhasil diunduh.
- Pada layar kecil, susun filter dalam popover atau panel yang ringkas agar tabel tetap mendapat ruang yang cukup.

### Kelola data

Halaman kelola data menangani penambahan dan pengubahan data, sehingga orientasi pengguna dan pencegahan kesalahan perlu menjadi fokus.

- Pisahkan alur "Tambah penduduk" dan "Ubah data" dengan judul, deskripsi, serta tombol aksi yang berbeda.
- Kelompokkan input menjadi Identitas, Keluarga, Pendidikan dan pekerjaan, serta Alamat dan kondisi rumah.
- Tampilkan ringkasan KK dan jumlah anggotanya sebelum pengguna mengubah data keluarga.
- Gunakan nilai awal yang jelas dan hindari pilihan kosong yang terlihat seperti data valid.
- Tampilkan validasi langsung untuk format NIK, nomor KK, tanggal lahir, dan alamat.
- Sediakan tombol Batal yang mengembalikan pengguna tanpa menyimpan perubahan.
- Bedakan tombol Simulasi, Simpan, dan Hapus secara visual. Tombol Hapus perlu tetap meminta konfirmasi.
- Setelah penyimpanan, tampilkan ringkasan perubahan dan tautan menuju register atau detail KK terkait.
- Untuk form panjang, gunakan indikator progres atau subbagian yang dapat dibuka dan ditutup.

### Pemeriksaan data

Halaman pemeriksaan sudah memiliki temuan aturan, tindak lanjut, dan analisis statistik. Hasilnya akan lebih mudah dipakai jika status dan tindakan dibuat lebih terlihat.

- Letakkan ringkasan jumlah temuan berdasarkan status di bagian atas.
- Bedakan tingkat keparahan temuan dengan label teks dan warna yang tetap terbaca pada mode gelap.
- Tampilkan filter status, jenis temuan, wilayah, dan tingkat keparahan secara bersamaan dalam area filter yang ringkas.
- Pada setiap temuan, tampilkan alasan, data terkait, waktu pemeriksaan, dan tindakan yang disarankan.
- Buat status tindak lanjut terlihat pada daftar tanpa harus membuka detail satu per satu.
- Sediakan tombol untuk kembali ke detail warga atau KK dari temuan.
- Tampilkan waktu pemeriksaan terakhir dan tombol untuk menjalankan pemeriksaan ulang.
- Beri pesan yang jelas ketika jumlah data belum cukup untuk Isolation Forest.
- Sediakan keadaan kosong untuk kondisi tanpa temuan dan jelaskan kapan pemeriksaan berikutnya perlu dilakukan.
- Pastikan hasil analisis AI diberi keterangan singkat agar pengguna memahami bahwa kelompok dan anomali bersifat analitis.

## Git

Sebelum commit, periksa perubahan dengan `git status`. Gunakan commit yang menjelaskan perubahan dan dorong ke branch yang benar dengan `git push origin main`.

## Flowchart aplikasi

```mermaid
flowchart TD
    A[Mulai aplikasi Streamlit] --> B[Inisialisasi konfigurasi dan koneksi MongoDB]
    B --> C{Koneksi berhasil?}
    C -- Tidak --> D[Tampilkan pesan koneksi gagal]
    C -- Ya --> E{Sudah login?}
    E -- Tidak --> F[Halaman login]
    F --> G{Kredensial valid?}
    G -- Tidak --> F
    G -- Ya --> H[Tentukan role pengguna]
    E -- Ya --> H
    H --> I{Role pengguna}
    I -- Admin --> J[Ringkasan]
    I -- Petugas --> K[Penduduk]
    J --> J1[Filter kecamatan dan kelurahan]
    J1 --> J2[KPI dan grafik demografi]
    J2 --> J3[Unduh ringkasan CSV]
    J2 --> L[Analisis AI]
    K --> K1[Cari dan filter register]
    K1 --> K2[Lihat tabel penduduk]
    K2 --> K3[Lihat detail dan data keluarga]
    H --> M[Kelola data]
    M --> N{Pilih tugas}
    N -- Tambah penduduk --> O[Isi form penduduk]
    O --> O1[Validasi data]
    O1 --> O2[Simpan ke MongoDB]
    N -- Cari catatan --> P[Pilih penduduk]
    P --> P1[Simulasi atau ubah data]
    P1 --> P2[Simpan perubahan atau hapus dengan konfirmasi]
    N -- Detail KK --> Q[Pilih nomor KK]
    Q --> Q1[Ubah alamat dan kondisi rumah]
    Q1 --> Q2[Perbarui seluruh anggota KK]
    H --> R[Pemeriksaan data]
    R --> R1[Jalankan pemeriksaan aturan]
    R1 --> R2{Data minimal 50 warga?}
    R2 -- Ya --> R3[Jalankan Isolation Forest]
    R2 -- Tidak --> R4[Tampilkan hasil pemeriksaan aturan]
    R3 --> R5[Kelompokkan temuan dan filter]
    R4 --> R5
    R5 --> R6[Tinjau temuan]
    R6 --> R7[Simpan status dan catatan tindak lanjut]
    O2 --> S[Refresh tampilan dan log aktivitas]
    P2 --> S
    Q2 --> S
    R7 --> S
    S --> T{Aksi pengguna berikutnya}
    T --> J
    T --> K
    T --> M
    T --> R
    T --> U[Logout]
    U --> F
```
