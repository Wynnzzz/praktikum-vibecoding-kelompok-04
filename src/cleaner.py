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
