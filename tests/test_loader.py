"""Unit test untuk modul src/loader.py (F1)."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd
import pytest

from src.loader import LoadError, load_file


def test_load_csv_koma_normal() -> None:
    isi = b"nama,umur,nilai\nBudi,20,85.5\nSiti,22,90.0\n"
    df = load_file(io.BytesIO(isi), "data.csv")

    assert list(df.columns) == ["nama", "umur", "nilai"]
    assert len(df) == 2
    assert df["umur"].tolist() == [20, 22]
    assert df["nilai"].tolist() == pytest.approx([85.5, 90.0])


def test_load_csv_dari_path(tmp_path: Path) -> None:
    jalur = tmp_path / "contoh.csv"
    jalur.write_text("id,kota\n1,Bandung\n2,Jakarta\n", encoding="utf-8")

    df = load_file(jalur, jalur.name)
    assert len(df) == 2
    assert df["kota"].tolist() == ["Bandung", "Jakarta"]


def test_load_csv_semicolon_dan_desimal_koma() -> None:
    isi = (
        "produk;harga;diskon;tanggal\n"
        "Kopi;1.234,5;12,5;27.11.2026\n"
        "Teh;25.000,75;5,0;28.11.2026\n"
    ).encode("utf-8")

    df = load_file(io.BytesIO(isi), "dirty_sales_id.csv", decimal=",")

    assert list(df.columns) == ["produk", "harga", "diskon", "tanggal"]
    assert pd.api.types.is_numeric_dtype(df["harga"])
    assert pd.api.types.is_numeric_dtype(df["diskon"])
    assert df["harga"].tolist() == pytest.approx([1234.5, 25000.75])
    assert df["diskon"].tolist() == pytest.approx([12.5, 5.0])
    # Tanggal bertitik tidak boleh berubah menjadi angka ribuan
    assert df["tanggal"].tolist() == ["27.11.2026", "28.11.2026"]


def test_load_csv_ribuan_tanpa_desimal_tidak_mengecil() -> None:
    isi = b"a;b\n1.000;x\n2.000;y\n"

    df = load_file(io.BytesIO(isi), "ribuan.csv", decimal=",")

    assert pd.api.types.is_numeric_dtype(df["a"])
    assert df["a"].tolist() == [1000, 2000]
    assert df["b"].tolist() == ["x", "y"]


def test_load_csv_campuran_ribuan_dan_desimal_biasa() -> None:
    isi = b"a;b\n1.234,5;x\n2,5;y\n-1.234,5;z\n+2,0;w\n"

    df = load_file(io.BytesIO(isi), "campuran_harga.csv", decimal=",")

    assert pd.api.types.is_numeric_dtype(df["a"])
    assert df["a"].tolist() == pytest.approx([1234.5, 2.5, -1234.5, 2.0])


def test_load_csv_cp1252_karakter_khusus() -> None:
    isi = "produk,harga\nKopi \u2013 Toraja,50000\nTeh \u201cHijau\u201d,30000\n".encode(
        "cp1252"
    )

    df = load_file(io.BytesIO(isi), "menu_cp1252.csv")

    assert df["produk"].tolist() == ["Kopi – Toraja", "Teh “Hijau”"]


def test_load_csv_latin1_fallback() -> None:
    # Byte 0x81 tidak terdefinisi di cp1252 sehingga memaksa fallback ke latin-1
    isi = "nama,tempat\nAndi,Caf\xe9 Nusantara\nRina,Kode\x81\n".encode("latin-1")

    df = load_file(io.BytesIO(isi), "menu_latin1.csv")

    assert df["tempat"].iloc[0] == "Café Nusantara"
    assert len(df) == 2


def test_load_csv_utf8_bom() -> None:
    isi = "\ufeffkode,jumlah\nA1,10\nB2,20\n".encode("utf-8")

    df = load_file(io.BytesIO(isi), "bom.csv")

    assert list(df.columns) == ["kode", "jumlah"]
    assert df["jumlah"].tolist() == [10, 20]


def test_load_csv_satu_kolom_sep_otomatis() -> None:
    isi = b"kota\nBandung\nSurabaya\n"

    df = load_file(io.BytesIO(isi), "satu_kolom.csv")

    assert list(df.columns) == ["kota"]
    assert df["kota"].tolist() == ["Bandung", "Surabaya"]


def test_load_csv_satu_kolom_desimal_koma() -> None:
    isi = b"harga\n1,5\n2,5\n"

    df = load_file(io.BytesIO(isi), "satu_kolom_desimal.csv", decimal=",")

    assert list(df.columns) == ["harga"]
    assert list(df.index) == [0, 1]
    assert pd.api.types.is_numeric_dtype(df["harga"])
    assert df["harga"].tolist() == pytest.approx([1.5, 2.5])


def test_load_csv_satu_kolom_teks_berkoma() -> None:
    isi = b"nama\nBudi, Ani\nSiti, Eko\n"

    df = load_file(io.BytesIO(isi), "satu_kolom_koma.csv")

    assert list(df.columns) == ["nama"]
    assert list(df.index) == [0, 1]
    assert df["nama"].tolist() == ["Budi, Ani", "Siti, Eko"]


def test_load_xlsx_normal() -> None:
    sumber = pd.DataFrame({"nama": ["Ani", "Budi"], "skor": [88, 92]})
    buf = io.BytesIO()
    sumber.to_excel(buf, index=False, engine="openpyxl")
    buf.seek(0)

    df = load_file(buf, "nilai.xlsx")

    assert list(df.columns) == ["nama", "skor"]
    assert df["skor"].tolist() == [88, 92]


def test_load_xlsx_multi_sheet_membaca_sheet_pertama() -> None:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        pd.DataFrame({"a": [1, 2]}).to_excel(writer, sheet_name="Pertama", index=False)
        pd.DataFrame({"b": [3, 4]}).to_excel(writer, sheet_name="Kedua", index=False)
    buf.seek(0)

    df = load_file(buf, "multi.xlsx")

    assert list(df.columns) == ["a"]
    assert df["a"].tolist() == [1, 2]


def test_load_file_kosong_0_byte_raises_load_error() -> None:
    with pytest.raises(LoadError, match="kosong"):
        load_file(io.BytesIO(b""), "kosong.csv")


def test_load_file_hanya_spasi_raises_load_error() -> None:
    with pytest.raises(LoadError, match="kosong"):
        load_file(io.BytesIO(b"   \n\n  "), "spasi.csv")


def test_load_file_header_saja_raises_load_error() -> None:
    with pytest.raises(LoadError, match="baris data"):
        load_file(io.BytesIO(b"kolom1,kolom2\n"), "header_only.csv")


def test_load_format_tidak_didukung_raises_load_error() -> None:
    with pytest.raises(LoadError, match="tidak didukung"):
        load_file(io.BytesIO(b"halo dunia"), "catatan.txt")


def test_load_xlsx_rusak_raises_load_error() -> None:
    with pytest.raises(LoadError, match="rusak|tidak dapat dibaca"):
        load_file(io.BytesIO(b"bukan isi zip excel yang valid"), "rusak.xlsx")


def test_load_encoding_eksplisit_gagal_raises_load_error() -> None:
    isi = "tempat\nCaf\xe9\n".encode("latin-1")
    with pytest.raises(LoadError, match="encoding"):
        load_file(io.BytesIO(isi), "latin.csv", encoding="utf-8")


def test_loader_tidak_mengimpor_streamlit() -> None:
    assert "streamlit" not in sys.modules or "streamlit" not in load_file.__globals__
