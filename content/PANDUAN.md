# Panduan Menerbitkan Artikel Otomatis

Robot ini menerbitkan artikel baru ke situs tanpa kamu menyentuh kode HTML.
Kamu hanya menulis artikel, lalu robot yang mengurus sisanya.

## Cara kerjanya

1. Kamu simpan artikel yang **sudah disetujui** di folder `content/approved/`.
   File di folder ini dianggap sudah kamu setujui.
2. Setiap hari pukul **13.00 WIB**, robot jalan sendiri dan memeriksa folder itu.
3. Artikel yang `publish_date`-nya hari itu atau sebelumnya langsung diterbitkan:
   - halaman artikel baru dibuat di `insights/<slug>.html`,
   - kartu artikel ditambahkan di halaman `insights.html`,
   - alamat artikel ditambahkan ke `sitemap.xml`,
   - file artikel dipindah ke `content/published/` sebagai arsip.
4. Vercel otomatis menayangkan perubahan itu. Tidak perlu klik apa pun.

Artikel yang tanggalnya masih di masa depan menunggu dulu dan baru terbit di hari yang ditentukan.

## Menulis artikel baru

1. Buka file `content/TEMPLATE.md`.
2. Salin seluruh isinya.
3. Di GitHub, buka folder `content/approved/` lalu klik **Add file** > **Create new file**.
   Beri nama file, misalnya `four-content-pillars.md`. Tempel isi template tadi.
4. Ganti semua tulisan yang diapit `[[ ... ]]` dengan isi artikelmu.
   Hapus baris yang tidak dipakai, misalnya baris `seo_title` kalau tidak perlu.
5. Klik **Commit changes**.

Kalau kamu menulis di komputer sendiri, cukup buat file `.md` baru di folder `content/approved/`, lalu simpan, commit, dan push seperti biasa.

## Isi front matter

Front matter adalah bagian di antara dua baris `---` di awal file.

| Kolom | Wajib? | Isinya |
| --- | --- | --- |
| `title` | Wajib | Judul artikel. Muncul sebagai judul besar (H1) di halaman. |
| `slug` | Wajib | Alamat artikel. Huruf kecil, angka, dan tanda hubung saja. Contoh: `four-content-pillars-are-enough` menjadi `.../insights/four-content-pillars-are-enough.html`. |
| `description` | Wajib | Ringkasan untuk Google. 120 sampai 160 karakter. Lebih dari 160 ditolak. |
| `lede` | Wajib | Satu atau dua kalimat pembuka di bawah judul. |
| `excerpt` | Wajib | Satu atau dua kalimat untuk kartu di halaman Insights. |
| `category` | Wajib | Salah satu dari: `branding`, `content`, `social`, `icp`, `engagement`, `marketing`. |
| `publish_date` | Wajib | Tanggal terbit, format `TAHUN-BULAN-TANGGAL`, contoh `2026-12-23`. |
| `seo_title` | Opsional | Judul yang muncul di Google. Robot menambahkan `| ConnectPlus` di belakangnya. Kalau kosong, dipakai `title`. |
| `read_time` | Opsional | Perkiraan menit baca. Kalau kosong, dihitung otomatis. |
| `card_title` | Opsional | Judul pendek di gambar kartu Insights. Kalau kosong, dipakai `title`. |
| `og_title`, `og_description` | Opsional | Judul dan ringkasan saat artikel dibagikan di media sosial. Kalau kosong, dipakai `title` dan `description`. |

## Format penulisan yang didukung

| Tulis seperti ini | Hasilnya |
| --- | --- |
| `## Judul bagian` | Judul bagian (H2). Otomatis masuk daftar isi di samping artikel. |
| `### Sub-judul` | Sub-judul (H3). Tidak masuk daftar isi. |
| Satu baris kosong | Pemisah paragraf. |
| `- Teks` | Daftar berpoin. |
| `1. Teks` | Daftar bernomor. |
| `**teks**` | Teks tebal. |
| `*teks*` | Teks miring. |
| `[teks](alamat)` | Tautan. Contoh: `[layanan kami](../services.html#content)` atau `[hubungi kami](../contact.html)`. |
| `> Kalimat` | Kutipan yang ditampilkan besar di tengah artikel. |
| Blok `:::example` | Kotak contoh Before / After, seperti di artikel pertama. Lihat template. |

Jangan pakai `#` (satu pagar) di isi artikel. Judul utama sudah diambil dari kolom `title`.

## Menguji dan menerbitkan lebih cepat

Kamu tidak harus menunggu jam 13.00 WIB.

1. Buka repositori di GitHub, klik tab **Actions**.
2. Pilih **Publish approved articles** di daftar kiri.
3. Klik **Run workflow**.
4. Centang **Check only (dry run)** dulu kalau mau melihat hasil pemeriksaan tanpa menerbitkan.
   Lalu jalankan sekali lagi tanpa centang untuk menerbitkan sekarang juga.

Hasil pemeriksaan muncul di log langkah **Build articles that are due today**.

## Kalau ada kesalahan

Kalau ada yang salah, langkah robot berwarna merah dan artikel **tidak diterbitkan**.
Buka log langkah **Build articles that are due today**. Pesan kesalahannya ditulis dalam bahasa Indonesia.

Kesalahan yang paling sering:

- Kolom wajib belum diisi.
- Masih ada teks `[[ ... ]]` dari template.
- `slug` memakai huruf besar atau spasi.
- `description` lebih dari 160 karakter.
- `category` tidak ada di daftar.
- `publish_date` salah format.
- Blok `:::example` lupa ditutup dengan `:::`.
- Tautan memakai alamat yang tidak didukung.

Perbaiki file di `content/approved/`, commit lagi, lalu jalankan robot seperti biasa.

## Aturan konten ConnectPlus

- Pakai ejaan Amerika (optimize, organization, specialization).
- Jangan mengarang data, angka, testimoni, nama klien, atau sejarah perusahaan.
- Kalau memakai contoh fiktif, tulis terus terang bahwa contoh itu fiktif.
- Satu ide per bagian. Bagian pertama sebaiknya langsung menjawab pertanyaan pembaca.
- Sisipkan satu atau dua tautan internal ke halaman layanan atau halaman kontak.
- Artikel pertama yang sudah terbit (`insights/linkedin-headline-for-b2b-founders.html`) bisa dipakai sebagai contoh gaya.
- Sebaiknya satu artikel bagus per minggu, bukan satu artikel tipis setiap hari.

## File penting

| File | Gunanya |
| --- | --- |
| `content/TEMPLATE.md` | Template artikel. Salin isinya untuk artikel baru. |
| `content/approved/` | Folder artikel yang sudah kamu setujui dan menunggu terbit. |
| `content/published/` | Arsip artikel yang sudah terbit. Jangan diedit. |
| `scripts/publish_articles.py` | Program robotnya. |
| `.github/workflows/publish-approved-articles.yml` | Jadwal dan langkah robot di GitHub. |
