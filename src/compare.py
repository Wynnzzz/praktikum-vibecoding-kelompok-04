"""Modul perbandingan kualitas data sebelum dan sesudah pembersihan (AC2).

Seluruh fungsi di modul ini bersifat murni terhadap input (tidak memodifikasi
DataFrame sumber) dan tidak bergantung pada Streamlit agar dapat diuji langsung
dengan ``pytest``.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype

from src.profiler import KOLOM_LAPORAN, count_duplicates

KOLOM_PERBANDINGAN: list[str] = [
    "kolom",
    "dtype_sebelum",
    "dtype_sesudah",
    "n_missing_sebelum",
    "n_missing_sesudah",
    "selisih_missing",
    "pct_missing_sebelum",
    "pct_missing_sesudah",
    "selisih_pct_missing",
    "n_unique_sebelum",
    "n_unique_sesudah",
    "selisih_unique",
    "mean_sebelum",
    "mean_sesudah",
    "selisih_mean",
    "status",
]

KOLOM_RINGKASAN: list[str] = ["metrik", "sebelum", "sesudah", "selisih"]

_KOLOM_METRIK_NUMERIK: tuple[str, ...] = (
    "n_missing",
    "pct_missing",
    "n_unique",
    "mean",
    "median",
    "std",
    "min",
    "max",
)

_KOLOM_CEK_PERUBAHAN: tuple[str, ...] = (
    "dtype",
    "n_missing",
    "pct_missing",
    "n_unique",
    "mean",
    "median",
    "std",
    "min",
    "max",
)


def _validasi_dataframe(df: object, nama: str) -> None:
    """Memastikan input adalah instance ``pd.DataFrame``."""
    if not isinstance(df, pd.DataFrame):
        raise ValueError(f"Input '{nama}' harus berupa pandas DataFrame.")


def _validasi_laporan(laporan: object, nama: str) -> None:
    """Memastikan input adalah DataFrame keluaran ``profile_columns`` yang valid."""
    _validasi_dataframe(laporan, nama)
    assert isinstance(laporan, pd.DataFrame)

    if laporan.columns.duplicated().any():
        raise ValueError(
            f"Laporan '{nama}' memiliki nama kolom skema yang duplikat."
        )

    kurang = [col for col in KOLOM_LAPORAN if col not in laporan.columns]
    if kurang:
        raise ValueError(
            f"Skema laporan '{nama}' tidak sesuai keluaran profile_columns; "
            f"kolom yang kurang: {', '.join(kurang)}."
        )

    if len(laporan) > 0:
        if laporan["kolom"].isna().any() or laporan["dtype"].isna().any():
            raise ValueError(
                f"Kolom 'kolom' dan 'dtype' pada laporan '{nama}' tidak boleh kosong."
            )
        for col in _KOLOM_METRIK_NUMERIK:
            seri = laporan[col]
            if not is_numeric_dtype(seri) or is_bool_dtype(seri):
                raise ValueError(
                    f"Kolom metrik '{col}' pada laporan '{nama}' harus bertipe numerik."
                )
        for col in ("n_missing", "n_unique"):
            vals = laporan[col].astype("float64")
            if (
                vals.isna().any()
                or np.isinf(vals).any()
                or (vals < 0).any()
                or ((vals % 1) != 0).any()
            ):
                raise ValueError(
                    f"Kolom '{col}' pada laporan '{nama}' harus berisi bilangan bulat non-negatif."
                )


def _sama_skalar(a: object, b: object) -> bool:
    """Membandingkan dua nilai skalar secara aman (termasuk ``NaN``/``pd.NA`` & float)."""
    if pd.isna(a) and pd.isna(b):
        return True
    if pd.isna(a) or pd.isna(b):
        return False
    if (
        not isinstance(a, (bool, np.bool_))
        and not isinstance(b, (bool, np.bool_))
        and isinstance(a, (int, float, np.number))
        and isinstance(b, (int, float, np.number))
    ):
        return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-12)
    return a == b


def _siapkan_laporan(laporan: pd.DataFrame) -> pd.DataFrame:
    """Menyalin kolom relevan laporan dan menambahkan kunci urutan untuk nama kolom kembar."""
    salinan = laporan.loc[:, KOLOM_LAPORAN].copy()
    salinan["kolom"] = salinan["kolom"].astype(str)
    salinan["_urutan"] = salinan.groupby("kolom", sort=False).cumcount()
    return salinan


def compare_reports(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    """Membandingkan laporan kualitas per kolom sebelum dan sesudah pembersihan.

    Menerima dua DataFrame keluaran ``src.profiler.profile_columns`` lalu
    menghitung selisih (``sesudah - sebelum``) untuk ``n_missing``,
    ``pct_missing``, ``n_unique``, dan ``mean``, serta mencatat perubahan
    ``dtype`` dan ``status`` objektif per kolom:
    - ``"tidak berubah"``: seluruh metrik dan ``dtype`` identik.
    - ``"berubah"``: terjadi perubahan pada ``dtype``, ``n_missing``,
      ``pct_missing``, ``n_unique``, atau statistik dasar (``mean``..``max``).
    - ``"kolom baru"``: kolom hanya ada di ``after``.
    - ``"kolom dihapus"``: kolom hanya ada di ``before``.

    Args:
        before: Laporan kualitas sebelum pembersihan (keluaran ``profile_columns``).
        after: Laporan kualitas sesudah pembersihan (keluaran ``profile_columns``).

    Returns:
        DataFrame perbandingan berindeks ``RangeIndex`` dengan kolom tetap
        ``KOLOM_PERBANDINGAN`` yang aman dirender ``st.dataframe`` (PyArrow).

    Raises:
        ValueError: Jika ``before`` atau ``after`` bukan DataFrame atau skema
            kolomnya tidak sesuai keluaran ``profile_columns``.
    """
    _validasi_laporan(before, "before")
    _validasi_laporan(after, "after")

    kiri = _siapkan_laporan(before)
    kiri["_pos_b"] = range(len(kiri))
    kanan = _siapkan_laporan(after)
    kanan["_pos_a"] = range(len(kanan))

    gabung = pd.merge(
        kiri,
        kanan,
        on=["kolom", "_urutan"],
        how="outer",
        suffixes=("_sebelum", "_sesudah"),
        sort=False,
        indicator="_asal",
    )
    gabung = gabung.sort_values(
        by=["_pos_b", "_pos_a"], na_position="last", kind="mergesort"
    ).reset_index(drop=True)

    if gabung.empty:
        kosong = pd.DataFrame(columns=KOLOM_PERBANDINGAN)
        for col in ("kolom", "dtype_sebelum", "dtype_sesudah", "status"):
            kosong[col] = kosong[col].astype("str")
        for col in (
            "n_missing_sebelum",
            "n_missing_sesudah",
            "selisih_missing",
            "n_unique_sebelum",
            "n_unique_sesudah",
            "selisih_unique",
        ):
            kosong[col] = kosong[col].astype("Int64")
        for col in (
            "pct_missing_sebelum",
            "pct_missing_sesudah",
            "selisih_pct_missing",
            "mean_sebelum",
            "mean_sesudah",
            "selisih_mean",
        ):
            kosong[col] = kosong[col].astype("float64")
        return kosong

    status_list: list[str] = []
    for _, baris in gabung.iterrows():
        asal = baris["_asal"]
        if asal == "right_only":
            status_list.append("kolom baru")
        elif asal == "left_only":
            status_list.append("kolom dihapus")
        else:
            berubah = any(
                not _sama_skalar(baris[f"{m}_sebelum"], baris[f"{m}_sesudah"])
                for m in _KOLOM_CEK_PERUBAHAN
            )
            status_list.append("berubah" if berubah else "tidak berubah")

    n_miss_b = gabung["n_missing_sebelum"].round().astype("Int64")
    n_miss_a = gabung["n_missing_sesudah"].round().astype("Int64")
    pct_b = gabung["pct_missing_sebelum"].astype("float64")
    pct_a = gabung["pct_missing_sesudah"].astype("float64")
    n_uniq_b = gabung["n_unique_sebelum"].round().astype("Int64")
    n_uniq_a = gabung["n_unique_sesudah"].round().astype("Int64")
    mean_b = gabung["mean_sebelum"].astype("float64")
    mean_a = gabung["mean_sesudah"].astype("float64")
    with np.errstate(over="ignore", invalid="ignore"):
        selisih_mean = (mean_a - mean_b).replace([np.inf, -np.inf], np.nan)

    hasil = pd.DataFrame(
        {
            "kolom": gabung["kolom"].astype("str"),
            "dtype_sebelum": gabung["dtype_sebelum"].astype("str"),
            "dtype_sesudah": gabung["dtype_sesudah"].astype("str"),
            "n_missing_sebelum": n_miss_b,
            "n_missing_sesudah": n_miss_a,
            "selisih_missing": (n_miss_a - n_miss_b).astype("Int64"),
            "pct_missing_sebelum": pct_b,
            "pct_missing_sesudah": pct_a,
            "selisih_pct_missing": (pct_a - pct_b).round(2),
            "n_unique_sebelum": n_uniq_b,
            "n_unique_sesudah": n_uniq_a,
            "selisih_unique": (n_uniq_a - n_uniq_b).astype("Int64"),
            "mean_sebelum": mean_b,
            "mean_sesudah": mean_a,
            "selisih_mean": selisih_mean,
            "status": pd.Series(status_list, dtype="str"),
        },
        columns=KOLOM_PERBANDINGAN,
    )
    return hasil.reset_index(drop=True)


def compare_summary(df_before: pd.DataFrame, df_after: pd.DataFrame) -> pd.DataFrame:
    """Membandingkan ringkasan tingkat dataset sebelum dan sesudah pembersihan.

    Melengkapi :func:`compare_reports` untuk metrik yang tidak berada di tingkat
    kolom individual (jumlah baris, jumlah kolom, baris duplikat, dan total sel
    kosong).

    Args:
        df_before: DataFrame asli sebelum pembersihan.
        df_after: DataFrame sesudah pembersihan.

    Returns:
        DataFrame 4 baris dengan kolom ``["metrik", "sebelum", "sesudah", "selisih"]``.

    Raises:
        ValueError: Jika ``df_before`` atau ``df_after`` bukan ``pd.DataFrame``.
    """
    _validasi_dataframe(df_before, "df_before")
    _validasi_dataframe(df_after, "df_after")

    baris = [
        ("Jumlah baris", len(df_before), len(df_after)),
        ("Jumlah kolom", df_before.shape[1], df_after.shape[1]),
        ("Baris duplikat", count_duplicates(df_before), count_duplicates(df_after)),
        (
            "Total nilai kosong",
            int(df_before.isna().sum().sum()),
            int(df_after.isna().sum().sum()),
        ),
    ]
    hasil = pd.DataFrame(
        [
            {
                "metrik": nama,
                "sebelum": seb,
                "sesudah": ses,
                "selisih": ses - seb,
            }
            for nama, seb, ses in baris
        ],
        columns=KOLOM_RINGKASAN,
    )
    hasil["metrik"] = hasil["metrik"].astype("str")
    for col in ("sebelum", "sesudah", "selisih"):
        hasil[col] = hasil[col].astype("int64")
    return hasil
