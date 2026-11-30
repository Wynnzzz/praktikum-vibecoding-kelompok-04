"""Unit test verifikasi dataset kotor buatan kelompok ``data/sample/dirty_sales_id.csv`` (Issue #4)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.cleaner import convert_type, drop_duplicates, standardize_text
from src.loader import load_file
from src.profiler import count_duplicates, detect_outliers, profile_columns

SAMPLE_CSV = Path(__file__).resolve().parent.parent / "data" / "sample" / "dirty_sales_id.csv"


def test_dirty_sales_id_terbaca_loader_koma_dan_titik() -> None:
    assert SAMPLE_CSV.exists(), "File data/sample/dirty_sales_id.csv tidak ditemukan."

    df_koma = load_file(SAMPLE_CSV, SAMPLE_CSV.name, sep=None, decimal=",")
    assert df_koma.shape == (300, 11)

    # Pembacaan dengan pemisah desimal bawaan "." juga tidak boleh crash
    df_titik = load_file(SAMPLE_CSV, SAMPLE_CSV.name, sep=None, decimal=".")
    assert df_titik.shape == (300, 11)

    # Kolom angka format Indonesia otomatis numerik saat decimal=","
    assert pd.api.types.is_numeric_dtype(df_koma["jumlah"])
    assert pd.api.types.is_numeric_dtype(df_koma["harga_satuan"])
    assert pd.api.types.is_numeric_dtype(df_koma["diskon_persen"])

    # Kolom campuran total_bayar tetap teks saat dimuat
    assert pd.api.types.is_string_dtype(df_koma["total_bayar"])


def test_dirty_sales_id_kekotoran_tertanam_sesuai_readme() -> None:
    df = load_file(SAMPLE_CSV, SAMPLE_CSV.name, sep=None, decimal=",")
    laporan = profile_columns(df).set_index("kolom")

    # T07 / T12: tepat 5 baris duplikat penuh
    assert count_duplicates(df) == 5
    assert len(drop_duplicates(df)) == 295

    # T08 / T13: tepat 3 outlier pada kolom 'jumlah' (IQR 1.5)
    mask, lower, upper = detect_outliers(df, "jumlah", method="iqr", threshold=1.5)
    assert int(mask.sum()) == 3
    assert lower == pytest.approx(-9.0)
    assert upper == pytest.approx(31.0)
    assert sorted(df.loc[mask, "jumlah"].tolist()) == [250.0, 350.0, 500.0]

    # T06: jumlah missing sesuai dokumentasi data/README.md
    assert int(laporan.loc["tanggal", "n_missing"]) == 5
    assert int(laporan.loc["nama_pelanggan", "n_missing"]) == 10
    assert int(laporan.loc["kota", "n_missing"]) == 8
    assert int(laporan.loc["kategori", "n_missing"]) == 12
    assert int(laporan.loc["jumlah", "n_missing"]) == 15
    assert int(laporan.loc["harga_satuan", "n_missing"]) == 10
    assert int(laporan.loc["diskon_persen", "n_missing"]) == 20
    assert int(laporan.loc["total_bayar", "n_missing"]) == 8
    assert int(laporan.loc["catatan", "n_missing"]) == 210

    # T14: standarisasi teks menurunkan n_unique pada 'kota'
    n_unik_kota_awal = int(laporan.loc["kota", "n_unique"])
    df_kota_bersih = standardize_text(df, "kota")
    assert int(df_kota_bersih["kota"].nunique(dropna=True)) < n_unik_kota_awal

    # T15: konversi tipe total_bayar -> float melaporkan tepat 13 nilai gagal
    df_float, n_gagal_float = convert_type(df, "total_bayar", "float")
    assert pd.api.types.is_numeric_dtype(df_float["total_bayar"])
    assert n_gagal_float == 13

    # Format tanggal campuran seluruhnya terbaca tanpa gagal
    df_dt, n_gagal_dt = convert_type(df, "tanggal", "datetime")
    assert pd.api.types.is_datetime64_any_dtype(df_dt["tanggal"])
    assert n_gagal_dt == 0
