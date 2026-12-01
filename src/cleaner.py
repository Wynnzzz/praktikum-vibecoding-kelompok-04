"""Aksi pembersihan data (F4). Semua fungsi murni: input tidak pernah diubah."""

from __future__ import annotations

import math
import re

import pandas as pd
from pandas.api.extensions import ExtensionDtype
from pandas.api.types import is_bool_dtype, is_integer_dtype, is_numeric_dtype

from src.date_formats import parse_tanggal

STRATEGI_IMPUTASI = ("mean", "median", "mode", "drop")

INT64_MIN = -(2**63)
INT64_MAX = 2**63 - 1


def _perlu_float_nullable(seri: pd.Series, *nilai: object) -> bool:
    """True jika ``seri`` bertipe integer nullable dan ada ``nilai`` pecahan.

    Kolom ``Int64`` tidak bisa menyimpan nilai pecahan, sehingga perlu diubah
    ke ``Float64`` sebelum diisi (``fillna``) atau dipotong (``clip``).
    """
    if not (is_integer_dtype(seri) and isinstance(seri.dtype, ExtensionDtype)):
        return False
    for n in nilai:
        if pd.isna(n):
            continue
        angka = float(n)
        if math.isfinite(angka) and not angka.is_integer():
            return True
    return False


def impute(df: pd.DataFrame, col: str, strategy: str) -> pd.DataFrame:
    """Mengisi atau membuang nilai kosong (NaN) pada satu kolom.

    Args:
        df: DataFrame sumber. Tidak diubah.
        col: Nama kolom yang diimputasi.
        strategy: "mean" atau "median" (khusus kolom numerik, bukan bool),
            "mode" (semua tipe), atau "drop" (hapus baris yang kosong di
            kolom ini). Nilai ±inf diabaikan saat menghitung mean/median,
            sama seperti profiler; nilai inf yang sudah ada tidak diubah.

    Returns:
        DataFrame baru hasil imputasi. Untuk "drop", indeks di-reset.
        Untuk "mode" pada kolom tanpa modus (semua NaN), dikembalikan
        salinan tanpa perubahan. Kolom ``Int64`` yang diisi mean/median
        pecahan diubah menjadi ``Float64``.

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

    seri = hasil[col]
    if strategy in ("mean", "median"):
        if not is_numeric_dtype(seri) or is_bool_dtype(seri):
            raise ValueError(f"Kolom '{col}' bukan numerik, gunakan modus")
        terhingga = seri.replace([math.inf, -math.inf], math.nan)
        nilai = terhingga.mean() if strategy == "mean" else terhingga.median()
        if _perlu_float_nullable(seri, nilai):
            # Int64 nullable tidak bisa menampung nilai pengisi pecahan.
            seri = seri.astype("Float64")
    else:
        modus = seri.mode(dropna=True)
        if modus.empty:
            return hasil
        nilai = modus.iloc[0]

    hasil[col] = seri.fillna(nilai)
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

AKSI_OUTLIER = ("remove", "cap")


def handle_outliers(
    df: pd.DataFrame, col: str, lower: float, upper: float, action: str
) -> pd.DataFrame:
    """Menangani outlier pada satu kolom numerik berdasarkan batas yang diberikan.

    Batas ``lower``/``upper`` dihitung modul lain (IQR/z-score) dan bersifat
    inklusif: nilai yang sama dengan batas tidak dianggap outlier. Nilai
    kosong (NaN) tidak dianggap outlier dan dibiarkan apa adanya.

    Args:
        df: DataFrame sumber. Tidak diubah.
        col: Nama kolom numerik yang ditangani.
        lower: Batas bawah.
        upper: Batas atas.
        action: "remove" (hapus baris di luar [lower, upper]) atau
            "cap" (potong nilai ke batas terdekat).

    Returns:
        DataFrame baru. Untuk "remove", indeks di-reset. Untuk "cap" pada
        kolom integer nullable (``Int64``) dengan batas pecahan, kolom
        diubah menjadi ``Float64`` agar nilai batas bisa disimpan.

    Raises:
        KeyError: Kolom tidak ada di DataFrame.
        ValueError: Aksi tidak dikenal, kolom bukan numerik (termasuk
            ``bool``/``boolean``), batas kosong (``NaN``/``None``), atau
            ``lower`` lebih besar dari ``upper``.
    """
    if col not in df.columns:
        raise KeyError(f"Kolom '{col}' tidak ditemukan di data")
    if action not in AKSI_OUTLIER:
        raise ValueError(
            f"Aksi '{action}' tidak dikenal, pilih salah satu: "
            + ", ".join(AKSI_OUTLIER)
        )
    if not is_numeric_dtype(df[col]) or is_bool_dtype(df[col]):
        # bool lolos is_numeric_dtype, tetapi outlier tidak bermakna untuk True/False
        # (selaras dengan impute mean/median dan profiler.detect_outliers).
        raise ValueError(f"Kolom '{col}' bukan numerik, outlier tidak bisa ditangani")
    if pd.isna(lower) or pd.isna(upper):
        # Perbandingan dengan NaN selalu False, jadi tanpa ini cap/remove diam-diam
        # tidak mengubah apa pun (mis. batas IQR dari kolom yang seluruhnya kosong).
        raise ValueError(
            f"Batas outlier kolom '{col}' kosong (lower={lower}, upper={upper}); "
            "hitung ulang batasnya dari data yang berisi angka"
        )
    if lower > upper:
        raise ValueError(
            f"Batas bawah ({lower}) lebih besar dari batas atas ({upper})"
        )

    hasil = df.copy()

    if action == "remove":
        nilai = hasil[col]
        di_luar = ((nilai < lower) | (nilai > upper)).fillna(False)
        return hasil[~di_luar].reset_index(drop=True)

    seri = hasil[col]
    if _perlu_float_nullable(seri, lower, upper):
        # Int64 nullable tidak bisa menampung nilai pecahan hasil clip.
        seri = seri.astype("Float64")
    hasil[col] = seri.clip(lower=lower, upper=upper)
    return hasil

_SPASI_DI_TENGAH = re.compile(r"(?<=\S)\s+(?=\S)")


def _ke_teks(nilai: object) -> str:
    """Mengubah satu nilai menjadi teks; float bulat ditulis tanpa ``.0``."""
    if isinstance(nilai, float) and nilai.is_integer():
        return str(int(nilai))
    return str(nilai)


def standardize_text(
    df: pd.DataFrame, col: str, lower: bool = True, strip: bool = True
) -> pd.DataFrame:
    """Merapikan teks pada satu kolom.

    Spasi ganda (termasuk tab/baris baru) di tengah teks selalu disatukan
    menjadi satu spasi. Nilai non-teks (mis. angka) diubah menjadi teks;
    nilai kosong (NaN/None) tetap kosong, bukan string ``"nan"``.

    Args:
        df: DataFrame sumber. Tidak diubah.
        col: Nama kolom yang dirapikan.
        lower: Jika ``True``, ubah ke huruf kecil.
        strip: Jika ``True``, hapus spasi di awal dan akhir teks.

    Returns:
        DataFrame baru dengan kolom ``col`` berisi teks yang sudah rapi.

    Raises:
        KeyError: Kolom tidak ada di DataFrame.
    """
    if col not in df.columns:
        raise KeyError(f"Kolom '{col}' tidak ditemukan di data")

    hasil = df.copy()
    seri = hasil[col].astype(object)
    terisi = seri.notna()

    teks = seri[terisi].map(_ke_teks)
    if strip:
        teks = teks.str.strip()
    teks = teks.str.replace(_SPASI_DI_TENGAH, " ", regex=True)
    if lower:
        teks = teks.str.lower()

    seri[terisi] = teks
    hasil[col] = seri
    return hasil

TARGET_KONVERSI = ("int", "float", "datetime", "str")

# Angka format Indonesia: ribuan bertitik (kelompok 3 digit), desimal koma.
_POLA_ANGKA_ID = re.compile(r"^[+-]?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?$")


def _kosong(nilai: object) -> bool:
    """True jika nilai dianggap kosong: NaN/None/NaT atau teks berisi spasi saja."""
    if isinstance(nilai, str):
        return nilai.strip() == ""
    return bool(pd.isna(nilai))


def _ke_float(nilai: object) -> float:
    """Mengubah satu nilai menjadi float; mengembalikan NaN jika gagal.

    Teks dibaca dengan format Indonesia lebih dulu ("1.234,5" -> 1234.5).
    Teks yang tidak cocok format Indonesia dicoba sebagai angka biasa
    ("12.5" -> 12.5). Teks "inf"/"infinity"/"nan" dianggap gagal; nilai
    float inf yang sudah numerik dibiarkan.
    """
    if isinstance(nilai, bool):
        return float("nan")
    if isinstance(nilai, (int, float)):
        return float(nilai)
    teks = str(nilai).strip()
    if _POLA_ANGKA_ID.match(teks):
        teks = teks.replace(".", "").replace(",", ".")
    try:
        hasil = float(teks)
    except ValueError:
        return float("nan")
    return hasil if math.isfinite(hasil) else float("nan")


def _ke_int(nilai: object) -> int | None:
    """Mengubah satu nilai menjadi bilangan bulat tanpa lewat float.

    Bilangan bulat besar tetap presisi ("12345678901234567" tidak dibulatkan).
    Mengembalikan ``None`` (gagal) bila nilai berpecahan, bukan angka, tidak
    terhingga, atau di luar rentang int64.
    """
    if isinstance(nilai, bool):
        return None
    if isinstance(nilai, int):
        bulat = nilai
    elif isinstance(nilai, float):
        if not math.isfinite(nilai) or not nilai.is_integer():
            return None
        bulat = int(nilai)
    else:
        teks = str(nilai).strip()
        if _POLA_ANGKA_ID.match(teks):
            bagian_bulat, _, pecahan = teks.replace(".", "").partition(",")
            if pecahan.strip("0"):
                return None
            bulat = int(bagian_bulat)
        else:
            try:
                bulat = int(teks)
            except ValueError:
                angka = _ke_float(teks)
                if not math.isfinite(angka) or not angka.is_integer():
                    return None
                bulat = int(angka)
    return bulat if INT64_MIN <= bulat <= INT64_MAX else None


def _siapkan_tanggal(nilai: object) -> object:
    """Mengubah angka menjadi teks agar ``20261127`` tidak dibaca sebagai epoch."""
    if isinstance(nilai, bool):
        return None
    if isinstance(nilai, (int, float)):
        return _ke_teks(nilai)
    return nilai


def convert_type(
    df: pd.DataFrame, col: str, target: str
) -> tuple[pd.DataFrame, int]:
    """Mengonversi tipe data satu kolom dan menghitung nilai yang gagal.

    Nilai kosong (NaN/None/teks kosong) tetap kosong dan tidak dihitung
    gagal. Nilai berisi yang tidak bisa dikonversi menjadi kosong dan
    dihitung gagal.

    Args:
        df: DataFrame sumber. Tidak diubah.
        col: Nama kolom yang dikonversi.
        target: "int", "float", "datetime", atau "str".
            - "float": format Indonesia ("1.234,5" -> 1234.5), lalu angka biasa.
            - "int": dtype "Int64", dibaca langsung sebagai bilangan bulat
              (tanpa lewat float) agar angka besar tetap presisi; nilai
              berpecahan (mis. 3,75) atau di luar rentang int64 dihitung gagal.
            - "datetime": tiap nilai dibaca sesuai formatnya lewat
              ``src.date_formats.parse_tanggal``: ``YYYY-MM-DD`` tetap
              tahun-bulan-hari, ``DD/MM/YYYY``/``DD-MM-YYYY``/``DD.MM.YYYY``
              hari di depan, dan nama bulan Indonesia/Inggris (``6 Agu 2026``)
              dikenali. Format lain memakai ``pd.to_datetime(dayfirst=True,
              format="mixed")``.
              Angka dibaca sebagai teks (``20261127`` -> 27 Nov 2026), bukan
              detik/nanodetik sejak 1970.
            - "str": teks; float bulat ditulis tanpa ``.0``, NaN tetap NaN.

    Returns:
        Tuple ``(df_baru, n_gagal)``.

    Raises:
        KeyError: Kolom tidak ada di DataFrame.
        ValueError: Target tidak dikenal.
    """
    if col not in df.columns:
        raise KeyError(f"Kolom '{col}' tidak ditemukan di data")
    if target not in TARGET_KONVERSI:
        raise ValueError(
            f"Target '{target}' tidak dikenal, pilih salah satu: "
            + ", ".join(TARGET_KONVERSI)
        )

    hasil = df.copy()
    seri = hasil[col].astype(object)
    terisi = ~seri.map(_kosong).astype(bool)

    if target == "str":
        baru = seri.copy()
        baru[terisi] = seri[terisi].map(_ke_teks)
        baru[~terisi] = float("nan")
        hasil[col] = baru
        return hasil, 0

    if target == "datetime":
        teks_tanggal = seri.where(terisi).map(
            lambda v: _siapkan_tanggal(v) if not _kosong(v) else None
        )
        # Dibaca per format (ISO tetap tahun-bulan-hari, nama bulan Indonesia
        # dikenali); format lain jatuh ke dayfirst=True, format="mixed".
        baru = parse_tanggal(teks_tanggal)
    elif target == "int":
        bulat = [_ke_int(v) if t else None for v, t in zip(seri, terisi)]
        baru = pd.Series(pd.array(bulat, dtype="Int64"), index=seri.index)
    else:
        baru = seri.where(terisi).map(
            lambda v: _ke_float(v) if not _kosong(v) else float("nan")
        ).astype(float)

    n_gagal = int((terisi & baru.isna()).sum())
    hasil[col] = baru
    return hasil, n_gagal