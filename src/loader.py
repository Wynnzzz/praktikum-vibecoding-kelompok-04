"""Pembaca file dataset CSV dan Excel (F1) tanpa ketergantungan Streamlit."""

from __future__ import annotations

import codecs
import csv
import io
import os
import re
from pathlib import Path
from typing import Any

import pandas as pd

EKSTENSI_DIDUKUNG = (".csv", ".xlsx")
URUTAN_ENCODING = ("utf-8", "cp1252", "latin-1")
DELIMITER_UMUM = (",", ";", "\t", "|")
PEMISAH_CADANGAN_TUNGGAL = ("\x1f", "\x1e", "\x1d", "\x1c", "\x00")

# Pola angka format Indonesia: ribuan memakai titik (3 digit), desimal memakai koma.
_POLA_ANGKA_ID = re.compile(
    r"^\s*[+-]?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?\s*$"
)


class LoadError(Exception):
    """Exception khusus ketika file dataset gagal dibaca atau tidak valid."""


def _baca_bytes(file: Any, filename: str) -> bytes:
    """Mengambil isi mentah (bytes) dari objek file-like, bytes, atau path."""
    if isinstance(file, (bytes, bytearray)):
        return bytes(file)

    if isinstance(file, (str, os.PathLike)):
        try:
            return Path(file).read_bytes()
        except OSError as exc:
            raise LoadError(
                f"File '{filename}' tidak dapat dibuka: {exc}"
            ) from exc

    if hasattr(file, "read"):
        if hasattr(file, "seek"):
            try:
                file.seek(0)
            except (OSError, io.UnsupportedOperation):
                pass
        data = file.read()
        if isinstance(data, str):
            return data.encode("utf-8")
        if isinstance(data, (bytes, bytearray)):
            return bytes(data)
        raise LoadError(
            f"Isi file '{filename}' tidak bertipe bytes atau teks yang valid."
        )

    raise LoadError(
        f"Objek input untuk '{filename}' tidak dapat dibaca sebagai file."
    )


def _decode_csv(raw_bytes: bytes, filename: str, encoding: str | None) -> str:
    """Mendekode bytes CSV memakai encoding eksplisit atau fallback bertahap.

    Urutan otomatis: BOM UTF-8 (``utf-8-sig``) → ``utf-8`` → ``cp1252``
    (Windows-1252) → ``latin-1``.
    """
    if encoding is not None:
        try:
            return raw_bytes.decode(encoding)
        except (UnicodeDecodeError, LookupError) as exc:
            raise LoadError(
                f"Gagal membaca '{filename}' dengan encoding '{encoding}': {exc}"
            ) from exc

    # Jika file diawali BOM UTF-8, pakai utf-8-sig agar karakter BOM tidak menempel di header.
    if raw_bytes.startswith(codecs.BOM_UTF8):
        try:
            return raw_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            pass

    for enc in ("utf-8", "cp1252"):
        try:
            return raw_bytes.decode(enc)
        except UnicodeDecodeError:
            continue

    # latin-1 memetakan seluruh byte 0x00–0xFF sehingga selalu berhasil sebagai fallback terakhir.
    return raw_bytes.decode("latin-1")


def _pilih_delimiter_header(baris_header: str) -> str | None:
    """Memilih delimiter umum yang paling sering muncul pada baris header."""
    kandidat = [
        (baris_header.count(d), d) for d in DELIMITER_UMUM if d in baris_header
    ]
    if not kandidat:
        return None
    return max(kandidat, key=lambda item: item[0])[1]


def _cari_pemisah_tunggal(teks: str) -> str:
    """Mencari karakter pemisah kontrol yang tidak muncul di teks untuk CSV 1 kolom."""
    for karakter in PEMISAH_CADANGAN_TUNGGAL:
        if karakter not in teks:
            return karakter
    return "\x1f"


def _konversi_ribuan_desimal_koma(df: pd.DataFrame) -> pd.DataFrame:
    """Mengonversi kolom teks yang seluruh nilai non-kosongnya angka format Indonesia.

    Contoh: ``"1.000"``, ``"1.234,5"``, ``"2,5"``, dan ``"-1.234,5"`` menjadi
    numerik, tanpa mengubah kolom tanggal bertitik seperti ``"27.11.2026"`` atau
    kolom bertipe campuran (yang ditangani terpisah oleh ``convert_type``).
    """
    hasil = df.copy()
    for col in hasil.columns:
        seri = hasil[col]
        if not (pd.api.types.is_object_dtype(seri) or pd.api.types.is_string_dtype(seri)):
            continue

        non_kosong = seri.dropna().astype(str).str.strip()
        non_kosong = non_kosong[non_kosong != ""]
        if non_kosong.empty:
            continue

        if non_kosong.map(lambda v: bool(_POLA_ANGKA_ID.match(v))).all():
            bersih = (
                seri.str.strip()
                .str.replace(".", "", regex=False)
                .str.replace(",", ".", regex=False)
            )
            hasil[col] = pd.to_numeric(bersih, errors="coerce")

    return hasil


def _muat_csv(
    raw_bytes: bytes,
    filename: str,
    sep: str | None,
    decimal: str | None,
    encoding: str | None,
) -> pd.DataFrame:
    """Membaca bytes CSV dengan deteksi encoding, delimiter, dan opsi desimal."""
    teks = _decode_csv(raw_bytes, filename, encoding)
    if not teks.strip():
        raise LoadError(f"File '{filename}' kosong atau tidak berisi data.")

    desimal = decimal if decimal is not None else "."
    # Saat desimal koma, baca sebagai string dulu agar format asli ("1.000", "2,5")
    # tidak diubah sebagian oleh pandas sebelum _konversi_ribuan_desimal_koma.
    if desimal == ",":
        read_kwargs: dict[str, Any] = {"dtype": str}
    else:
        read_kwargs = {"decimal": desimal}

    try:
        if sep is None:
            baris_header = next(
                (baris for baris in teks.splitlines() if baris.strip()),
                "",
            )
            delimiter_fallback = _pilih_delimiter_header(baris_header)
            if delimiter_fallback is not None:
                try:
                    df = pd.read_csv(
                        io.StringIO(teks),
                        sep=None,
                        engine="python",
                        **read_kwargs,
                    )
                except (pd.errors.ParserError, csv.Error):
                    df = pd.read_csv(
                        io.StringIO(teks),
                        sep=delimiter_fallback,
                        **read_kwargs,
                    )
            else:
                # CSV satu kolom: gunakan pemisah yang tidak muncul di data agar nilai
                # berkoma ("1,5" atau "Budi, Ani") tidak terpecah menjadi kolom/index.
                pemisah_tunggal = _cari_pemisah_tunggal(teks)
                df = pd.read_csv(
                    io.StringIO(teks),
                    sep=pemisah_tunggal,
                    engine="python",
                    **read_kwargs,
                )
        else:
            df = pd.read_csv(io.StringIO(teks), sep=sep, **read_kwargs)
    except pd.errors.EmptyDataError as exc:
        raise LoadError(
            f"File '{filename}' kosong atau tidak memiliki kolom data."
        ) from exc
    except (pd.errors.ParserError, csv.Error, ValueError, OSError) as exc:
        raise LoadError(
            f"File CSV '{filename}' rusak atau gagal diurai: {exc}"
        ) from exc

    if df.empty or len(df.columns) == 0:
        raise LoadError(f"File '{filename}' tidak memiliki baris data.")

    if desimal == ",":
        df = _konversi_ribuan_desimal_koma(df)

    return df


def _muat_xlsx(raw_bytes: bytes, filename: str) -> pd.DataFrame:
    """Membaca bytes Excel (.xlsx) menggunakan engine openpyxl."""
    try:
        df = pd.read_excel(io.BytesIO(raw_bytes), engine="openpyxl")
    except Exception as exc:
        raise LoadError(
            f"File Excel '{filename}' rusak atau tidak dapat dibaca: {exc}"
        ) from exc

    if df.empty or len(df.columns) == 0:
        raise LoadError(f"File Excel '{filename}' kosong atau tidak memiliki baris data.")

    return df


def load_file(
    file: Any,
    filename: str,
    sep: str | None = None,
    decimal: str | None = None,
    encoding: str | None = None,
) -> pd.DataFrame:
    """Memuat file CSV atau Excel (.xlsx) menjadi DataFrame pandas.

    Args:
        file: Objek file-like (mis. ``BytesIO`` / ``UploadedFile``), ``bytes``,
            atau path menuju file.
        filename: Nama file beserta ekstensinya (digunakan untuk deteksi format
            dan pesan error).
        sep: Pemisah kolom CSV. Jika ``None``, dideteksi otomatis menggunakan
            ``sep=None, engine="python"`` dengan fallback delimiter terbanyak
            di header (atau pembacaan 1 kolom utuh jika tanpa delimiter umum).
        decimal: Pemisah desimal CSV (mis. ``"."`` atau ``","``). Bawaan ``"."``
            bila ``None``.
        encoding: Encoding CSV. Jika ``None``, dicoba bertahap dari BOM UTF-8
            (``utf-8-sig``) / ``utf-8`` → ``cp1252`` → ``latin-1``.

    Returns:
        ``pd.DataFrame`` hasil pembacaan dataset.

    Raises:
        LoadError: Jika ekstensi tidak didukung, file kosong/rusak, atau
            gagal didekode/diurai.
    """
    if not filename or not isinstance(filename, str):
        raise LoadError("Nama file tidak valid atau kosong.")

    ekstensi = Path(filename).suffix.lower()
    if ekstensi not in EKSTENSI_DIDUKUNG:
        raise LoadError(
            f"Format file '{filename}' tidak didukung. "
            f"Gunakan salah satu format: {', '.join(EKSTENSI_DIDUKUNG)}."
        )

    raw_bytes = _baca_bytes(file, filename)
    if len(raw_bytes) == 0:
        raise LoadError(f"File '{filename}' kosong (0 byte).")

    if ekstensi == ".csv":
        return _muat_csv(raw_bytes, filename, sep=sep, decimal=decimal, encoding=encoding)

    return _muat_xlsx(raw_bytes, filename)
