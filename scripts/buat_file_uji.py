"""Membuat 4 file uji untuk uji silang src/loader.py (Issue #19).

Jalankan dari root repositori: ``python scripts/buat_file_uji.py``.
Hasilnya ditulis ke ``tmp_uji/`` (diabaikan git).
"""

from pathlib import Path

import pandas as pd

FOLDER = Path("tmp_uji")
FOLDER.mkdir(exist_ok=True)

# 1) latin-1: "é" disimpan sebagai byte tunggal 0xE9 (bukan UTF-8)
pd.DataFrame(
    {"nama": ["José", "Ani"], "tempat": ["Café Nusantara", "Warung Kopi"]}
).to_csv(FOLDER / "latin1.csv", index=False, encoding="latin-1")

# 2) pemisah ";" dan angka format Indonesia (ditulis sebagai teks apa adanya)
(FOLDER / "titikkoma.csv").write_text(
    "produk;harga;jumlah\nKopi;1.234,5;3\nTeh;25,75;10\n", encoding="utf-8"
)

# 3) file kosong 0 byte
(FOLDER / "kosong.csv").write_bytes(b"")

# 4) Excel dengan 2 sheet berbeda
with pd.ExcelWriter(FOLDER / "multi.xlsx", engine="openpyxl") as writer:
    pd.DataFrame({"id": [1, 2], "kota": ["Bandung", "Jakarta"]}).to_excel(
        writer, sheet_name="Penjualan", index=False
    )
    pd.DataFrame({"kode": ["A", "B", "C"], "stok": [5, 0, 12]}).to_excel(
        writer, sheet_name="Stok", index=False
    )

for f in sorted(FOLDER.iterdir()):
    print(f"{f.name}: {f.stat().st_size} byte")
