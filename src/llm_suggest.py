"""Saran pembersihan data berbasis LLM (Google AI Studio atau OpenRouter).

Modul ini hanya mengirim ringkasan statistik (bukan data mentah) ke LLM,
lalu memvalidasi saran yang kembali. Modul ini tidak menerapkan saran:
penerapan hanya terjadi saat pengguna menekan tombol "Terapkan" di app.py
(lewat ``History``). Tidak mengimpor streamlit.
"""

from __future__ import annotations

import json
import logging
import math
import os
import re
import urllib.error
import urllib.request
from typing import Any

import pandas as pd
from dotenv import load_dotenv

from src.profiler import detect_outliers

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
Kamu asisten pembersihan data untuk pengguna non-programmer.
Input: JSON ringkasan kualitas per kolom. Kamu TIDAK melihat data mentah.
Arti metrik: n_unique_normalized < n_unique berarti ada penulisan tidak seragam;
pct_numeric_like tinggi pada kolom teks berarti kolom sebenarnya angka;
pct_dirty_whitespace = persen nilai dengan spasi tepi/ganda; case_inconsistent = gaya huruf campur;
pct_date_like = persen nilai yang terbaca sebagai tanggal; unique_ratio = n_unique / nilai terisi;
kolom_identitas true = nama kolom menunjukkan identitas/nama (mis. nama_pelanggan, id_transaksi).
Aksi yang boleh: impute(strategy: mean|median|mode|drop), drop_duplicates,
handle_outliers(action: remove|cap), standardize_text, convert_type(target: int|float|datetime|str).
Jangan sarankan aksi lain. Jangan sarankan convert_type ke angka jika pct_numeric_like < 90,
sebutkan di alasan bahwa sebagian nilai akan menjadi kosong jika tetap dikonversi.
Sarankan standardize_text bila n_unique_normalized < n_unique ATAU pct_dirty_whitespace > 0
ATAU case_inconsistent true.
Jangan sarankan impute(mode) untuk kolom tanggal (dtype datetime atau pct_date_like >= 80) atau
kolom identitas/nama (unique_ratio >= 0.8 atau kolom_identitas true). Untuk kolom seperti itu dengan pct_missing <= 5,
sarankan impute(drop) atau tidak usah disarankan.
Jangan sarankan handle_outliers bila n_outliers > 10% dari n_baris; anggap itu variasi yang sah.
Jangan memaksakan jumlah saran: berikan hanya yang benar-benar perlu (boleh 1-3 atau []), maksimal 6.
Urutkan saran: drop_duplicates -> standardize_text -> convert_type -> handle_outliers -> impute.
Untuk drop_duplicates gunakan "kolom": "(semua)" dan "parameter": {}.
Aksi tanpa parameter (drop_duplicates, standardize_text) memakai "parameter": {}.
Jika data bersih, kembalikan [].
Jawab HANYA JSON list: [{"kolom": "...", "aksi": "...", "parameter": {...}, "alasan": "<1 kalimat>"}]
"""

# Ambang aturan domain; dipakai di SYSTEM_PROMPT dan penjagaan kode (_terapkan_aturan_domain).
AMBANG_PCT_TANGGAL = 80.0
AMBANG_RASIO_UNIK = 0.8
AMBANG_PORSI_OUTLIER = 0.10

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


def _nilai_terisi_mentah(seri: pd.Series) -> pd.Series:
    """Nilai terisi apa adanya (spasi tidak dibuang); nilai kosong/hanya spasi diabaikan."""
    teks = seri.dropna().astype(str)
    return teks[teks.str.strip() != ""]


def _pct_dirty_whitespace(seri: pd.Series) -> float | None:
    """Persen nilai terisi yang berubah setelah spasi tepi dibuang & spasi ganda dirapikan."""
    if not _kolom_teks(seri):
        return None
    terisi = _nilai_terisi_mentah(seri)
    if terisi.empty:
        return 0.0
    rapi = terisi.str.strip().str.replace(_SPASI, " ", regex=True)
    return round(100.0 * float((rapi != terisi).mean()), 2)


def _gaya_huruf(teks: str) -> str | None:
    """'kecil' | 'besar' | 'judul'; None bila huruf < 2 atau gayanya campuran (mis. 'iPhone')."""
    if sum(c.isalpha() for c in teks) < 2:
        return None
    if teks.islower():
        return "kecil"
    if teks.isupper():
        return "besar"
    if teks == teks.title():
        return "judul"
    return None


def _case_inconsistent(seri: pd.Series) -> bool | None:
    """True bila nilai terisi memakai lebih dari satu gaya huruf."""
    if not _kolom_teks(seri):
        return None
    gaya = {_gaya_huruf(v) for v in _nilai_terisi(seri).unique()}
    gaya.discard(None)
    return len(gaya) > 1


_MAKS_SAMPEL_TANGGAL = 2000


def _pct_date_like(seri: pd.Series) -> float | None:
    """Persen nilai terisi yang dapat dibaca sebagai tanggal (format campur, hari di depan).

    ``format="mixed"`` wajib: tanpa itu pandas menebak format dari nilai pertama
    sehingga kolom bertanggal campur (``2026-08-06``, ``02/07/2026``, ``7 Mar 2026``)
    hanya terbaca sebagian. Nilai mirip angka (``"12"``) tidak dihitung sebagai tanggal.
    Kolom sangat besar diperiksa lewat sampel deterministik agar tetap cepat.
    """
    if not _kolom_teks(seri):
        return None
    terisi = _nilai_terisi(seri)
    if terisi.empty:
        return 0.0
    if terisi.nunique() > _MAKS_SAMPEL_TANGGAL:
        terisi = terisi.sample(_MAKS_SAMPEL_TANGGAL, random_state=0)
    unik = pd.Series(terisi.unique())
    bukan_angka = ~unik.map(_mirip_angka).astype(bool)
    terbaca = pd.to_datetime(
        unik.where(bukan_angka), errors="coerce", dayfirst=True, format="mixed"
    ).notna()
    peta = dict(zip(unik, terbaca))
    return round(100.0 * float(terisi.map(peta).mean()), 2)


def _unique_ratio(seri: pd.Series) -> float | None:
    """Jumlah nilai unik dibagi jumlah nilai terisi (1,0 = setiap baris berbeda)."""
    if not _kolom_teks(seri):
        return None
    terisi = _nilai_terisi_mentah(seri)
    if terisi.empty:
        return None
    return round(terisi.nunique() / len(terisi), 2)


# Kata pada NAMA kolom yang menandai identitas/nama orang. Nilai pada kolom seperti
# nama_pelanggan berulang (unique_ratio rendah), jadi rasio unik saja tidak cukup.
_KATA_IDENTITAS = frozenset(
    {
        "id", "nama", "name", "pelanggan", "customer", "pembeli", "pengguna", "user",
        "email", "telepon", "telp", "hp", "phone", "alamat", "address", "nik", "nim", "nip",
    }
)
_PEMISAH_NAMA_KOLOM = re.compile(r"[^0-9a-z]+")


def _kolom_identitas(nama_kolom: Any) -> bool:
    """True bila nama kolom memuat kata identitas utuh (``nama_pelanggan``, ``id_transaksi``).

    Dicocokkan per kata agar ``provinsi`` atau ``kategori`` tidak ikut terdeteksi.
    """
    kata = _PEMISAH_NAMA_KOLOM.split(str(nama_kolom).lower())
    return any(k in _KATA_IDENTITAS for k in kata)


_METRIK_TEKS = {
    "n_unique_normalized": _n_unique_normalized,
    "pct_numeric_like": _pct_numeric_like,
    "pct_dirty_whitespace": _pct_dirty_whitespace,
    "case_inconsistent": _case_inconsistent,
    "pct_date_like": _pct_date_like,
    "unique_ratio": _unique_ratio,
}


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
            yang butuh data (metrik teks ``n_unique_normalized``,
            ``pct_numeric_like``, ``pct_dirty_whitespace``, ``case_inconsistent``,
            ``pct_date_like``, ``unique_ratio``, serta ``n_outliers`` bila tidak
            ada di profil) menjadi None. Metrik teks juga None untuk kolom non-teks.
            Ringkasan hanya berisi angka/boolean, tidak pernah isi sel.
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
        info: dict[str, Any] = {
            "kolom": str(col),
            "dtype": str(baris["dtype"]),
            "pct_missing": _ke_json(baris.get("pct_missing")),
            "n_unique": _ke_json(baris.get("n_unique")),
            "n_outliers": n_out,
            "kolom_identitas": _kolom_identitas(col),
        }
        for nama, hitung in _METRIK_TEKS.items():
            info[nama] = hitung(seri) if seri is not None else None
        kolom.append(info)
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


def _provider() -> str:
    """Nama provider dari ``LLM_PROVIDER``; kosong berarti ``google``."""
    return os.getenv("LLM_PROVIDER", "").strip().lower() or "google"


def model_aktif() -> str | None:
    """Label ``provider / model`` yang dipakai saat ini, untuk ditampilkan di UI.

    None bila provider tidak dikenal. Tidak memuat API key.
    """
    provider = _provider()
    if provider not in _PROVIDER:
        return None
    return f"{provider} / {_model(provider)}"


def _call_llm(system: str, user: str) -> str:
    """Memanggil LLM sesuai ``LLM_PROVIDER`` (google | openrouter) dan mengembalikan teks."""
    api_key = os.getenv("LLM_API_KEY")
    if not api_key:
        raise LLMUnavailable("Fitur saran nonaktif: LLM_API_KEY belum diatur")
    provider = _provider()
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
    return _terapkan_aturan_domain(validate_suggestions(raw, valid_columns), summary)


def _alasan_langgar_domain(
    saran: dict[str, Any], info: dict[str, Any] | None, n_baris: int
) -> str | None:
    """Alasan saran melanggar aturan domain, atau None bila boleh dipertahankan.

    Metrik yang tidak ada (None) tidak pernah membuat saran dibuang.
    """
    if info is None:
        return None
    aksi, parameter = saran["aksi"], saran["parameter"]
    if aksi == "impute" and parameter.get("strategy") == "mode":
        pct_tanggal = info.get("pct_date_like")
        if "datetime" in str(info.get("dtype", "")).lower() or (
            pct_tanggal is not None and pct_tanggal >= AMBANG_PCT_TANGGAL
        ):
            return "impute(mode) pada kolom tanggal"
        rasio = info.get("unique_ratio")
        if rasio is not None and rasio >= AMBANG_RASIO_UNIK:
            return f"impute(mode) pada kolom identitas (unique_ratio={rasio})"
        if info.get("kolom_identitas") is True:
            return "impute(mode) pada kolom identitas/nama (dari nama kolom)"
    if aksi == "handle_outliers":
        n_out = info.get("n_outliers")
        if n_out is not None and n_baris > 0 and n_out > AMBANG_PORSI_OUTLIER * n_baris:
            return (
                f"handle_outliers saat outlier {n_out} dari {n_baris} baris "
                f"(> {AMBANG_PORSI_OUTLIER:.0%}), dianggap variasi sah"
            )
    return None


def _terapkan_aturan_domain(
    saran: list[dict[str, Any]], summary: dict[str, Any]
) -> list[dict[str, Any]]:
    """Membuang saran yang melanggar aturan domain walau lolos validasi format.

    Aturan prompt saja tidak cukup karena LLM bisa mengabaikannya; penjagaan ini
    memakai angka dari ``summary`` yang sama dengan yang dikirim ke LLM.
    """
    per_kolom = {str(k.get("kolom")): k for k in summary.get("kolom", [])}
    n_baris = int(summary.get("n_baris") or 0)
    hasil: list[dict[str, Any]] = []
    for item in saran:
        alasan = _alasan_langgar_domain(item, per_kolom.get(item["kolom"]), n_baris)
        if alasan:
            logger.info("Saran AI dibuang untuk kolom '%s': %s", item["kolom"], alasan)
            continue
        hasil.append(item)
    return hasil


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
        ``{"source": "llm", "summary", "suggestions", "notice", "model"}``; setiap
        saran berisi ``kolom``, ``aksi``, ``parameter``, ``rekomendasi``, ``alasan``.
        ``model`` berisi label ``provider / model`` (lihat ``model_aktif``).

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
    return {
        "source": "llm",
        "summary": ringkasan,
        "suggestions": saran,
        "notice": None,
        "model": model_aktif(),
    }
