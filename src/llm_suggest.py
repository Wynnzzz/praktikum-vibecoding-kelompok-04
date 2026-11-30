"""Saran pembersihan data berbasis LLM (Google AI Studio atau OpenRouter).

Modul ini hanya mengirim ringkasan statistik (bukan data mentah) ke LLM,
lalu memvalidasi saran yang kembali. Modul ini tidak menerapkan saran:
penerapan hanya terjadi saat pengguna menekan tombol "Terapkan" di app.py
(lewat ``History``). Tidak mengimpor streamlit.
"""

from __future__ import annotations

import json
import math
import os
import re
import urllib.error
import urllib.request
from typing import Any

import pandas as pd
from dotenv import load_dotenv

from src.profiler import detect_outliers

SYSTEM_PROMPT = """
Kamu asisten pembersihan data untuk pengguna non-programmer.
Input: JSON ringkasan kualitas per kolom. Kamu TIDAK melihat data mentah.
Arti metrik: n_unique_normalized < n_unique berarti ada penulisan tidak seragam;
pct_numeric_like tinggi pada kolom teks berarti kolom sebenarnya angka.
Aksi yang boleh: impute(strategy: mean|median|mode|drop), drop_duplicates,
handle_outliers(action: remove|cap), standardize_text, convert_type(target: int|float|datetime|str).
Jangan sarankan aksi lain. Jangan sarankan convert_type ke angka jika pct_numeric_like < 90,
sebutkan di alasan bahwa sebagian nilai akan menjadi kosong jika tetap dikonversi.
Urutkan saran: drop_duplicates -> standardize_text -> convert_type -> handle_outliers -> impute.
Untuk drop_duplicates gunakan "kolom": "(semua)" dan "parameter": {}.
Aksi tanpa parameter (drop_duplicates, standardize_text) memakai "parameter": {}.
Maksimal 6 saran. Jika data bersih, kembalikan [].
Jawab HANYA JSON list: [{"kolom": "...", "aksi": "...", "parameter": {...}, "alasan": "<1 kalimat>"}]
"""

MODEL_DEFAULT = {
    "google": "gemini-2.5-flash",
    "openrouter": "google/gemini-2.5-flash",
}
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
TIMEOUT_DETIK = 20
KOLOM_SEMUA = "(semua)"

# aksi -> (nama parameter wajib, nilai yang diizinkan); None = tanpa parameter
ALLOWED: dict[str, tuple[str, frozenset[str]] | None] = {
    "impute": ("strategy", frozenset({"mean", "median", "mode", "drop"})),
    "drop_duplicates": None,
    "handle_outliers": ("action", frozenset({"remove", "cap"})),
    "standardize_text": None,
    "convert_type": ("target", frozenset({"int", "float", "datetime", "str"})),
}

_POLA_ANGKA_ID = re.compile(r"^[+-]?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?$")
_SPASI = re.compile(r"\s+")
_PAGAR_KODE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


class LLMUnavailable(Exception):
    """Fitur saran LLM tidak dapat dipakai (kunci, jaringan, atau respons rusak)."""


# ---------------------------------------------------------------------------
# 1. Ringkasan
# ---------------------------------------------------------------------------


def _kolom_teks(seri: pd.Series) -> bool:
    return (
        pd.api.types.is_object_dtype(seri) or pd.api.types.is_string_dtype(seri)
    ) and not pd.api.types.is_bool_dtype(seri)


def _nilai_terisi(seri: pd.Series) -> pd.Series:
    teks = seri.dropna().astype(str).str.strip()
    return teks[teks != ""]


def _mirip_angka(teks: str) -> bool:
    if _POLA_ANGKA_ID.match(teks):
        return True
    try:
        return math.isfinite(float(teks))
    except ValueError:
        return False


def _n_unique_normalized(seri: pd.Series) -> int | None:
    if not _kolom_teks(seri):
        return None
    normal = _nilai_terisi(seri).str.lower().str.replace(_SPASI, " ", regex=True)
    return int(normal.nunique())


def _pct_numeric_like(seri: pd.Series) -> float | None:
    if not _kolom_teks(seri):
        return None
    terisi = _nilai_terisi(seri)
    if terisi.empty:
        return 0.0
    n_angka = sum(_mirip_angka(v) for v in terisi)
    return round(100.0 * n_angka / len(terisi), 2)


def _ke_json(nilai: Any) -> Any:
    """Mengubah skalar numpy/NaN menjadi tipe yang aman untuk json.dumps."""
    if nilai is None:
        return None
    try:
        if pd.isna(nilai):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(nilai, "item"):
        nilai = nilai.item()
    return nilai


def _n_outliers_iqr(df: pd.DataFrame, col: Any) -> int | None:
    """Jumlah outlier IQR (ambang 1,5) untuk kolom numerik; None bila tidak berlaku."""
    try:
        mask, _, _ = detect_outliers(df, col, method="iqr", threshold=1.5)
    except (ValueError, KeyError, TypeError):
        return None
    return int(mask.sum())


def _cari_kolom(df: pd.DataFrame | None, col: Any) -> pd.Series | None:
    """Mengambil kolom ``df``; nama dicocokkan lewat ``str()`` karena
    ``profile_columns`` mengubah nama kolom angka (mis. 2024 dari Excel) menjadi teks."""
    if df is None:
        return None
    if col in df.columns:
        return df[col]
    cocok = [c for c in df.columns if str(c) == str(col)]
    return df[cocok[0]] if cocok else None


def build_summary(
    df: pd.DataFrame | None,
    profile_df: pd.DataFrame,
    n_duplicates: int,
    n_rows: int | None = None,
) -> dict[str, Any]:
    """Membuat ringkasan kualitas (tanpa isi data) untuk dikirim ke LLM.

    Args:
        df: DataFrame yang sedang dibersihkan (hanya dibaca). Boleh None; metrik
            yang butuh data (``n_unique_normalized``, ``pct_numeric_like``, dan
            ``n_outliers`` bila tidak ada di profil) menjadi None.
        profile_df: kolom ``column`` (atau ``kolom``), ``dtype``, ``pct_missing``,
            ``n_unique``, dan opsional ``n_outliers``.
        n_duplicates: jumlah baris duplikat.
        n_rows: jumlah baris; default ``len(df)``.
    """
    nama_kolom = "column" if "column" in profile_df.columns else "kolom"
    ada_n_outliers = "n_outliers" in profile_df.columns
    kolom: list[dict[str, Any]] = []
    for _, baris in profile_df.iterrows():
        col = baris[nama_kolom]
        seri = _cari_kolom(df, col)
        if ada_n_outliers:
            n_out = _ke_json(baris.get("n_outliers"))
        elif seri is not None:
            n_out = _n_outliers_iqr(df, seri.name)
        else:
            n_out = None
        kolom.append(
            {
                "kolom": str(col),
                "dtype": str(baris["dtype"]),
                "pct_missing": _ke_json(baris.get("pct_missing")),
                "n_unique": _ke_json(baris.get("n_unique")),
                "n_outliers": n_out,
                "n_unique_normalized": (
                    _n_unique_normalized(seri) if seri is not None else None
                ),
                "pct_numeric_like": (
                    _pct_numeric_like(seri) if seri is not None else None
                ),
            }
        )
    if n_rows is None:
        n_rows = len(df) if df is not None else 0
    return {"n_baris": int(n_rows), "n_duplikat": int(n_duplicates), "kolom": kolom}


# ---------------------------------------------------------------------------
# 2. Pemanggilan LLM
# ---------------------------------------------------------------------------


def _model(provider: str) -> str:
    """Nama model dari ``LLM_MODEL``; kosong berarti default provider."""
    return os.getenv("LLM_MODEL", "").strip() or MODEL_DEFAULT[provider]


def _call_google(system: str, user: str, api_key: str) -> str:
    """Google AI Studio lewat SDK resmi ``google-genai``."""
    try:
        from google import genai
        from google.genai import types
    except ImportError as err:
        raise LLMUnavailable(
            "Fitur saran nonaktif: paket google-genai belum terpasang."
        ) from err

    try:
        client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=TIMEOUT_DETIK * 1000),
        )
        respons = client.models.generate_content(
            model=_model("google"),
            contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                temperature=0,
            ),
        )
    except Exception as err:  # jaringan, timeout, kuota, kunci salah
        raise LLMUnavailable(
            "Gagal menghubungi layanan saran AI (periksa koneksi internet atau "
            f"API key): {err}"
        ) from err
    return getattr(respons, "text", None) or ""


def _call_openrouter(system: str, user: str, api_key: str) -> str:
    """OpenRouter (API chat completions kompatibel OpenAI) memakai pustaka standar."""
    body = json.dumps(
        {
            "model": _model("openrouter"),
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        OPENROUTER_URL,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_DETIK) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", "replace")[:200]
        raise LLMUnavailable(
            f"OpenRouter menolak permintaan ({err.code}); periksa API key atau "
            f"nama model: {detail}"
        ) from err
    except (urllib.error.URLError, OSError, ValueError) as err:
        raise LLMUnavailable(
            f"Gagal menghubungi OpenRouter (periksa koneksi internet): {err}"
        ) from err

    try:
        return data["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError) as err:
        raise LLMUnavailable("Format respons OpenRouter tidak dikenali.") from err


_PROVIDER = {"google": _call_google, "openrouter": _call_openrouter}


def _call_llm(system: str, user: str) -> str:
    """Memanggil LLM sesuai ``LLM_PROVIDER`` (google | openrouter) dan mengembalikan teks."""
    api_key = os.getenv("LLM_API_KEY")
    if not api_key:
        raise LLMUnavailable("Fitur saran nonaktif: LLM_API_KEY belum diatur")
    provider = os.getenv("LLM_PROVIDER", "").strip().lower() or "google"
    if provider not in _PROVIDER:
        raise LLMUnavailable(
            f"LLM_PROVIDER '{provider}' tidak dikenal; pilih: google atau openrouter."
        )
    teks = _PROVIDER[provider](system, user, api_key)
    if not teks:
        raise LLMUnavailable("Layanan saran AI tidak mengembalikan jawaban.")
    return teks


def get_suggestions(summary: dict[str, Any]) -> list[dict[str, Any]]:
    """Meminta saran ke LLM berdasarkan ringkasan, lalu memvalidasinya."""
    load_dotenv()
    if not os.getenv("LLM_API_KEY"):
        raise LLMUnavailable("Fitur saran nonaktif: LLM_API_KEY belum diatur")
    raw = _call_llm(SYSTEM_PROMPT, json.dumps(summary, ensure_ascii=False))
    valid_columns = {str(k["kolom"]) for k in summary.get("kolom", [])}
    return validate_suggestions(raw, valid_columns)


# ---------------------------------------------------------------------------
# 3. Validasi
# ---------------------------------------------------------------------------


def _parameter_valid(aksi: str, parameter: Any) -> bool:
    if parameter is None:
        parameter = {}
    if not isinstance(parameter, dict):
        return False
    aturan = ALLOWED[aksi]
    if aturan is None:
        return parameter == {}
    nama, nilai_boleh = aturan
    return set(parameter) == {nama} and parameter[nama] in nilai_boleh


def validate_suggestions(raw: str, valid_columns: set[str]) -> list[dict[str, Any]]:
    """Mem-parse respons LLM dan membuang saran yang tidak bisa dijalankan aplikasi.

    Raises:
        LLMUnavailable: jika respons bukan JSON list.
    """
    teks = _PAGAR_KODE.sub("", (raw or "").strip())
    try:
        data = json.loads(teks)
    except (json.JSONDecodeError, TypeError) as err:
        raise LLMUnavailable("Jawaban layanan saran AI bukan JSON yang valid.") from err
    if not isinstance(data, list):
        raise LLMUnavailable("Jawaban layanan saran AI harus berupa JSON list.")

    hasil: list[dict[str, Any]] = []
    for saran in data:
        if not isinstance(saran, dict):
            continue
        aksi = saran.get("aksi")
        kolom = saran.get("kolom")
        if not isinstance(aksi, str) or aksi not in ALLOWED:
            continue
        if aksi == "drop_duplicates" and kolom in (None, ""):
            kolom = KOLOM_SEMUA  # LLM kadang memakai null untuk "seluruh kolom"
        kolom_ok = isinstance(kolom, str) and (
            kolom in valid_columns
            or (aksi == "drop_duplicates" and kolom == KOLOM_SEMUA)
        )
        if not kolom_ok:
            continue
        if not _parameter_valid(aksi, saran.get("parameter")):
            continue
        # Normalisasi agar app.py selalu menerima kolom str & parameter dict.
        hasil.append({**saran, "kolom": kolom, "parameter": saran.get("parameter") or {}})
    return hasil


# ---------------------------------------------------------------------------
# 4. Kontrak untuk app.py (slot "Minta Rekomendasi Pembersihan AI")
# ---------------------------------------------------------------------------

_LABEL_PARAMETER: dict[str, tuple[str, dict[str, str]]] = {
    "impute": (
        "Strategi",
        {
            "mean": "Rata-rata (Mean)",
            "median": "Nilai Tengah (Median)",
            "mode": "Nilai Terbanyak (Mode)",
            "drop": "Hapus Baris Kosong (Drop)",
        },
    ),
    "handle_outliers": (
        "Aksi",
        {"cap": "Potong ke Batas (Cap)", "remove": "Hapus Baris Outlier (Remove)"},
    ),
    "convert_type": (
        "Tipe tujuan",
        {
            "int": "Bilangan Bulat (Int)",
            "float": "Bilangan Desimal (Float)",
            "datetime": "Tanggal & Waktu (Datetime)",
            "str": "Teks (String)",
        },
    ),
}


def _teks_rekomendasi(aksi: str, parameter: dict[str, Any] | None) -> str:
    """Mengubah ``parameter`` saran menjadi teks ramah pengguna untuk kartu UI."""
    if aksi == "drop_duplicates":
        return "Seluruh kolom"
    if aksi == "standardize_text":
        return "Huruf kecil & rapikan spasi"
    judul, label = _LABEL_PARAMETER[aksi]
    nilai = next(iter((parameter or {}).values()), "")
    return f"{judul}: {label.get(nilai, nilai)}"


def suggest_cleaning(
    profile_df: pd.DataFrame,
    *,
    n_rows: int,
    n_duplicates: int,
    inf_counts: dict[str, int] | None = None,
    df: pd.DataFrame | None = None,
) -> dict[str, Any]:
    """Kontrak yang dipanggil ``app.py``: saran pembersihan dari LLM.

    Hanya ringkasan angka yang dikirim ke LLM; ``df`` dipakai lokal untuk
    menghitung metrik ringkasan. ``inf_counts`` diterima demi kompatibilitas
    (±inf sudah terhitung di ``n_outliers`` lewat ``detect_outliers``).

    Returns:
        ``{"source": "llm", "summary", "suggestions", "notice"}``; setiap saran
        berisi ``kolom``, ``aksi``, ``parameter``, ``rekomendasi``, ``alasan``.

    Raises:
        LLMUnavailable: API key belum diatur, gagal terhubung, atau respons rusak.
            ``app.py`` menangkapnya dan memakai fallback lokal.
    """
    del inf_counts  # sudah tercakup di n_outliers
    summary = build_summary(df, profile_df, n_duplicates, n_rows=n_rows)
    saran = get_suggestions(summary)
    for item in saran:
        item["rekomendasi"] = _teks_rekomendasi(item["aksi"], item.get("parameter"))

    if saran:
        ringkasan = (
            f"Kora AI menyarankan {len(saran)} langkah berdasarkan ringkasan "
            f"{n_rows:,} baris × {len(profile_df):,} kolom. "
            "Tinjau dulu, lalu tekan Terapkan pada saran yang dipilih."
        )
    else:
        ringkasan = "Kora AI tidak menemukan masalah yang perlu dibersihkan."
    return {"source": "llm", "summary": ringkasan, "suggestions": saran, "notice": None}
