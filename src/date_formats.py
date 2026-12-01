"""Deteksi dan pembacaan format tanggal yang tidak seragam (Issue #24).

Data bergaya Indonesia sering mencampur beberapa format tanggal dalam satu
kolom, misalnya ``2026-08-06``, ``06/08/2026``, ``6 Agu 2026``, dan
``06.08.2026``. Modul ini:

- mengenali format setiap nilai (``kenali_format``) dan meringkasnya per kolom
  (``detect_date_formats``) untuk ditampilkan di laporan kualitas;
- membaca setiap nilai dengan format yang dikenalinya (``parse_tanggal``).
  Ini mencegah ``pd.to_datetime(dayfirst=True)`` salah membaca ISO
  ``2026-08-06`` sebagai 8 Juni, dan memungkinkan nama bulan Indonesia
  (``Mei``, ``Agustus``, ``Okt``, ``Des``) terbaca.

Tidak mengimpor streamlit dan tidak mengubah DataFrame masukan.
"""

from __future__ import annotations

import re
from typing import Any

import pandas as pd

# Nama bulan Indonesia & Inggris (lengkap atau singkatan) -> nomor bulan.
_BULAN: dict[str, int] = {}
for _no, _nama in enumerate(
    [
        ("januari", "january", "jan"),
        ("februari", "february", "feb", "pebruari"),
        ("maret", "march", "mar"),
        ("april", "apr"),
        ("mei", "may"),
        ("juni", "june", "jun"),
        ("juli", "july", "jul"),
        ("agustus", "august", "agu", "agt", "aug", "agus"),
        ("september", "sep", "sept"),
        ("oktober", "october", "okt", "oct"),
        ("november", "nov", "nop", "nopember"),
        ("desember", "december", "des", "dec"),
    ],
    start=1,
):
    for _n in _nama:
        _BULAN[_n] = _no

_JAM = r"(?:[ T]\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?)?"

# (label, pola regex dengan grup bernama y/m/d) — urutan menentukan prioritas.
_FORMAT: list[tuple[str, re.Pattern[str]]] = [
    ("YYYY-MM-DD", re.compile(rf"^(?P<y>\d{{4}})-(?P<m>\d{{1,2}})-(?P<d>\d{{1,2}}){_JAM}$")),
    ("YYYY/MM/DD", re.compile(rf"^(?P<y>\d{{4}})/(?P<m>\d{{1,2}})/(?P<d>\d{{1,2}}){_JAM}$")),
    ("DD/MM/YYYY", re.compile(rf"^(?P<d>\d{{1,2}})/(?P<m>\d{{1,2}})/(?P<y>\d{{4}}){_JAM}$")),
    ("DD-MM-YYYY", re.compile(rf"^(?P<d>\d{{1,2}})-(?P<m>\d{{1,2}})-(?P<y>\d{{4}}){_JAM}$")),
    ("DD.MM.YYYY", re.compile(rf"^(?P<d>\d{{1,2}})\.(?P<m>\d{{1,2}})\.(?P<y>\d{{4}}){_JAM}$")),
    (
        "D Bulan YYYY",
        re.compile(
            rf"^(?P<d>\d{{1,2}})[ -](?P<b>[A-Za-z]+)\.?[ -](?P<y>\d{{4}}){_JAM}$"
        ),
    ),
]
_POLA_JAM = re.compile(r"[ T](\d{1,2}):(\d{2})(?::(\d{2})(?:\.\d+)?)?$")

LAINNYA = "lainnya"
KOLOM_HASIL = ["kolom", "format", "jumlah", "persen", "contoh"]


def _cocokkan(teks: str) -> tuple[str, re.Match[str]] | None:
    for label, pola in _FORMAT:
        m = pola.match(teks)
        if m is None:
            continue
        if label == "D Bulan YYYY" and m.group("b").lower() not in _BULAN:
            continue
        return label, m
    return None


def kenali_format(nilai: Any) -> str | None:
    """Label format tanggal sebuah nilai, atau None bila bukan format yang dikenali.

    Contoh: ``"2026-08-06"`` -> ``"YYYY-MM-DD"``, ``"6 Agu 2026"`` -> ``"D Bulan YYYY"``.
    """
    if not isinstance(nilai, str):
        return None
    hasil = _cocokkan(nilai.strip())
    return hasil[0] if hasil else None


def _ke_timestamp(teks: str) -> pd.Timestamp | None:
    """Membaca satu teks tanggal sesuai formatnya; None bila format tak dikenali.

    Tanggal mustahil (mis. 31/02/2026) menghasilkan ``NaT``.
    """
    hasil = _cocokkan(teks)
    if hasil is None:
        return None
    label, m = hasil
    bulan = _BULAN[m.group("b").lower()] if label == "D Bulan YYYY" else int(m.group("m"))
    jam = menit = detik = 0
    m_jam = _POLA_JAM.search(teks)
    if m_jam:
        jam, menit = int(m_jam.group(1)), int(m_jam.group(2))
        detik = int(m_jam.group(3) or 0)
    try:
        return pd.Timestamp(
            year=int(m.group("y")), month=bulan, day=int(m.group("d")),
            hour=jam, minute=menit, second=detik,
        )
    except ValueError:
        return pd.NaT


def parse_tanggal(seri: pd.Series) -> pd.Series:
    """Mengubah Series menjadi ``datetime64``; tiap nilai dibaca sesuai formatnya.

    Format yang dikenali (lihat ``kenali_format``) dibaca dengan urutan
    tahun/bulan/hari yang pasti. Nilai lain memakai
    ``pd.to_datetime(dayfirst=True, format="mixed")``. Nilai yang tidak dapat
    dibaca menjadi ``NaT``.
    """
    unik = pd.unique(seri.dropna())
    peta: dict[Any, Any] = {}
    sisa: list[Any] = []
    for v in unik:
        ts = _ke_timestamp(v.strip()) if isinstance(v, str) else None
        if ts is None:
            sisa.append(v)
        else:
            peta[v] = ts
    if sisa:
        dibaca = pd.to_datetime(
            pd.Series(sisa, dtype=object), errors="coerce", dayfirst=True, format="mixed"
        )
        peta.update(zip(sisa, dibaca))
    return pd.to_datetime(seri.map(peta), errors="coerce")


def detect_date_formats(df: pd.DataFrame, min_pct: float = 50.0) -> pd.DataFrame:
    """Meringkas format tanggal per kolom teks yang tampak berisi tanggal.

    Kolom dianggap kolom tanggal bila minimal ``min_pct`` persen nilai terisinya
    cocok dengan salah satu format yang dikenali. Nilai terisi yang tidak cocok
    dihitung sebagai format ``"lainnya"``.

    Returns:
        DataFrame ``kolom, format, jumlah, persen, contoh`` (urut per kolom, lalu
        jumlah terbanyak). Kolom dengan lebih dari satu baris berarti formatnya
        tidak seragam. Kosong bila tidak ada kolom tanggal berbentuk teks.
    """
    baris: list[dict[str, Any]] = []
    for col in df.columns:
        seri = df[col]
        if not (pd.api.types.is_object_dtype(seri) or pd.api.types.is_string_dtype(seri)):
            continue
        teks = seri.dropna().astype(str).str.strip()
        teks = teks[teks != ""]
        if teks.empty:
            continue
        label = teks.map(lambda v: kenali_format(v) or LAINNYA)
        hitung = label.value_counts()
        n_cocok = int(hitung.drop(LAINNYA, errors="ignore").sum())
        if 100.0 * n_cocok / len(teks) < min_pct:
            continue
        for fmt, n in hitung.items():
            baris.append(
                {
                    "kolom": str(col),
                    "format": fmt,
                    "jumlah": int(n),
                    "persen": round(100.0 * int(n) / len(teks), 2),
                    "contoh": teks[label == fmt].iloc[0],
                }
            )
    return pd.DataFrame(baris, columns=KOLOM_HASIL)
