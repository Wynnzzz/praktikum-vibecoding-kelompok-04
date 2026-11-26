# Prompt Log — Kelompok 04

## Ringkasan
| No | Tanggal | Anggota | Alat LLM | Tujuan Prompt | Prompt | Ringkasan Respons | Hasil | Tindak Lanjut |
|---|---|---|---|---|---|---|---|---|
| 1 | 26 Nov 2026 | Berwyn | Claude | Membuat `impute` di cleaner.py + tes | [lihat #2](#entri-2) | `impute` sebagai fungsi murni + 12 tes pytest | Berhasil | Lanjut `drop_duplicates` |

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
- **Commit terkait:** (belum di-commit)