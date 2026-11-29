"""Unit test untuk memverifikasi seluruh fixture bersama di ``tests/conftest.py``.

Memastikan setiap fixture sesuai acuan hitungan manual (normal cases, edge cases,
isolasi mutasi antar tes, kepatuhan batasan tanpa Streamlit, serta guard kasus gagal).
"""

from __future__ import annotations

import ast
import math
from pathlib import Path

import pandas as pd
import pytest


# =============================================================================
# 1. NORMAL CASES
# =============================================================================


def test_df_kotor_kecil_struktur_dan_hitungan_manual(df_kotor_kecil: pd.DataFrame) -> None:
    assert isinstance(df_kotor_kecil, pd.DataFrame)
    assert df_kotor_kecil.shape == (10, 5)
    assert list(df_kotor_kecil.columns) == ["id", "umur", "kota", "gaji", "aktif"]

    # id
    assert int(df_kotor_kecil["id"].isna().sum()) == 0
    assert df_kotor_kecil["id"].mean() == pytest.approx(5.5)
    assert df_kotor_kecil["id"].median() == pytest.approx(5.5)

    # umur (2 NaN dari 10 -> 20%)
    assert int(df_kotor_kecil["umur"].isna().sum()) == 2
    assert int(df_kotor_kecil["umur"].nunique(dropna=True)) == 8
    assert df_kotor_kecil["umur"].mean() == pytest.approx(37.5)
    assert df_kotor_kecil["umur"].median() == pytest.approx(37.5)
    assert df_kotor_kecil["umur"].std(ddof=1) == pytest.approx(math.sqrt(150))
    assert df_kotor_kecil["umur"].min() == pytest.approx(20.0)
    assert df_kotor_kecil["umur"].max() == pytest.approx(55.0)

    # kota (teks kotor dengan kapital & spasi tidak konsisten)
    assert int(df_kotor_kecil["kota"].isna().sum()) == 2
    assert int(df_kotor_kecil["kota"].nunique(dropna=True)) == 6

    # gaji (1 outlier ekstrem 50.0)
    assert int(df_kotor_kecil["gaji"].isna().sum()) == 0
    assert df_kotor_kecil["gaji"].mean() == pytest.approx(10.4)
    assert df_kotor_kecil["gaji"].median() == pytest.approx(6.0)
    assert df_kotor_kecil["gaji"].max() == pytest.approx(50.0)

    # aktif (boolean)
    assert pd.api.types.is_bool_dtype(df_kotor_kecil["aktif"])
    assert int(df_kotor_kecil["aktif"].nunique(dropna=True)) == 2


def test_df_duplikat_kecil_tepat_tiga_duplikat(df_duplikat_kecil: pd.DataFrame) -> None:
    assert df_duplikat_kecil.shape == (8, 3)
    assert int(df_duplikat_kecil.duplicated(keep="first").sum()) == 3
    # Pastikan duplikat yang mengandung NaN/None ikut terhitung
    assert bool(df_duplikat_kecil.duplicated(keep="first").iloc[5]) is True


def test_df_outlier_zscore_terdeteksi_iqr_dan_zscore(
    df_outlier_zscore: pd.DataFrame,
) -> None:
    s = df_outlier_zscore["nilai"]
    assert len(s) == 20

    # IQR (k = 1.5)
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    lower_iqr, upper_iqr = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    assert lower_iqr == pytest.approx(-8.5)
    assert upper_iqr == pytest.approx(29.5)
    assert int(((s < lower_iqr) | (s > upper_iqr)).sum()) == 1

    # Z-score (threshold = 3.0, ddof = 1)
    z = (s - s.mean()) / s.std(ddof=1)
    assert int((z.abs() > 3.0).sum()) == 1
    assert bool(z.abs().iloc[19] > 3.0) is True


# =============================================================================
# 2. EDGE CASES
# =============================================================================


def test_df_outlier_kecil_iqr_satu_zscore_nol(df_outlier_kecil: pd.DataFrame) -> None:
    s = df_outlier_kecil["nilai"]
    assert len(s) == 10

    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    assert (q1 - 1.5 * iqr) == pytest.approx(-3.5)
    assert (q3 + 1.5 * iqr) == pytest.approx(14.5)
    assert int(((s < -3.5) | (s > 14.5)).sum()) == 1

    # Batas matematis: untuk n=10, |z| maksimum ~ 2.8356 < 3.0
    z = (s - s.mean()) / s.std(ddof=1)
    assert float(z.abs().max()) < 3.0
    assert int((z.abs() > 3.0).sum()) == 0


def test_df_konstan_std_nol(df_konstan: pd.DataFrame) -> None:
    s = df_konstan["nilai"]
    assert len(s) == 6
    assert int(s.nunique(dropna=True)) == 1
    assert s.mean() == pytest.approx(10.0)
    assert s.std(ddof=1) == pytest.approx(0.0)


def test_df_semua_nan(df_semua_nan: pd.DataFrame) -> None:
    s = df_semua_nan["kosong"]
    assert len(s) == 4
    assert int(s.isna().sum()) == 4
    assert int(s.nunique(dropna=True)) == 0
    assert pd.isna(s.mean())


def test_df_campuran_tipe_dan_nullable_int(df_campuran: pd.DataFrame) -> None:
    assert df_campuran.shape == (4, 3)
    assert pd.api.types.is_string_dtype(df_campuran["teks_campur"])
    assert pd.api.types.is_datetime64_any_dtype(df_campuran["tanggal"])
    assert int(df_campuran["tanggal"].isna().sum()) == 1

    angka = df_campuran["angka_nullable"]
    assert str(angka.dtype) == "Int64"
    assert int(angka.isna().sum()) == 1
    assert angka.mean() == pytest.approx(20.0)
    assert angka.median() == pytest.approx(20.0)
    assert angka.std(ddof=1) == pytest.approx(10.0)


# =============================================================================
# 3. FAILED / NEGATIVE GUARD CASES
# =============================================================================


def test_akses_kolom_tidak_ada_memicu_keyerror(df_kotor_kecil: pd.DataFrame) -> None:
    with pytest.raises(KeyError):
        _ = df_kotor_kecil["kolom_fiktif"]


def test_kolom_teks_non_numerik_gagal_mean(df_kotor_kecil: pd.DataFrame) -> None:
    assert not pd.api.types.is_numeric_dtype(df_kotor_kecil["kota"])
    with pytest.raises(TypeError):
        df_kotor_kecil["kota"].mean()


# =============================================================================
# 4. KASUS LAIN: ISOLASI ANTAR TES & KEPATUHAN BATASAN PROYEK
# =============================================================================


def test_isolasi_fixture_mutasi_bagian_1(df_kotor_kecil: pd.DataFrame) -> None:
    df_kotor_kecil.loc[0, "umur"] = -999.0
    df_kotor_kecil["kolom_tambahan"] = 1
    assert df_kotor_kecil.loc[0, "umur"] == -999.0


def test_isolasi_fixture_mutasi_bagian_2(df_kotor_kecil: pd.DataFrame) -> None:
    # Fixture harus segar kembali (tidak terpengaruh mutasi dari tes sebelumnya)
    assert df_kotor_kecil.loc[0, "umur"] == pytest.approx(20.0)
    assert "kolom_tambahan" not in df_kotor_kecil.columns


def test_conftest_tidak_mengimpor_streamlit_dan_tidak_bentrok_nama() -> None:
    conftest_path = Path(__file__).parent / "conftest.py"
    tree = ast.parse(conftest_path.read_text(encoding="utf-8"))

    imports: set[str] = set()
    defined_funcs: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.add(node.module.split(".")[0])
        elif isinstance(node, ast.FunctionDef):
            defined_funcs.add(node.name)

    assert "streamlit" not in imports
    # Pastikan tidak menimpa nama fixture lokal milik tests/test_cleaner.py
    fixture_cleaner = {"df_kotor", "df_duplikat", "df_outlier", "df_teks"}
    assert defined_funcs.isdisjoint(fixture_cleaner)
