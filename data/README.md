# Dataset Uji — Asisten Pembersihan Data (Kelompok 04)

Dokumen ini mencatat sumber, lisensi, format, serta rincian "kekotoran" setiap dataset uji yang digunakan untuk pengujian fitur wajib (F1–F6) dan kriteria penerimaan (AC1–AC3).

---

## 1. `data/sample/dirty_sales_id.csv` (Dataset Kotor Buatan Kelompok)

- **Jenis:** Dataset sintetis buatan kelompok sendiri (Kelompok 04 — Naufal) untuk memenuhi **AC3** dan skenario demo/pengujian **T02, T06–T17**.
- **Lisensi / Sumber:** Buatan sendiri (data transaksi fiktif bergaya Indonesia, seed `4`).
- **Ukuran:** `300` baris (`295` unik + `5` baris duplikat persis) × `11` kolom.
- **Format File:** CSV, pemisah kolom `;` (titik koma), pemisah desimal `,` (koma) dengan pemisah ribuan `.` (titik) pada sebagian angka, encoding `UTF-8`.
- **Cara Memuat di Aplikasi:** Unggah file di UI lalu pilih **Pemisah desimal = `,`** pada sidebar (delimiter & encoding boleh dibiarkan `Otomatis`).

### Rincian Kekotoran Tertanam (Acuan Verifikasi Manual)

Angka berikut merupakan hasil verifikasi setelah file dibaca dengan `load_file(..., sep=None, decimal=",")`:

| Kolom | Dtype saat Load (`decimal=","`) | Jumlah Kosong (`n_missing`) | `% Kosong` | Kekotoran / Karakteristik Khusus | Skenario Uji Terkait |
|---|---|---:|---:|---|---|
| `id_transaksi` | `str` | 0 | 0,00% | ID transaksi `TRX-0001`..`TRX-0295` (5 baris pertama diduplikasi persis) | T07, T12 |
| `tanggal` | `str` | 5 | 1,67% | 4 format tanggal campur (`YYYY-MM-DD`, `DD/MM/YYYY`, `D Mon YYYY`, `DD.MM.YYYY`); seluruh 295 tanggal terisi valid saat `convert_type(..., "datetime")` (`0` gagal) | `convert_type`, opsional #24 |
| `nama_pelanggan` | `str` | 10 | 3,33% | Spasi awal/akhir, spasi ganda, huruf besar/kecil tidak seragam | T14 (`standardize_text`) |
| `kota` | `str` | 8 | 2,67% | Variasi kapital & spasi (`" JAKARTA "`, `"jakarta"`, `"jakarta  selatan"`, `" Bandung "`) | T14, `impute mode` |
| `produk` | `str` | 0 | 0,00% | Variasi spasi/kapital + karakter non-ASCII (`"Café Latte"`) | T14, uji UTF-8 |
| `kategori` | `str` | 12 | 4,00% | Variasi kapital/spasi + nilai kosong | `impute mode` |
| `jumlah` | `float64` | 15 | 5,00% | Nilai normal `1..20` + **tepat 3 outlier ekstrem** (`250`, `350`, `500`), batas IQR (`k=1,5`) = `(-9,0; 31,0)` | **T08**, **T10**, **T13** |
| `harga_satuan` | `float64` | 10 | 3,33% | Format angka Indonesia (`15000,50`, `1.250.000,50`), otomatis numerik saat `decimal=","` | **T02** |
| `diskon_persen` | `float64` | 20 | 6,67% | Desimal koma (`0,0`..`20,0`), otomatis numerik saat `decimal=","` | T02, `impute median/mean` |
| `total_bayar` | `str` | 8 | 2,67% | Kolom tipe campuran (`"12"`, `"1.234,5"`, `"abc"`, `"dua belas"`, `"Rp 50.000"`, `""`); `convert_type(..., "float")` melaporkan **13 nilai gagal dikonversi** | **T15** (`convert_type`) |
| `catatan` | `str` | 210 | 70,00% | Proporsi nilai kosong tinggi (70%) | T06 |

- **Jumlah baris duplikat penuh (`count_duplicates`):** tepat **`5`** baris (sesuai **T07** & **T12**).
- **Catatan variasi `kategori` & reproduksi:** Kolom `kategori` dibangkitkan sebagai variasi kategorikal uji (`Minuman`, `Makanan`, `Snack` dengan spasi/kapital tidak seragam) secara terpisah tanpa validasi semantik lintas-kolom terhadap `produk`. Untuk membangkitkan dataset sintetis sejenis secara deterministik via CLI, gunakan skrip `scripts/generate_dirty_data.py` pada Issue #15.

---

## 2. Dataset Lainnya (Akan Dilengkapi di Issue #15)
- `data/sample/dirty_sales_50k.csv` — dibangkitkan lewat `scripts/generate_dirty_data.py` untuk uji skala 50.000 baris (**AC1**).
- Dataset publik kedua (`titanic.csv`) — untuk pengujian minimal 2 dataset berbeda (**AC3**).
