# Dataset Uji — Asisten Pembersihan Data (Kelompok 04)

Dokumen ini mencatat sumber, lisensi, format, serta rincian "kekotoran" setiap dataset uji yang digunakan untuk pengujian fitur wajib (F1–F6) dan kriteria penerimaan (AC1–AC3).

---

## 1. `data/sample/dirty_sales_id.csv` (Dataset Kotor Buatan Kelompok)

- **Jenis:** Dataset sintetis buatan kelompok sendiri (Kelompok 04 — Naufal) untuk memenuhi **AC3** dan skenario demo/pengujian **T02, T06–T17**.
- **Lisensi / Sumber:** Buatan sendiri (data transaksi fiktif bergaya Indonesia; file sampel tetap ini dibuat terpisah dan tidak identik dengan keluaran `scripts/generate_dirty_data.py --rows 300`).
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

## 2. `data/sample/dirty_sales_50k.csv` (Dataset Skala Besar — Uji Performa 50.000 Baris / AC1)

- **Jenis:** Dataset sintetis skala besar yang dibangkitkan secara deterministik oleh skrip `scripts/generate_dirty_data.py` menggunakan skema 11 kolom yang sama dengan `dirty_sales_id.csv` untuk menguji **AC1** (*menangani dataset minimal 50.000 baris tanpa crash atau hang*).
- **Status Git:** File hasil generate diabaikan oleh `.gitignore` agar ukuran repositori tetap ringan (~4,71 MB tidak masuk riwayat git). Siapa pun dapat membangkitkannya ulang secara identik dalam <1 detik dengan perintah berikut:

```bash
python scripts/generate_dirty_data.py
```

Opsi CLI yang tersedia (seluruhnya memiliki nilai bawaan):
```bash
python scripts/generate_dirty_data.py --rows 50000 --seed 42 --out data/sample/dirty_sales_50k.csv --dup-frac 0.01 --missing-frac 0.05 --outlier-frac 0.001
```

- **Ukuran Bawaan:** `50.000` baris (`49.500` unik + `500` duplikat persis) × `11` kolom (`4,71 MB`, waktu generate `~0,43` detik).
- **Format File:** CSV, pemisah kolom `;`, pemisah desimal `,`, encoding `UTF-8`.
- **Cara Memuat di Aplikasi:** Unggah file hasil generate lalu pilih **Pemisah desimal = `,`** pada sidebar.

### Ringkasan Verifikasi Bawaan (`--rows 50000 --seed 42`)

Hasil verifikasi setelah dibaca dengan `load_file(..., sep=None, decimal=",")`:

- **Waktu proses fungsi `src/` (benchmark lokal):** `load_file` `~0,96` dtk, `profile_columns` `~0,06` dtk, `count_duplicates` `~0,06` dtk, `detect_outliers` (3 kolom numerik) `~0,01` dtk — total **`~1,08` detik** *(benchmark unggah & eksekusi di UI Streamlit dicatat terpisah pada `TESTING.md` untuk skenario T18)*.
- **Jumlah baris duplikat penuh (`count_duplicates`):** tepat **`500`** baris (`1,00%`).
- **Outlier IQR (`k=1,5`):** `jumlah` = **`50`** outlier (batas `-10,0..30,0`), `harga_satuan` = `0`, `diskon_persen` = `0`.
- **Konversi tipe (`convert_type`):** `total_bayar -> float` melaporkan tepat **`1.000`** nilai gagal (`2,00%`); `tanggal -> datetime` **`0`** gagal.
- **Jumlah nilai kosong (`n_missing`):** `tanggal` = `1.000` (`2,0%`), `nama_pelanggan` = `1.750` (`3,5%`), `kota` = `1.500` (`3,0%`), `kategori` = `2.000` (`4,0%`), `jumlah` = `2.500` (`5,0%`), `harga_satuan` = `1.750` (`3,5%`), `diskon_persen` = `3.000` (`6,0%`), `total_bayar` = `1.000` (`2,0%`), `catatan` = `35.000` (`70,0%`).

---

## 3. `data/sample/titanic.csv` (Dataset Publik Kedua — AC3)

- **Jenis:** Dataset publik nyata (penumpang kapal RMS Titanic) sebagai dataset kedua yang berbeda domain dan strukturnya dari `dirty_sales_id.csv` untuk memenuhi **AC3** (*minimal 2 dataset berbeda dengan sumber disebutkan*).
- **Sumber:** Repositori publik `mwaskom/seaborn-data` — https://github.com/mwaskom/seaborn-data/blob/master/titanic.csv (diunduh dari `https://raw.githubusercontent.com/mwaskom/seaborn-data/master/titanic.csv`).
- **Lisensi:** Tidak dinyatakan di `mwaskom/seaborn-data` (`license: null`). Data berasal dari kompetisi Titanic di Kaggle (https://www.kaggle.com/c/titanic/data) dan dipakai untuk keperluan pendidikan/pengujian.
- **Ukuran:** `891` baris × `15` kolom (`55,7 KB`).
- **Format File:** CSV standar internasional, pemisah kolom `,` (koma), pemisah desimal `.` (titik), encoding `UTF-8`.
- **Cara Memuat di Aplikasi:** Unggah langsung dengan pengaturan bawaan (**Pemisah desimal = `.`**, delimiter & encoding `Otomatis`).

### Ringkasan Karakteristik & Kekotoran (`titanic.csv`)

Hasil verifikasi setelah dibaca dengan `load_file(..., sep=None, decimal=".")`:

- **Jumlah baris duplikat penuh (`count_duplicates`):** **`107`** baris.
- **Kolom dengan nilai kosong (`n_missing`):**
  - `deck`: **`688`** kosong (`77,22%`) — uji kolom dengan proporsi kosong tinggi.
  - `age`: **`177`** kosong (`19,87%`) — uji imputasi numerik (`median`/`mean`).
  - `embarked` & `embark_town`: masing-masing **`2`** kosong (`0,22%`) — uji imputasi kategorikal (`mode`).
- **Outlier IQR (`k=1,5`):**
  - `age`: **`11`** outlier (batas `-6,69..64,81`).
  - `fare`: **`116`** outlier (batas `-26,72..65,63`) — distribusi miring kanan (*right-skewed*), cocok untuk uji `cap`/`remove`.
- **Keberagaman tipe data:** mencakup `int64` (`survived`, `pclass`, `sibsp`, `parch`), `float64` (`age`, `fare`), `str` (`sex`, `embarked`, `class`, `who`, `deck`, `embark_town`, `alive`), dan `bool` (`adult_male`, `alone`).
