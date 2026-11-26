# Prompt Log — Kelompok 04

## Ringkasan
| No | Tanggal | Anggota | Alat LLM | Tujuan Prompt | Prompt | Ringkasan Respons | Hasil | Tindak Lanjut |
|---|---|---|---|---|---|---|---|---|
| 1 | 26 Nov 2026 | Berwyn | Claude | Membuat `impute` di cleaner.py + tes | [lihat #1](#entri-1) | `impute` sebagai fungsi murni + 12 tes pytest | Berhasil | Lanjut `drop_duplicates` |
| 2 | 26 Nov 2026 | Berwyn | Claude | Menambah `drop_duplicates` tanpa menulis ulang cleaner.py | [lihat #2](#entri-2) | Fungsi baru + 6 tes pytest, hanya bagian yang ditambahkan | Berhasil | Lanjut `handle_outliers` (#7) |

## Detail

### Entri 1
- **Tanggal:** 26 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Role prompting, Context setting, Constraint prompting, Output formatting
- **Tujuan prompt:** membuat fungsi `impute` di `src/cleaner.py` sebagai fungsi murni sesuai kontrak SPEC.md, beserta unit test pytest
- **Prompt lengkap:**
  ```
  Kamu adalah senior Python developer yang ahli pandas dan menulis kode yang mudah diuji.

  KONTEKS
  Kami membuat aplikasi Streamlit "Asisten Pembersihan Data". Logika ada di
  folder src/ dan TIDAK boleh mengimpor streamlit. File yang sedang dibuat:
  src/cleaner.py. Kontrak dari SPEC.md:
    impute(df: pd.DataFrame, col: str, strategy: str) -> pd.DataFrame
    strategy: "mean" | "median" | "mode" | "drop"

  BATASAN
  - Python <versi>, pandas <versi>, tanpa library lain.
  - Fungsi murni: jangan mengubah df input; kerjakan pada df.copy().
  - mean/median hanya untuk kolom numerik; selain itu raise ValueError
    berbahasa Indonesia, mis. "Kolom 'kota' bukan numerik, gunakan modus".
  - Kolom tidak ada -> raise KeyError berbahasa Indonesia.
  - strategy tidak dikenal -> raise ValueError.
  - mode: jika modus tidak ada (kolom semua NaN), kembalikan salinan tanpa perubahan.
  - drop: hapus baris yang NaN di kolom tersebut, lalu reset_index(drop=True).
  - Sertakan type hints dan docstring berbahasa Indonesia.

  OUTPUT
  1) Isi src/cleaner.py (import + fungsi impute saja).
  2) tests/test_cleaner.py dengan pytest: kasus mean, median, mode, drop,
     kolom teks + mean (error), kolom tidak ada, dan tes bahwa df input tidak berubah.
  Tanpa penjelasan panjang.
  ```
- **Ringkasan respons:** LLM menulis `src/cleaner.py` berisi `impute` (validasi kolom & strategi, `df.copy()`, mean/median hanya untuk kolom numerik, modus mengembalikan salinan bila kolom semua NaN, drop + `reset_index(drop=True)`) serta `src/__init__.py` kosong agar `src` bisa diimpor. `tests/test_cleaner.py` berisi tes mean, median, mode, drop, mean pada kolom teks, kolom tidak ada, ditambah dua tes di luar daftar (strategi tidak dikenal, modus pada kolom semua NaN), dan tes "input tidak berubah" untuk keempat strategi. Hasil `python -m pytest tests/test_cleaner.py`: 12 passed.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** placeholder `<versi>` untuk Python dan pandas terkirim tanpa diisi; kode diuji dengan versi yang terpasang di laptop (Python 3.15.2, pandas 3.1.1). Versi final perlu dikunci di `requirements.txt`.
- **Modifikasi manual:** belum ada
- **Tindak lanjut:** isi versi di `requirements.txt`; lanjut prompt `drop_duplicates`
- **Commit terkait:** `02fa076` feat: implement mean, median, mode imputation

### Entri 2
- **Tanggal:** 26 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Context setting, Constraint prompting, Output formatting
- **Tujuan prompt:** menambahkan `drop_duplicates(df, subset=None)` ke `src/cleaner.py` dengan gaya yang sama seperti `impute`, tanpa LLM menulis ulang fungsi yang sudah ada
- **Prompt lengkap:**
  ```
  Berikut isi src/cleaner.py saat ini:

  """Aksi pembersihan data (F4). Semua fungsi murni: input tidak pernah diubah."""

  from __future__ import annotations

  import pandas as pd
  from pandas.api.types import is_numeric_dtype

  STRATEGI_IMPUTASI = ("mean", "median", "mode", "drop")


  def impute(df: pd.DataFrame, col: str, strategy: str) -> pd.DataFrame:
      """Mengisi atau membuang nilai kosong (NaN) pada satu kolom.

      Args:
          df: DataFrame sumber. Tidak diubah.
          col: Nama kolom yang diimputasi.
          strategy: "mean" atau "median" (khusus kolom numerik), "mode"
              (semua tipe), atau "drop" (hapus baris yang kosong di kolom ini).

      Returns:
          DataFrame baru hasil imputasi. Untuk "drop", indeks di-reset.
          Untuk "mode" pada kolom tanpa modus (semua NaN), dikembalikan
          salinan tanpa perubahan.

      Raises:
          KeyError: Kolom tidak ada di DataFrame.
          ValueError: Strategi tidak dikenal, atau mean/median pada kolom
              non-numerik.
      """
      if col not in df.columns:
          raise KeyError(f"Kolom '{col}' tidak ditemukan di data")
      if strategy not in STRATEGI_IMPUTASI:
          raise ValueError(
              f"Strategi '{strategy}' tidak dikenal, pilih salah satu: "
              + ", ".join(STRATEGI_IMPUTASI)
          )

      hasil = df.copy()

      if strategy == "drop":
          return hasil.dropna(subset=[col]).reset_index(drop=True)

      if strategy in ("mean", "median"):
          if not is_numeric_dtype(hasil[col]):
              raise ValueError(f"Kolom '{col}' bukan numerik, gunakan modus")
          nilai = hasil[col].mean() if strategy == "mean" else hasil[col].median()
      else:
          modus = hasil[col].mode(dropna=True)
          if modus.empty:
              return hasil
          nilai = modus.iloc[0]

      hasil[col] = hasil[col].fillna(nilai)
      return hasil

  Tambahkan fungsi drop_duplicates(df, subset=None) -> pd.DataFrame dengan gaya
  yang sama (fungsi murni, docstring, pesan error Indonesia). subset boleh None
  (semua kolom) atau list nama kolom; jika ada kolom di subset yang tidak ada,
  raise KeyError yang menyebut nama kolomnya. Pertahankan baris pertama (keep="first")
  dan reset_index(drop=True).

  Format jawaban: HANYA fungsi baru dan tes pytest baru untuk ditambahkan,
  jangan menulis ulang fungsi yang sudah ada.
  ```
- **Ringkasan respons:** LLM hanya memberikan fungsi `drop_duplicates` (docstring, `df.copy()`, `KeyError` yang menyebut semua kolom subset yang hilang, `keep="first"`, `reset_index(drop=True)`) dan 6 tes baru: semua kolom, subset + baris pertama dipertahankan, tanpa duplikat, kolom subset tidak ada, serta input tidak berubah untuk `subset=None` dan `["id"]`. Di luar permintaan, LLM menambahkan normalisasi `subset` berupa string menjadi list (agar `"id"` tidak diperiksa per huruf) dan memberi tahu bahwa baris itu boleh dihapus. LLM juga mengingatkan agar baris import di tes diubah menjadi `from src.cleaner import drop_duplicates, impute`. Hasil `python -m pytest tests/test_cleaner.py`: 18 passed.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** tidak ada error. Dibanding Entri 1, menempelkan isi file saat ini + membatasi format jawaban membuat LLM tidak menulis ulang `impute`, sehingga diff hanya berisi fungsi baru.
- **Modifikasi manual:** tidak ada; kode ditempel apa adanya, normalisasi `subset` string dipertahankan
- **Tindak lanjut:** PR `feat/berwyn-drop-duplicates` → `main` dengan `Closes #6`; lanjut `handle_outliers` (#7)
- **Commit terkait:** 76931ad (HEAD -> feat/berwyn-drop-duplicates, origin/feat/berwyn-drop-duplicates, feat/berwyn-cleaner) feat: add drop_duplicates to cleaner