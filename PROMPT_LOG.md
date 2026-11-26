# Prompt Log — Kelompok 04

## Ringkasan
| No | Tanggal | Anggota | Alat LLM | Tujuan Prompt | Prompt | Ringkasan Respons | Hasil | Tindak Lanjut |
|---|---|---|---|---|---|---|---|---|
| 1 | 26 Nov 2026 | Berwyn | Claude | Membuat `impute` di cleaner.py + tes | [lihat #1](#entri-1) | `impute` sebagai fungsi murni + 12 tes pytest | Berhasil | Lanjut `drop_duplicates` |
| 2 | 26 Nov 2026 | Berwyn | Claude | Menambah `drop_duplicates` tanpa menulis ulang cleaner.py | [lihat #2](#entri-2) | Fungsi baru + 6 tes pytest, hanya bagian yang ditambahkan | Berhasil | Lanjut `handle_outliers` (#7) |
| 3 | 26 Nov 2026 | Berwyn | Claude | Membuat `handle_outliers` dengan rencana edge case dulu | [lihat #3](#entri-3) | Rencana 3 poin, lalu fungsi + 12 tes; bug NA pada kolom `Int64` ditemukan dan diperbaiki saat pengujian | Berhasil | Lanjut `standardize_text` (#8) |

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
- **Commit terkait:** `76931ad` feat: add drop_duplicates to cleaner

### Entri 3
- **Tanggal:** 26 Nov 2026
- **Anggota:** Berwyn Izzut Taghyir
- **Alat LLM:** Claude (Claude Code, model Opus 5.5)
- **Teknik:** Chain of thought, Context setting, Constraint prompting
- **Tujuan prompt:** membuat `handle_outliers(df, col, lower, upper, action)` di `src/cleaner.py`, dengan meminta LLM menjelaskan dulu perlakuan NaN, input tidak valid, dan daftar tes sebelum menulis kode
- **Prompt lengkap:**
  ```
  Kontrak (dari SPEC.md):
    handle_outliers(df, col, lower, upper, action) -> pd.DataFrame
    action: "remove" (hapus baris di luar [lower, upper]) | "cap" (clip ke batas)
  Batas lower/upper dihitung modul lain (IQR/z-score) dan dikirim sebagai angka.

  Sebelum menulis kode, sebutkan dulu dalam poin singkat:
  1. Bagaimana NaN diperlakukan pada remove dan cap (usulan: NaN dibiarkan).
  2. Apa yang terjadi jika lower > upper atau kolom bukan numerik.
  3. Tes apa saja yang dibutuhkan.
  Setelah itu tulis fungsinya dengan gaya yang sama seperti kode berikut, beserta tesnya:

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

  def drop_duplicates(
      df: pd.DataFrame, subset: list[str] | None = None
  ) -> pd.DataFrame:
      """Menghapus baris duplikat dan mempertahankan kemunculan pertama.

      Args:
          df: DataFrame sumber. Tidak diubah.
          subset: Daftar nama kolom acuan duplikat. ``None`` berarti
              seluruh kolom dibandingkan.

      Returns:
          DataFrame baru tanpa baris duplikat, dengan indeks di-reset.

      Raises:
          KeyError: Ada kolom di ``subset`` yang tidak ditemukan di data.
      """
      if isinstance(subset, str):
          subset = [subset]
      if subset is not None:
          hilang = [c for c in subset if c not in df.columns]
          if hilang:
              raise KeyError(
                  "Kolom tidak ditemukan di data: "
                  + ", ".join(f"'{c}'" for c in hilang)
              )

      hasil = df.copy()
      return hasil.drop_duplicates(subset=subset, keep="first").reset_index(drop=True)
  ```
- **Ringkasan respons:** LLM menjawab rencana lebih dulu:
  1. NaN tidak dianggap outlier. Pada `remove` baris NaN tidak dihapus, pada `cap` `clip()` membiarkan NaN. Batas bersifat inklusif.
  2. `lower > upper`, kolom non-numerik, dan aksi tidak dikenal memicu `ValueError`; kolom tidak ada memicu `KeyError`. Semua validasi dilakukan sebelum `df.copy()`.
  3. Daftar tes: remove, cap, NaN dibiarkan, batas inklusif, kolom `Int64` dengan NA, empat kasus error, dan input tidak berubah.

  Setelah itu LLM menulis `AKSI_OUTLIER` + `handle_outliers` (remove memakai mask lalu `reset_index(drop=True)`, cap memakai `clip(lower, upper)`) dan 12 tes baru. LLM juga mencatat bahwa `cap` pada kolom integer dengan batas desimal mengubah kolom menjadi float. Hasil `python -m pytest tests/test_cleaner.py`: 30 passed.
- **Hasil:** Berhasil
- **Analisis error (jika ada):** saat LLM menguji draf pertamanya, `remove` pada kolom nullable `Int64` ikut membuang baris `<NA>`. Penyebabnya, perbandingan dengan `pd.NA` menghasilkan NA, bukan False, dan pandas memperlakukan NA di mask sebagai baris yang tidak dipilih. LLM memperbaikinya dengan `.fillna(False)` pada mask dan menambahkan tes `test_handle_outliers_remove_nullable_int`. Langkah "sebutkan rencana dulu" (chain of thought) membuat kasus NaN dipikirkan sejak awal, sehingga bug ini tertangkap sebelum kode ditempel ke repo.
- **Modifikasi manual:** tidak ada; kode dan tes ditempel apa adanya
- **Tindak lanjut:** perbaiki pesan commit (lihat catatan di bawah); PR `feat/berwyn-handle-outliers` → `main` dengan `Closes #7`; lanjut `standardize_text` (#8)
- **Commit terkait:** `e0cfc38` (berisi `handle_outliers`, tetapi pesan commit-nya keliru: "feat: add drop_duplicates to cleaner")