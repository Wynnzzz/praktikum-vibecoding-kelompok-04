"""Unit test untuk generator dataset 50.000 baris dan dataset publik kedua (Issue #15)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from scripts.generate_dirty_data import KOLOM_SKEMA, build_dirty_dataframe, write_dirty_csv
from src.cleaner import convert_type, drop_duplicates, standardize_text
from src.loader import load_file
from src.profiler import count_duplicates, detect_outliers, profile_columns

REPO_ROOT = Path(__file__).resolve().parent.parent
GENERATOR_SCRIPT = REPO_ROOT / "scripts" / "generate_dirty_data.py"
TITANIC_CSV = REPO_ROOT / "data" / "sample" / "titanic.csv"


def test_generator_deterministik_dan_skema_konsisten(tmp_path: Path) -> None:
    df_a = build_dirty_dataframe(n_rows=500, seed=42)
    df_b = build_dirty_dataframe(n_rows=500, seed=42)
    df_c = build_dirty_dataframe(n_rows=500, seed=99)

    assert list(df_a.columns) == KOLOM_SKEMA
    assert df_a.shape == (500, 11)
    assert df_a.equals(df_b)
    assert not df_a.equals(df_c)

    out_a = tmp_path / "a.csv"
    out_b = tmp_path / "b.csv"
    write_dirty_csv(df_a, out_a)
    write_dirty_csv(df_b, out_b)
    assert out_a.read_bytes() == out_b.read_bytes()


def test_generator_validasi_argumen_tidak_valid() -> None:
    with pytest.raises(ValueError):
        build_dirty_dataframe(n_rows=0)
    with pytest.raises(ValueError):
        build_dirty_dataframe(n_rows=100, dup_frac=1.0)
    with pytest.raises(ValueError):
        build_dirty_dataframe(n_rows=100, missing_frac=-0.1)
    with pytest.raises(ValueError):
        build_dirty_dataframe(n_rows=100, outlier_frac=1.5)


def test_generator_end_to_end_dengan_loader_profiler_dan_cleaner(tmp_path: Path) -> None:
    out_csv = tmp_path / "dirty_500.csv"
    df_raw = build_dirty_dataframe(n_rows=500, seed=42)
    write_dirty_csv(df_raw, out_csv)

    df = load_file(out_csv, out_csv.name, sep=None, decimal=",")
    assert df.shape == (500, 11)

    # Kolom numerik format Indonesia otomatis terbaca sebagai numerik saat decimal=","
    assert pd.api.types.is_numeric_dtype(df["jumlah"])
    assert pd.api.types.is_numeric_dtype(df["harga_satuan"])
    assert pd.api.types.is_numeric_dtype(df["diskon_persen"])
    assert pd.api.types.is_string_dtype(df["total_bayar"])

    # Duplikat persis: 1% dari 500 = 5 baris
    assert count_duplicates(df) == 5
    assert len(drop_duplicates(df)) == 495

    # Outlier IQR hanya muncul di kolom jumlah (minimal 3 sesuai batas bawah generator)
    mask_jml, _, _ = detect_outliers(df, "jumlah", method="iqr", threshold=1.5)
    mask_hrg, _, _ = detect_outliers(df, "harga_satuan", method="iqr", threshold=1.5)
    mask_dsk, _, _ = detect_outliers(df, "diskon_persen", method="iqr", threshold=1.5)
    assert int(mask_jml.sum()) == 3
    assert int(mask_hrg.sum()) == 0
    assert int(mask_dsk.sum()) == 0

    # Profil kolom mengandung nilai kosong pada kolom target
    laporan = profile_columns(df).set_index("kolom")
    assert int(laporan.loc["jumlah", "n_missing"]) > 0
    assert int(laporan.loc["catatan", "n_missing"]) == 350

    # Standarisasi teks menurunkan jumlah nilai unik pada kota
    n_unik_kota_awal = int(laporan.loc["kota", "n_unique"])
    df_kota = standardize_text(df, "kota")
    assert int(df_kota["kota"].nunique(dropna=True)) < n_unik_kota_awal

    # Konversi tipe campuran & tanggal campuran
    df_float, n_gagal_tb = convert_type(df, "total_bayar", "float")
    assert pd.api.types.is_numeric_dtype(df_float["total_bayar"])
    assert n_gagal_tb == 10  # 2% dari 500

    df_dt, n_gagal_tgl = convert_type(df, "tanggal", "datetime")
    assert pd.api.types.is_datetime64_any_dtype(df_dt["tanggal"])
    assert n_gagal_tgl == 0


def test_cli_generator_berjalan_sukses(tmp_path: Path) -> None:
    out_csv = tmp_path / "cli_sample.csv"
    proc = subprocess.run(
        [
            sys.executable,
            str(GENERATOR_SCRIPT),
            "--rows",
            "200",
            "--seed",
            "7",
            "--out",
            str(out_csv),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert out_csv.exists()
    df = load_file(out_csv, out_csv.name, sep=None, decimal=",")
    assert df.shape == (200, 11)


def test_titanic_dataset_publik_terbaca_dan_terprofil_sesuai_readme() -> None:
    assert TITANIC_CSV.exists(), "File data/sample/titanic.csv tidak ditemukan."

    df = load_file(TITANIC_CSV, TITANIC_CSV.name)
    assert df.shape == (891, 15)

    laporan = profile_columns(df).set_index("kolom")
    assert int(laporan.loc["age", "n_missing"]) == 177
    assert int(laporan.loc["deck", "n_missing"]) == 688
    assert int(laporan.loc["embarked", "n_missing"]) == 2
    assert int(laporan.loc["embark_town", "n_missing"]) == 2

    assert count_duplicates(df) == 107

    mask_age, _, _ = detect_outliers(df, "age", method="iqr", threshold=1.5)
    mask_fare, _, _ = detect_outliers(df, "fare", method="iqr", threshold=1.5)
    assert int(mask_age.sum()) == 11
    assert int(mask_fare.sum()) == 116
