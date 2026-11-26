# SPEC — Asisten Pembersihan Data

> Spesifikasi awal aplikasi Topik 3, ditulis sebelum coding dan dipakai sebagai konteks awal LLM.
> Stack: Python + Streamlit + pandas. Status: **draf, menunggu persetujuan seluruh anggota kelompok**.

---

## 1. Tujuan aplikasi

Membantu pengguna membersihkan data tabular (CSV/Excel) secara interaktif tanpa menulis kode:
pengguna mengunggah file, melihat laporan kualitas data, memilih aksi pembersihan per kolom,
meninjau hasil sebelum–sesudah setiap aksi, lalu mengunduh data bersih dalam format CSV.
Data asli yang diunggah **tidak pernah diubah**.

## 2. Pengguna sasaran

- Mahasiswa, analis, atau peneliti yang bekerja dengan data tabular berukuran kecil–menengah
  (hingga ±50.000 baris) dan ingin membersihkannya tanpa menulis skrip pandas sendiri.
- Pengguna yang bekerja dengan **data Indonesia**: file dengan encoding Windows-1252/latin-1,
  pemisah `;`, dan desimal koma.

## 3. Fitur wajib (F1–F6) dan fitur opsional

### 3.1 Fitur wajib

| Kode | Fitur | Modul |
|---|---|---|
| F1 | Unggah file CSV atau Excel dan tampilkan pratinjau data | `loader.py`, `app.py` |
| F2 | Laporan kualitas per kolom: tipe data, jumlah & persentase nilai kosong, jumlah nilai unik, statistik dasar, serta jumlah baris duplikat | `profiler.py` |
| F3 | Deteksi outlier kolom numerik dengan IQR atau z-score | `profiler.py` |
| F4 | Aksi pembersihan (target: kelima aksi): imputasi (mean/median/modus/hapus baris), hapus duplikat, tangani outlier (hapus/capping), standarisasi teks (huruf kecil, hapus spasi berlebih), konversi tipe data | `cleaner.py` |
| F5 | Pratinjau sebelum–sesudah setiap aksi + log langkah yang sudah diterapkan | `history.py`, `app.py` |
| F6 | Unduh data bersih dalam CSV; data asli tidak boleh ikut berubah | `app.py` |

Urutan prioritas pengerjaan F4: imputasi → hapus duplikat → outlier (memenuhi minimal 3 aksi),
lalu standarisasi teks dan konversi tipe.

### 3.2 Fitur opsional (nilai tambah)

| Prioritas | Fitur |
|---|---|
| 1 | Tombol undo; ekspor skrip pandas yang mereproduksi semua langkah |
| 2 | Deteksi format tanggal yang tidak seragam |
| 3 (jika waktu cukup) | Saran pembersihan otomatis dari LLM berdasarkan laporan kualitas; deployment online (Streamlit Community Cloud / Hugging Face Spaces) |

## 4. Alur pengguna

1. Pengguna membuka aplikasi Streamlit.
2. Pengguna mengunggah file CSV atau Excel (`.xlsx`). Bila perlu, pengguna mengatur pemisah
   dan desimal (`,`) secara manual di sidebar.
3. Aplikasi membaca file (deteksi encoding & delimiter otomatis), menyimpannya sebagai
   `df_original`, lalu membuat salinan `df_current`.
4. Aplikasi menampilkan pratinjau data (`head(100)`).
5. Aplikasi menampilkan laporan kualitas per kolom dan jumlah baris duplikat (F2), serta
   hasil deteksi outlier untuk kolom numerik (F3).
6. Pengguna memilih kolom dan aksi pembersihan beserta parameternya (F4).
7. Aplikasi menerapkan aksi pada `df_current`, menampilkan pratinjau sebelum–sesudah, dan
   menambahkan langkah ke log (F5). Untuk konversi tipe, aplikasi melaporkan jumlah nilai
   yang gagal dikonversi.
8. Pengguna mengulangi langkah 5–7 sampai data dianggap bersih
   (opsional: membatalkan langkah terakhir dengan undo).
9. Aplikasi menampilkan perbandingan laporan kualitas sebelum vs sesudah pembersihan (AC2).
10. Pengguna mengunduh data bersih sebagai CSV (F6)
    (opsional: mengunduh skrip pandas yang mereproduksi semua langkah).

## 5. Struktur data

### 5.1 `df_original`

- `pd.DataFrame` hasil `load_file`, disimpan di `st.session_state`.
- **Tidak pernah diubah** setelah dimuat. Menjadi acuan laporan "sebelum".

### 5.2 `df_current`

- `pd.DataFrame` hasil `df_original.copy()`, disimpan di `st.session_state`.
- Setiap aksi pembersihan menghasilkan DataFrame **baru** yang menggantikan `df_current`;
  DataFrame lama tidak dimodifikasi (fungsi murni).
- Inilah yang diunduh sebagai CSV pada F6.

### 5.3 History dan Step

`Step` merepresentasikan satu aksi pembersihan yang sudah diterapkan:

| Field | Tipe | Keterangan |
|---|---|---|
| `action` | `str` | Nama fungsi cleaner, mis. `"impute"`, `"drop_duplicates"` |
| `params` | `dict` | Argumen selain `df`, mis. `{"col": "umur", "strategy": "median"}` |
| `description` | `str` | Ringkasan yang dapat dibaca manusia untuk log |
| `rows_before` | `int` | Jumlah baris sebelum aksi |
| `rows_after` | `int` | Jumlah baris sesudah aksi |

`History` menyimpan daftar `Step` yang sudah diterapkan beserta snapshot DataFrame per
langkah, sehingga dapat:

- menerapkan langkah baru (`apply`),
- membatalkan langkah terakhir (`undo`, opsional),
- menghasilkan log langkah (`to_log`),
- menghasilkan skrip pandas yang mereproduksi semua langkah (`to_pandas_script`, opsional).

### 5.4 Laporan kualitas

Hasil `profile_columns(df)` berupa `pd.DataFrame` dengan satu baris per kolom data:

| Kolom laporan | Keterangan |
|---|---|
| `kolom` | Nama kolom |
| `dtype` | Tipe data pandas |
| `n_missing` | Jumlah nilai kosong |
| `pct_missing` | Persentase nilai kosong |
| `n_unique` | Jumlah nilai unik |
| `mean`, `median`, `std`, `min`, `max` | Statistik dasar (kosong/NaN untuk kolom non-numerik) |

Dilengkapi dengan:

- `count_duplicates(df)` → jumlah baris duplikat (`int`).
- `detect_outliers(df, col, method, threshold)` → mask outlier + batas bawah/atas per kolom numerik.

Perbandingan sebelum vs sesudah (`compare_reports(before, after)`) menghasilkan DataFrame
selisih per kolom antara laporan `df_original` dan `df_current`.

## 6. Kontrak fungsi per modul

Prinsip yang berlaku untuk semua modul di `src/`:

- **Fungsi murni:** setiap fungsi menerima DataFrame dan mengembalikan DataFrame baru
  (`df.copy()`); input tidak pernah dimodifikasi.
- **Logika terpisah dari UI:** modul di `src/` tidak mengimpor Streamlit sehingga dapat
  diuji dengan pytest tanpa menjalankan aplikasi.
- Kolom yang tidak ada di DataFrame menghasilkan `KeyError`; nilai parameter di luar pilihan
  yang diizinkan menghasilkan `ValueError` dengan pesan yang jelas.

| Modul | Fungsi | Parameter | Kembalian | Error |
|---|---|---|---|---|
| loader | `load_file(file, filename, sep=None, decimal=None, encoding=None)` | `file`: objek file unggahan; `filename`: nama file (menentukan CSV/Excel); `sep`, `decimal`, `encoding`: `None` = deteksi otomatis (encoding: utf-8 → utf-8-sig → latin-1) | `pd.DataFrame` | `LoadError` dengan pesan jelas (format tidak didukung, encoding gagal, file kosong/rusak) |
| profiler | `profile_columns(df)` | `df`: DataFrame | `pd.DataFrame`: kolom, dtype, n_missing, pct_missing, n_unique, mean, median, std, min, max | — |
| profiler | `count_duplicates(df)` | `df`: DataFrame | `int` | — |
| profiler | `detect_outliers(df, col, method="iqr", threshold=1.5)` | `col`: kolom numerik; `method`: `iqr` \| `zscore`; `threshold`: pengali IQR atau batas z | `pd.Series[bool]` (mask outlier) + batas bawah/atas | `KeyError` kolom tidak ada; `ValueError` method tidak dikenal atau kolom bukan numerik |
| cleaner | `impute(df, col, strategy)` | `strategy`: `mean` \| `median` \| `mode` \| `drop` | DataFrame baru | `KeyError` kolom tidak ada; `ValueError` strategy tidak dikenal, atau `mean`/`median` pada kolom non-numerik |
| cleaner | `drop_duplicates(df, subset=None)` | `subset`: daftar kolom acuan; `None` = semua kolom | DataFrame baru | `KeyError` jika ada kolom di `subset` yang tidak ada |
| cleaner | `handle_outliers(df, col, lower, upper, action)` | `lower`, `upper`: batas bawah/atas (dari `detect_outliers`); `action`: `remove` \| `cap` | DataFrame baru | `KeyError` kolom tidak ada; `ValueError` action tidak dikenal, kolom bukan numerik, atau `lower > upper` |
| cleaner | `standardize_text(df, col, lower=True, strip=True)` | `lower`: ubah ke huruf kecil; `strip`: hapus spasi berlebih | DataFrame baru | `KeyError` kolom tidak ada |
| cleaner | `convert_type(df, col, target)` | `target`: `int` \| `float` \| `datetime` \| `str` | `(df_baru, n_gagal)`: DataFrame baru dan jumlah nilai yang gagal dikonversi (menjadi kosong) | `KeyError` kolom tidak ada; `ValueError` target tidak dikenal |
| history | `History.apply(df, step)` | `df`: DataFrame saat ini; `step`: `Step` | DataFrame baru hasil aksi | Meneruskan error dari fungsi cleaner |
| history | `History.undo()` *(opsional)* | — | DataFrame sebelum langkah terakhir | `IndexError` jika belum ada langkah |
| history | `History.to_log()` | — | `list` deskripsi langkah | — |
| history | `History.to_pandas_script()` *(opsional)* | — | `str` skrip pandas | — |
| compare | `compare_reports(before, after)` | `before`, `after`: laporan dari `profile_columns` | DataFrame selisih per kolom | — |

Catatan: kontrak `handle_outliers` mengikuti kesepakatan dengan Prompt Engineer — batas
`lower`/`upper` diberikan sebagai parameter (dihitung oleh `detect_outliers`), menggantikan
parameter `method` pada draf rencana.

## 7. Acceptance criteria

| Kode | Kriteria | Cara verifikasi |
|---|---|---|
| AC1 | Mampu memproses file hingga 50.000 baris tanpa error | Uji dengan file dari generator data 50.000 baris melalui seluruh alur (unggah → laporan → aksi → unduh) |
| AC2 | Laporan kualitas sebelum dan sesudah pembersihan bisa dibandingkan | `compare_reports` menampilkan selisih per kolom antara laporan `df_original` dan `df_current` |
| AC3 | Diuji pada minimal 2 dataset berbeda, salah satunya dataset kotor buatan kelompok | Skenario uji di `TESTING.md` dijalankan pada dataset kotor buatan sendiri dan satu dataset publik (sumber dicantumkan) |

## 8. Batasan teknis

- **Bahasa & UI:** Python; antarmuka Streamlit.
- **Library:** pandas, numpy, openpyxl (baca `.xlsx`), charset-normalizer atau fallback
  utf-8 → latin-1 (deteksi encoding), pytest (pengujian). python-dotenv dan Gemini/OpenAI API
  hanya jika fitur saran LLM dikerjakan.
- **Dependensi:** semua tercantum di `requirements.txt`; aplikasi dapat dijalankan dari
  repositori sesuai README (instal requirements lalu satu perintah).
- **Rahasia:** tidak ada API key/rahasia di repositori; gunakan `.env` dan sertakan
  `.env.example`.
- **Data asli tidak boleh berubah:** `df_original` tidak pernah dimodifikasi; semua fungsi
  cleaner adalah fungsi murni yang mengembalikan DataFrame baru.
- **Data Indonesia:** loader wajib menangani encoding file (utf-8 → utf-8-sig → latin-1),
  pemisah `;` (deteksi otomatis + opsi manual), desimal koma (opsi manual di sidebar), dan
  kolom bertipe campuran (`pd.to_numeric(errors="coerce")` dengan pelaporan jumlah gagal).
- **Performa:** pratinjau hanya `head(100)`; `st.cache_data` untuk profiling.
- **Struktur:** logika di `src/` tanpa impor Streamlit; hanya integrator yang mengubah `app.py`.
- **Ketahanan demo:** fitur utama tidak bergantung pada internet; fitur LLM bersifat opsional
  dengan fallback.

## 9. Di luar ruang lingkup

- Pelatihan model machine learning atau penggunaan API berbayar untuk fitur wajib.
- Format unduhan selain CSV (kecuali skrip pandas opsional).
- Penyimpanan permanen, basis data, akun pengguna, atau kolaborasi multi-pengguna.
- Antarmuka selain Streamlit (Gradio, Flask, FastAPI).
- Fitur opsional prioritas 3 (saran LLM, deployment) tidak menjadi syarat selesai; hanya
  dikerjakan jika waktu cukup.
