"""Tes deteksi & pembacaan format tanggal tidak seragam (Issue #24)."""

from pathlib import Path

import pandas as pd
import pytest

from src.cleaner import convert_type
from src.date_formats import (
    KOLOM_HASIL,
    LAINNYA,
    detect_date_formats,
    kenali_format,
    parse_tanggal,
)
from src.loader import load_file

DIRTY_SALES = Path(__file__).resolve().parent.parent / "data" / "sample" / "dirty_sales_id.csv"


@pytest.mark.parametrize(
    "nilai, label",
    [
        ("2026-08-06", "YYYY-MM-DD"),
        ("2026-8-6", "YYYY-MM-DD"),
        ("2026-08-06 14:30", "YYYY-MM-DD"),
        ("2026-08-06T14:30:05", "YYYY-MM-DD"),
        ("2026/08/06", "YYYY/MM/DD"),
        ("06/08/2026", "DD/MM/YYYY"),
        ("06-08-2026", "DD-MM-YYYY"),
        ("06.08.2026", "DD.MM.YYYY"),
        ("6 Agu 2026", "D Bulan YYYY"),
        ("6 Agustus 2026", "D Bulan YYYY"),
        ("6 Aug 2026", "D Bulan YYYY"),
        ("06-Okt-2026", "D Bulan YYYY"),
        ("  7 Mei 2026 ", "D Bulan YYYY"),
        ("6 Abc 2026", None),
        ("20260806", None),
        ("bukan tanggal", None),
        (20260806, None),
        (None, None),
    ],
)
def test_kenali_format(nilai, label):
    assert kenali_format(nilai) == label


def test_parse_tanggal_iso_tidak_tertukar_hari_bulan():
    """Regresi: dayfirst=True dulu membaca 2026-08-06 sebagai 8 Juni."""
    hasil = parse_tanggal(pd.Series(["2026-08-06", "06/08/2026", "06.08.2026", "6 Agu 2026"]))
    assert hasil.tolist() == [pd.Timestamp("2026-08-06")] * 4


def test_parse_tanggal_nama_bulan_indonesia_dan_jam():
    hasil = parse_tanggal(
        pd.Series(["7 Mei 2026", "1 Desember 2026", "12 Okt 2026", "2026-08-06 14:30"])
    )
    assert hasil.tolist() == [
        pd.Timestamp("2026-05-07"),
        pd.Timestamp("2026-12-01"),
        pd.Timestamp("2026-10-12"),
        pd.Timestamp("2026-08-06 14:30"),
    ]


def test_parse_tanggal_mustahil_dan_tak_dikenal_jadi_nat():
    hasil = parse_tanggal(pd.Series(["31/02/2026", "bukan tanggal", None, "2026-13-01"]))
    assert hasil.isna().all()
    assert pd.api.types.is_datetime64_any_dtype(hasil)


def test_parse_tanggal_format_lain_tetap_lewat_fallback():
    hasil = parse_tanggal(pd.Series(["Aug 6, 2026", "20261127"]))
    assert hasil.tolist() == [pd.Timestamp("2026-08-06"), pd.Timestamp("2026-11-27")]


def test_parse_tanggal_mempertahankan_indeks_dan_tidak_mengubah_input():
    seri = pd.Series(["2026-08-06", None, "6 Agu 2026"], index=["a", "b", "c"])
    salinan = seri.copy()
    hasil = parse_tanggal(seri)
    assert list(hasil.index) == ["a", "b", "c"]
    assert pd.isna(hasil["b"])
    pd.testing.assert_series_equal(seri, salinan)


def test_convert_type_datetime_memakai_format_per_nilai():
    df = pd.DataFrame({"t": ["2026-08-06", "06/08/2026", "6 Agu 2026", "abc", None]})
    hasil, n_gagal = convert_type(df, "t", "datetime")
    assert n_gagal == 1
    assert hasil["t"].iloc[:3].tolist() == [pd.Timestamp("2026-08-06")] * 3


def test_detect_date_formats_tidak_seragam():
    df = pd.DataFrame(
        {
            "tanggal": ["2026-08-06", "06/08/2026", "07/08/2026", "6 Agu 2026", "xx", None, ""],
            "kota": ["Jakarta", "Bandung", "Surabaya", "Medan", "Bogor", None, ""],
            "angka": [1, 2, 3, 4, 5, 6, 7],
        }
    )
    hasil = detect_date_formats(df)
    assert list(hasil.columns) == KOLOM_HASIL
    assert set(hasil["kolom"]) == {"tanggal"}  # kota & angka bukan kolom tanggal
    per_format = hasil.set_index("format")
    assert per_format.loc["DD/MM/YYYY", "jumlah"] == 2
    assert per_format.loc["DD/MM/YYYY", "persen"] == 40.0
    assert per_format.loc["YYYY-MM-DD", "contoh"] == "2026-08-06"
    assert per_format.loc[LAINNYA, "jumlah"] == 1
    assert hasil["jumlah"].sum() == 5
    assert hasil.iloc[0]["format"] == "DD/MM/YYYY"  # terbanyak lebih dulu


def test_detect_date_formats_ambang_min_pct():
    df = pd.DataFrame({"campur": ["2026-08-06", "teks", "teks lain", "lagi"]})
    assert detect_date_formats(df).empty  # 25% < 50%
    assert set(detect_date_formats(df, min_pct=25.0)["kolom"]) == {"campur"}


def test_detect_date_formats_kosong_dan_kolom_angka():
    assert detect_date_formats(pd.DataFrame()).empty
    df = pd.DataFrame({"x": [1.0, 2.0], 2024: ["2026-08-06", "2026-08-07"]})
    hasil = detect_date_formats(df)
    assert hasil["kolom"].tolist() == ["2024"]  # nama kolom angka jadi teks


def test_dirty_sales_id_empat_format_terbaca_semua():
    df = load_file(DIRTY_SALES, DIRTY_SALES.name, sep=None, decimal=",")
    hasil = detect_date_formats(df)
    assert set(hasil["kolom"]) == {"tanggal"}
    assert set(hasil["format"]) == {"YYYY-MM-DD", "DD/MM/YYYY", "DD.MM.YYYY", "D Bulan YYYY"}

    df_dt, n_gagal = convert_type(df, "tanggal", "datetime")
    assert n_gagal == 0
    iso = df["tanggal"].astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$")
    harapan = pd.to_datetime(df.loc[iso, "tanggal"], format="%Y-%m-%d")
    pd.testing.assert_series_equal(df_dt.loc[iso, "tanggal"], harapan, check_names=False)
