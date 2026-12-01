# Laporan Pengujian — Asisten Pembersihan Data (Kelompok 04)

> **Tanggal Pengujian:** 1 Desember 2026  
> **Commit Acuan:** `65d2f99` (`main`) · **Lingkungan:** Windows, Python `3.14.5`, `pandas 3.1.1`, `numpy 2.5.5`, `streamlit 1.67.0`, `pytest 9.2.0`  
> **Koordinator Pengujian:** Naufal (Reviewer & Tester), bersama verifikasi silang Berwyn Izzut Taghyir & Marshaniswah.

Dokumen ini merangkum hasil dua lapis pengujian aplikasi **Asisten Pembersihan Data (Topik 3)** beserta bukti pemenuhan seluruh fitur wajib (**F1–F6**), fitur opsional (**Undo**, **Ekspor Skrip Pandas**, **Saran Kora AI**), kriteria penerimaan (**AC1–AC3**), dan **Log Bug** yang ditemukan serta diperbaiki selama pengembangan.

---

## 1. Ringkasan Eksekutif

- **Lapis 1 (Otomatis `pytest`):** **`295 passed`** (`0 failed`, `0 skipped`) dalam `21,99` detik di seluruh 12 berkas uji.
- **Lapis 2 (Skenario Aplikasi Terintegrasi `T01–T24`):** **`24/24` Lulus**, diverifikasi otomatis melalui `scripts/run_qa_t01_t24.py` (Streamlit `AppTest` terhadap `app.py` + audit `git log -p`) serta dilengkapi uji manual di browser untuk fitur Kora AI dengan API key asli (`models/gemini-3.5-flash-lite`).
- **AC1 (50.000 baris):** Lulus — `data/sample/dirty_sales_50k.csv` (`50.000 × 11`, `4,71 MB`) selesai dari unggah, laporan, 3 aksi pembersihan UI, hingga payload CSV (`4,77 MB`) tanpa error dalam **`17,54` detik total** via `AppTest` (`load 1,57s`, `render UI 1,99s`, `3 aksi UI 13,46s`, `ekspor CSV 0,51s`).
- **AC2 (Perbandingan sebelum–sesudah):** Lulus — tabel ringkasan dan selisih per kolom akurat secara matematis.
- **AC3 (Minimal 2 dataset berbeda):** Lulus — diuji pada dataset kotor buatan kelompok (`data/sample/dirty_sales_id.csv`, `;`, desimal `,`) dan dataset publik kedua (`data/sample/titanic.csv`, `,`, desimal `.`).
- **Log Bug:** `6` bug nyata ditemukan saat review PR, uji silang `#19`, dan uji manual Kora AI — **`6/6` telah diperbaiki dan di-merge ke `main`**.

---

## 2. Lapis 1 — Ringkasan Unit Test & Uji Silang Otomatis (`pytest`)

Perintah eksekusi:
```bash
python -m pytest -q
```

| Berkas Uji | Cakupan Modul / Fitur | Jumlah Tes | Status |
|---|---|---:|---|
| `tests/test_cleaner.py` | 5 aksi pembersihan murni (`src/cleaner.py`), edge case `Int64`/`boolean`/`±inf`/angka besar | 88 | Lulus |
| `tests/test_llm_suggest.py` | Ringkasan privasi, aturan domain, guard kode, fallback, & kontrak `src/llm_suggest.py` | 65 | Lulus |
| `tests/test_profiler.py` | `profile_columns`, `count_duplicates`, `count_inf`, `detect_outliers` IQR & z-score | 32 | Lulus |
| `tests/test_loader.py` | CSV `,`/`;`, desimal `,`, fallback encoding (`utf-8`/`cp1252`/`latin-1`), `.xlsx`, error | 20 | Lulus |
| `tests/test_compare.py` | `compare_reports`, `compare_summary`, urutan kolom, validasi skema | 18 | Lulus |
| `tests/test_history.py` | `History.apply`, `undo`, `to_log`, `to_pandas_script` & eksekusi ulang | 16 | Lulus |
| `tests/test_crosstest_cleaner.py` | **Uji silang #19 (Naufal → `cleaner.py`):** integrasi `loader`/`profiler`/`history`/`compare`/PyArrow/50k | 14 | Lulus |
| `tests/test_conftest.py` | Validasi fixture uji deterministik terhitung manual | 12 | Lulus |
| `tests/test_crosstest_profiler_compare.py` | **Uji silang #19 (Marshaniswah → `profiler.py` & `compare.py`):** lintas modul + skala 50k | 12 | Lulus |
| `tests/test_app_saran_ai.py` | Integrasi UI `app.py` (`AppTest`): tombol *Terapkan* Kora AI, `Undo` pelestarian saran, caption model | 11 | Lulus |
| `tests/test_generate_dirty_data.py` | Determinisme generator 50k (`scripts/generate_dirty_data.py`), CLI, & verifikasi `titanic.csv` | 5 | Lulus |
| `tests/test_dataset_sample.py` | Verifikasi angka kekotoran tertanam `data/sample/dirty_sales_id.csv` sesuai `data/README.md` | 2 | Lulus |
| **Total** | **Seluruh modul `src/`, `app.py`, dataset, & generator** | **295** | **295 passed** |

*(Uji silang #19 untuk `src/loader.py` oleh Berwyn juga dijalankan melalui `scripts/buat_file_uji.py` dan tercatat di komentar Issue #19 serta `PROMPT_LOG.md` Entri 29.)*

---

## 3. Lapis 2 — Tabel Hasil Uji Skenario Aplikasi Terintegrasi (`T01–T24`)

Seluruh skenario dapat direproduksi otomatis melalui:
```bash
python scripts/run_qa_t01_t24.py
```

| No | Fitur | Skenario uji | Input | Expected output | Actual output | Status | Tester |
|---|---|---|---|---|---|---|---|
| **T01** | F1 | Unggah CSV normal | `data/sample/titanic.csv` (`,`, desimal `.`) | Pratinjau tampil, jumlah baris & kolom benar | `titanic.csv` terbaca `891 × 15`, pratinjau & tipe kolom valid | **Lulus** | Berwyn *(re-verif. skrip)* |
| **T02** | F1 | CSV `;` + desimal koma | `data/sample/dirty_sales_id.csv` (`decimal=","`) | Kolom angka terbaca numerik setelah opsi desimal koma | Terbaca `300 × 11`; `harga_satuan` (`float64`) & `diskon_persen` (`float64`) otomatis numerik | **Lulus** | Berwyn *(re-verif. skrip)* |
| **T03** | F1 | Encoding `latin-1` | CSV berisi `"Café Latte"` disimpan `latin-1` | Terbaca tanpa error, karakter benar | Terbaca tanpa error; sel `[0]` = `"Café Latte"` utuh | **Lulus** | Berwyn *(re-verif. skrip)* |
| **T04** | F1 | Unggah Excel | `.xlsx` multi-sheet (`3 × 3`) | Pratinjau tampil | Terbaca `3 × 3` (sheet pertama) tanpa error | **Lulus** | Naufal |
| **T05** | F1 (error) | File kosong / format salah | CSV `0 byte`, file `.txt` | Pesan error jelas, aplikasi tidak crash | `LoadError` informatif untuk kedua file (`0 byte` & format `.txt` tidak didukung), tidak crash | **Lulus** | Berwyn *(re-verif. skrip)* |
| **T06** | F2 | Laporan kualitas | `dirty_sales_id.csv` | `dtype`, `n` & `%` kosong, `n` unik, statistik dasar sesuai hitungan manual | 11 kolom terprofil; `jumlah` kosong `15` (`5,0%`), `catatan` kosong `210` (`70,0%`), seluruh angka cocok `data/README.md` | **Lulus** | Marshaniswah *(re-verif. skrip)* |
| **T07** | F2 | Jumlah duplikat | `dirty_sales_id.csv` (5 baris duplikat sengaja) | Duplikat = `5` | `count_duplicates(dirty_sales_id.csv)` = **`5`** | **Lulus** | Marshaniswah *(re-verif. skrip)* |
| **T08** | F3 | Outlier IQR | Kolom `jumlah` (3 outlier sengaja: `250`, `350`, `500`) | 3 baris terdeteksi, batas ditampilkan | IQR (`k=1,5`) mendeteksi tepat **`3`** outlier dengan batas **`[-9,0; 31,0]`** | **Lulus** | Marshaniswah *(re-verif. skrip)* |
| **T09** | F3 (edge) | Z-score kolom konstan | Kolom nilai semua `10` | `0` outlier, tanpa error pembagian nol | Z-score (`threshold=3,0`) mengembalikan **`0`** outlier tanpa `ZeroDivisionError` | **Lulus** | Marshaniswah *(re-verif. skrip)* |
| **T10** | F4 | Imputasi median | Kolom `jumlah` (`15` nilai `NaN`) di `app.py` | `NaN` terisi median, `%` kosong jadi `0` | 15 nilai kosong di `jumlah` terisi median; `n_missing = 0` (`0,0%`) | **Lulus** | Naufal |
| **T11** | F4 (error) | Imputasi mean di kolom teks | Kolom `"kota"` + strategi `mean` di `app.py` | Pesan error jelas, data tidak berubah | Kotak `st.error` tampil (`"Kolom 'kota' bukan numerik, gunakan modus"`); `df_current` 100% utuh | **Lulus** | Naufal |
| **T12** | F4 | Hapus duplikat | `dirty_sales_id.csv` (T07) di `app.py` | Baris berkurang `5`, duplikat = `0` | Baris berkurang `300 → 295` (`-5`), `count_duplicates = 0` | **Lulus** | Naufal |
| **T13** | F4 | Capping outlier | Kolom `jumlah` (T08) di `app.py` | Nilai di luar batas diganti batas; jumlah baris tetap | 3 outlier dipotong ke batas atas **`31,0`**; jumlah baris tetap `295` | **Lulus** | Naufal |
| **T14** | F4 | Standarisasi teks | Kolom `kota` (`" JAKARTA "`, `"jakarta"`, `"jakarta  selatan"`) di `app.py` | Huruf kecil & spasi rapi | Teks `kota` diseragamkan; `n_unique` turun **`13 → 7`** | **Lulus** | Naufal |
| **T15** | F4 | Konversi tipe campuran | Kolom `total_bayar` (`"12"`, `"1.234,5"`, `"abc"`, `""`) di `app.py` | Numerik; nilai invalid jadi `NaN`; jumlah gagal dilaporkan | `total_bayar` menjadi `float64`; tepat **`13`** nilai tidak valid menjadi `NaN` & dilaporkan di UI | **Lulus** | Naufal |
| **T16** | F5 | Pratinjau & log | 3 aksi berturut-turut (`drop_duplicates`, `impute`, `handle_outliers`) | Pratinjau sebelum/sesudah tiap aksi; log berisi 3 langkah berurutan | `df_prev` tersimpan untuk pratinjau Sebelum/Sesudah; `History.to_log()` mencatat tepat `3` langkah berurutan | **Lulus** | Naufal |
| **T17** | F6 | Unduh CSV & data asli utuh | Setelah 5 aksi di `app.py` | CSV terunduh sesuai hasil; data asli tidak berubah | Payload CSV valid (`28.275` B, `295` baris); `df_original` 100% identik dengan data awal | **Lulus** | Naufal |
| **T18** | **AC1** | **50.000 baris** | `data/sample/dirty_sales_50k.csv` (`4,71 MB`) | Unggah, laporan, 3 aksi, unduh tanpa error; catat waktu | `50.000 → 49.500` baris tanpa error: load **`1,57s`**, render UI **`1,99s`**, 3 aksi UI **`13,46s`**, CSV `4,77 MB` **`0,51s`** (**total `17,54s`**) | **Lulus** | Naufal |
| **T19** | **AC2** | Bandingkan laporan | Setelah T16 (`3` aksi) | Tabel sebelum vs sesudah menunjukkan perubahan yang benar | Ringkasan & per kolom akurat: duplikat `5 → 0` (`-5`), missing `jumlah` `15 → 0` (`-15`) | **Lulus** | Berwyn *(re-verif. skrip)* |
| **T20** | **AC3** | **Dataset kedua** | `data/sample/titanic.csv` (`891 × 15`) | Alur penuh berjalan | Alur penuh di `app.py` lulus: duplikat `107 → 0` (`784` baris), missing `age` `177 → 0`, outlier `fare` di-`cap` | **Lulus** | Berwyn *(re-verif. skrip)* |
| **T21** | Opsional | Undo | Setelah 5 aksi di `app.py`, klik *Undo* 1× | Data kembali ke kondisi sebelum aksi terakhir | State kembali persis ke `df_prev` (log berkurang `5 → 4` langkah) | **Lulus** | Naufal |
| **T22** | Opsional | Ekspor skrip pandas | Setelah 5 aksi di `app.py` | Skrip dijalankan pada file asli menghasilkan CSV identik | `exec(to_pandas_script())` pada `df_asli` menghasilkan CSV **100% identik** | **Lulus** | Berwyn *(re-verif. skrip)* |
| **T23** | Keamanan | Tidak ada rahasia | `git log -p --all`, `git ls-files`, `.gitignore`, `.env.example` | Tidak ada key/token di riwayat | **`0`** secret/token di seluruh riwayat commit; `.env` tidak ter-track & tercantum di `.gitignore`; `.env.example` bersih | **Lulus** | Naufal |
| **T24** | README | Kesiapan setup README | `requirements.txt` (`7` paket) & start `app.py` di `.venv` | Aplikasi jalan hanya dengan langkah di README | Seluruh `7` paket `requirements.txt` terpasang; `app.py` start bersih tanpa error | **Lulus** | Naufal |

### Uji Manual Fisik di Browser (`http://localhost:8501`)
Dilakukan langsung oleh Naufal di browser (1 Desember 2026) untuk memverifikasi interaksi fisik `st.file_uploader`, `st.download_button`, dan integrasi live API key:
- **Error handling file (`T05`):**
  - `sample_empty_0byte.csv` (`0 B`) → menampilkan kartu Kora kaget (`"Ups! Kora kaget saat membaca file — File 'sample_empty_0byte.csv' kosong (0 byte)."`), aplikasi tetap stabil tanpa *traceback*.
  - `sample_invalid.txt` (`27 B`) → ditolak langsung oleh filter unggah (`"Error: text/plain files are not allowed."`).
- **Excel multi-sheet (`T04`):** `sample_multi_sheet.xlsx` (`5,3 KB`) menampilkan banner info `"File Excel memiliki 2 sheet (Penjualan, Catatan); yang dibaca: 'Penjualan'."` beserta pratinjau `3 × 3` (`0` duplikat).
- **Unduh fisik & responsivitas (`T17`, `T18`, `T20`, `T22`):** `dirty_sales_id.csv` (unduh CSV & `.py`, tabel Sebelum vs Sesudah), `dirty_sales_50k.csv` (`4,71 MB`, responsif di browser tanpa *hang*), dan `titanic.csv` (`891 × 15`) seluruhnya lulus.
- **Fitur Opsional Kora AI (`#25`):** Diuji dengan API key asli (`models/gemini-3.5-flash-lite`) pada `data/sample/dirty_sales_id.csv` — saran mengikuti aturan domain (`drop_duplicates`, `standardize_text` pada `nama_pelanggan`/`kota`/`produk`/`kategori`, `convert_type` `tanggal → datetime` & angka Indonesia → `float`, serta `impute(drop)` untuk `tanggal`/`nama_pelanggan`), caption bertahap & label model aktif tampil rapi, dan klik **Undo** melestarikan saran AI (PR #64).

---

## 4. Ringkasan Benchmark Performa & Cakupan Dataset (AC1 & AC3)

### Benchmark 50.000 Baris (`data/sample/dirty_sales_50k.csv`, `4,71 MB`)
| Tahap Pengukuran | Level Modul (`src/`) | Level Aplikasi Terintegrasi (`app.py` via `AppTest`) |
|---|---:|---:|
| Bangkitkan CSV (`scripts/generate_dirty_data.py`) | `0,43` dtk | — |
| Muat file (`load_file`, `;` & desimal `,`) | `0,96` dtk | `1,57` dtk |
| Profiling + duplikat + outlier / Render awal UI | `0,12` dtk | `1,99` dtk |
| Terapkan 3 aksi pembersihan (`drop_duplicates`, `impute`, `cap`) | `0,08` dtk *(5 aksi)* | `13,46` dtk *(termasuk re-render UI tiap aksi)* |
| Siapkan payload unduh CSV (`4,77 MB`) | — | `0,51` dtk |
| **Total alur E2E 50.000 baris** | **`~1,08` dtk** *(load+profil)* | **`17,54` dtk** *(0 error, 0 mutasi `df_original`)* |

### Perbandingan 2 Dataset Berbeda (AC3)
| Aspek | Dataset 1: `dirty_sales_id.csv` | Dataset 2: `titanic.csv` |
|---|---|---|
| **Jenis & Sumber** | Buatan kelompok sendiri (data transaksi fiktif Indonesia) | Dataset publik (`mwaskom/seaborn-data`, asal Kaggle Titanic) |
| **Dimensi & Format** | `300 × 11`, pemisah `;`, desimal `,`, UTF-8 (`"Café Latte"`) | `891 × 15`, pemisah `,`, desimal `.`, UTF-8 |
| **Kekotoran Utama** | `5` duplikat, `3` outlier `jumlah`, `13` gagal `total_bayar`, 4 format tanggal, spasi/kapital | `107` duplikat, `688` kosong `deck` (`77,2%`), `177` kosong `age`, `116` outlier `fare`, kolom `bool` |

---

## 5. Log Bug

Seluruh bug nyata yang ditemukan selama review PR, uji silang antarmodul (#19), dan pengujian manual aplikasi:

| ID | Ditemukan di | Deskripsi & Langkah Reproduksi | Penemu | Pemilik | Tindak Lanjut | Status |
|---|---|---|---|---|---|---|
| **B01** | Uji manual `#25` (Kora AI) | Pada `dirty_sales_id.csv` (setelah hapus duplikat), Kora AI menyarankan `impute(mode)` pada `tanggal` & `nama_pelanggan`, `cap` pada `harga_satuan` (>10% outlier), dan melewatkan `standardize_text` pada `nama_pelanggan`/`produk`. | Naufal | Berwyn (`src/llm_suggest.py`) | Menambahkan 5 metrik teks/identitas di `build_summary`, aturan domain di `SYSTEM_PROMPT`, dan penjagaan kode `_terapkan_aturan_domain` + caption UX. | **Diperbaiki** (`dca6d59`, `213610f` — PR #63) |
| **B02** | Uji manual `#25` + `T21` (Undo) | Setelah klik *Minta Rekomendasi AI* → *Terapkan* → klik *Undo Langkah Terakhir*, seluruh daftar rekomendasi AI terhapus (`ai_suggestion = None`) sehingga pengguna terpaksa memanggil ulang API LLM. | Naufal | Marshaniswah (`app.py`) | Menyimpan stack riwayat `ai_suggestion_stack` per langkah sehingga *Undo* memulihkan daftar saran AI sebelumnya tanpa memanggil ulang LLM. | **Diperbaiki** (`0be2121` — PR #64 / Issue #58) |
| **B03** | Uji silang `#19` (`test_crosstest_cleaner.py`) | Memanggil `handle_outliers(df, "flag", 0.2, 0.8, "cap")` pada kolom nullable `boolean` melempar `TypeError` mentah dari pandas (bukan `ValueError` sesuai kontrak `SPEC.md`). | Naufal | Berwyn (`src/cleaner.py`) | Menambahkan cek `is_bool_dtype(df[col])` pada `handle_outliers` agar konsisten melempar `ValueError`. | **Diperbaiki** (`213610f` — PR #63) |
| **B04** | Uji silang `#19` (`test_crosstest_cleaner.py`) | Memanggil `handle_outliers(df, "x", float("nan"), float("nan"), "cap")` diam-diam tidak mengubah apa pun tanpa `ValueError` karena `nan > nan` bernilai `False`. | Naufal | Berwyn (`src/cleaner.py`) | Menambahkan validasi batas `NaN`/`None` agar melempar `ValueError` yang jelas (`±inf` tetap diizinkan). | **Diperbaiki** (`213610f` — PR #63) |
| **B05** | Review PR #56 (`llm_suggest`) | Batas outlier `NaN` pada kolom full-`NaN`, `kolom: null` pada `drop_duplicates`, kolom bernama angka tidak tercocokkan di `build_summary`, dan banner sukses lama tertinggal saat tombol *Terapkan* gagal. | Marshaniswah | Berwyn (`src/llm_suggest.py`, `app.py`) | Normalisasi `kolom`/`parameter` null, pencocokan nama kolom via `str()`, guard batas tak terhingga, & reset banner saat gagal + 11 tes regresi. | **Diperbaiki** (`30b5cea` — PR #56) |
| **B06** | Review PR #50 (`app.py` integrasi) | Kolom bernama angka (`int` dari Excel) gagal diproses di UI/History dan pesan sukses lama tidak dibersihkan saat aksi berikutnya melempar error. | Berwyn | Marshaniswah (`app.py`, `src/history.py`) | Mempertahankan tipe nama kolom asli di `_kolom_numerik_riil` & `History.apply`, membersihkan `last_info`/`last_warning` saat gagal + tes regresi. | **Diperbaiki** (PR #50) |
