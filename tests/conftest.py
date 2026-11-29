"""Fixture pytest bersama untuk pengujian modul profiler, compare, dan lainnya.

Seluruh fixture dibuat kecil, deterministik, dan mengembalikan salinan DataFrame
baru di setiap tes (``scope="function"``) tanpa membaca file eksternal dan tanpa
ketergantungan Streamlit. Nilai statistik, jumlah duplikat, serta batas outlier
dihitung secara manual di docstring sebagai acuan verifikasi unit test.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


@pytest.fixture
def df_kotor_kecil() -> pd.DataFrame:
    """DataFrame kotor 10 baris berisi kolom int, float+NaN, teks, outlier, dan bool.

    Acuan hitungan manual:
    - ``id`` (int64): n_missing=0, pct_missing=0.0, n_unique=10,
      mean=5.5, median=5.5, min=1.0, max=10.0.
    - ``umur`` (float64): 8 nilai terisi (20..55 step 5), 2 NaN ->
      n_missing=2, pct_missing=20.0, n_unique=8,
      mean=37.5, median=37.5, std=sqrt(150)~=12.2474, min=20.0, max=55.0.
    - ``kota`` (str): 8 terisi, 2 None -> n_missing=2, pct_missing=20.0,
      n_unique=6 (karena variasi kapital & spasi), statistik numerik = NaN.
    - ``gaji`` (float64): 10 nilai (termasuk 1 outlier ekstrem 50.0) ->
      n_missing=0, pct_missing=0.0, n_unique=6,
      mean=10.4, median=6.0, min=5.0, max=50.0.
    - ``aktif`` (bool): n_missing=0, pct_missing=0.0, n_unique=2,
      statistik numerik = NaN (boolean diperlakukan non-numerik).
    """
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            "umur": [20.0, 25.0, 30.0, 35.0, 40.0, np.nan, 45.0, 50.0, 55.0, np.nan],
            "kota": [
                "Jakarta",
                "jakarta",
                " Bandung ",
                None,
                "Bogor",
                "Jakarta",
                "Surabaya",
                "Bandung",
                None,
                "Bogor",
            ],
            "gaji": [5.0, 6.0, 5.5, 6.5, 7.0, 6.0, 5.5, 6.5, 50.0, 6.0],
            "aktif": [True, False, True, True, False, True, False, True, False, True],
        }
    )


@pytest.fixture
def df_duplikat_kecil() -> pd.DataFrame:
    """DataFrame 8 baris dengan tepat 3 baris duplikat (termasuk duplikat berisi NaN).

    Acuan hitungan manual:
    - Baris 2 duplikat baris 0: ``(1, "Jakarta", 10.0)``
    - Baris 4 duplikat baris 1: ``(2, "Bandung", 20.0)``
    - Baris 5 duplikat baris 3: ``(3, None, NaN)``
    - ``count_duplicates`` == 3.
    """
    return pd.DataFrame(
        {
            "id": [1, 2, 1, 3, 2, 3, 4, 5],
            "kota": [
                "Jakarta",
                "Bandung",
                "Jakarta",
                None,
                "Bandung",
                None,
                "Bogor",
                "Surabaya",
            ],
            "skor": [10.0, 20.0, 10.0, np.nan, 20.0, np.nan, 30.0, 40.0],
        }
    )


@pytest.fixture
def df_outlier_kecil() -> pd.DataFrame:
    """DataFrame 10 baris (``1..9, 100``) untuk uji IQR dan batas matematis z-score.

    Acuan hitungan manual kolom ``nilai``:
    - IQR (threshold=1.5): Q1=3.25, Q3=7.75, IQR=4.5 ->
      lower=-3.5, upper=14.5 -> 1 outlier (indeks 9, nilai 100.0).
    - Z-score (threshold=3.0, ddof=1): mean=14.5, std~=30.1524 ->
      |z| maksimum ~= 2.8356 < 3.0 -> 0 outlier (mustahil > 3 untuk n <= 10).
    """
    return pd.DataFrame(
        {"nilai": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 100.0]}
    )


@pytest.fixture
def df_outlier_zscore() -> pd.DataFrame:
    """DataFrame 20 baris (``1..19, 100``) untuk uji deteksi outlier IQR & z-score.

    Acuan hitungan manual kolom ``nilai``:
    - IQR (threshold=1.5): Q1=5.75, Q3=15.25, IQR=9.5 ->
      lower=-8.5, upper=29.5 -> 1 outlier (indeks 19, nilai 100.0).
    - Z-score (threshold=3.0, ddof=1): mean=14.5, std~=20.8567 ->
      lower~=-48.0700, upper~=77.0700 -> 1 outlier (indeks 19, nilai 100.0, z~=4.0994).
    """
    return pd.DataFrame({"nilai": [float(i) for i in range(1, 20)] + [100.0]})


@pytest.fixture
def df_konstan() -> pd.DataFrame:
    """DataFrame 6 baris dengan kolom konstan (``std == 0``) untuk edge case z-score.

    Acuan hitungan manual kolom ``nilai``:
    - n_missing=0, n_unique=1, mean=10.0, median=10.0, std=0.0, min=10.0, max=10.0.
    - Deteksi outlier z-score -> 0 outlier, tanpa error pembagian nol.
    """
    return pd.DataFrame({"nilai": [10.0] * 6})


@pytest.fixture
def df_semua_nan() -> pd.DataFrame:
    """DataFrame 4 baris berisi seluruh nilai ``NaN`` (float64).

    Acuan hitungan manual kolom ``kosong``:
    - n_missing=4, pct_missing=100.0, n_unique=0, semua statistik numerik = NaN.
    - Deteksi outlier -> semua mask False, tanpa error.
    """
    return pd.DataFrame({"kosong": [np.nan, np.nan, np.nan, np.nan]})


@pytest.fixture
def df_campuran() -> pd.DataFrame:
    """DataFrame 4 baris berisi teks campuran, datetime dengan NaT, dan Int64 nullable.

    Acuan hitungan manual:
    - ``teks_campur`` (str): n_missing=0, n_unique=4, statistik numerik = NaN.
    - ``tanggal`` (datetime64): n_missing=1, pct_missing=25.0, n_unique=3,
      statistik numerik = NaN.
    - ``angka_nullable`` (Int64): nilai ``[10, <NA>, 20, 30]`` ->
      n_missing=1, pct_missing=25.0, n_unique=3,
      mean=20.0, median=20.0, std=10.0, min=10.0, max=30.0.
    """
    return pd.DataFrame(
        {
            "teks_campur": ["12", "dua belas", "", "3,5"],
            "tanggal": pd.to_datetime(["2026-01-01", "2026-01-02", pd.NaT, "2026-01-04"]),
            "angka_nullable": pd.Series([10, pd.NA, 20, 30], dtype="Int64"),
        }
    )
