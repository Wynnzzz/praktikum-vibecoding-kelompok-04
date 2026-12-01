# Tangkapan Layar Aplikasi — Asisten Pembersihan Data (Kelompok 04)

Seluruh tangkapan layar berikut diambil langsung dari aplikasi Streamlit (`app.py`) pada 1 Desember 2026 sebagai bukti fungsionalitas fitur wajib (**F1–F6**), fitur opsional (**Undo**, **Ekspor Skrip Pandas**, **Kora AI**), **AC1** (`50.000` baris), dan **AC3** (`2` dataset berbeda) untuk keperluan `README.md` dan slide presentasi.

| No | Berkas | Fitur / Skenario | Keterangan |
|---:|---|---|---|
| 1 | `01_unggah_pratinjau.jpeg` | F1 (`T02`) | Unggah `dirty_sales_id.csv` (`;`, desimal `,`), Panggung Kejernihan Kora awal, metrik ringkas (`300 × 11`, `5` duplikat), dan pratinjau data |
| 2 | `02_laporan_kualitas_outlier_1.jpeg` | F2 (`T06`, `T07`) | Laporan kualitas data per kolom (`dtype`, jumlah & `%` kosong, `n_unique`, statistik dasar) dan peta kelengkapan kolom |
| 3 | `02_laporan_kualitas_outlier_2.jpeg` | F3 (`T08`) | Deteksi outlier metode IQR pada kolom `jumlah` (`3` outlier, batas `-9,0..31,0`) beserta diagram zona outlier |
| 4 | `03_saran_kora_ai.jpeg` | Opsional `#25` | Rekomendasi Kora AI (aturan domain aktif, tombol *Terapkan* per saran, caption bertahap, & label model aktif) |
| 5 | `04_aksi_pratinjau_log_undo_1.jpeg` | F4 & F5 (`T10–T16`) | Pemilihan aksi pembersihan & kartu reaksi Kora + pratinjau berdampingan **Sebelum vs Sesudah** |
| 6 | `04_aksi_pratinjau_log_undo_2.jpeg` | F5 & Undo (`T16`, `T21`) | Daftar **Log Langkah** berurutan dan tombol **Undo Langkah Terakhir** |
| 7 | `05_bandingkan_summary.jpeg` | AC2 (`T19`) | Ringkasan perbandingan kualitas data sebelum vs sesudah pembersihan |
| 8 | `05_bandingkan_unduh_before.jpeg` | AC2 & F6 (`T17`, `T19`) | Detail perbandingan laporan per kolom sebelum pembersihan |
| 9 | `05_bandingkan_unduh_after.jpeg` | AC2, F6, & Ekspor (`T17`, `T22`) | Detail perbandingan sesudah pembersihan serta tombol **Unduh Data Bersih (CSV)** & **Unduh Skrip Pandas (.py)** |
| 10 | `06_uji_50k_upload.jpeg` | AC1 (`T18`) | Unggah dataset skala besar `dirty_sales_50k.csv` (`50.000 × 11`, `4,71 MB`) di browser |
| 11 | `06_uji_50k_saran_ai.jpeg` | AC1 & `#25` | Rekomendasi Kora AI pada dataset `50.000` baris |
| 12 | `06_uji_50k_result.jpeg` | AC1 (`T18`) | Hasil pembersihan `dirty_sales_50k.csv` berjalan lancar di browser tanpa error |
| 13 | `06_uji_titanic_result.jpeg` | AC3 (`T01`, `T20`) | Pengujian dataset publik kedua (`data/sample/titanic.csv`, `891 × 15`) di browser |
