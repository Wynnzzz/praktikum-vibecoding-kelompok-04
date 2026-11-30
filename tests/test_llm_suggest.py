import json

import pandas as pd
import pytest

from src import llm_suggest
from src.llm_suggest import (
    LLMUnavailable,
    build_summary,
    get_suggestions,
    validate_suggestions,
)

KOLOM = {"kota", "harga", "jumlah"}


def _profil(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "column": list(df.columns),
            "dtype": [str(t) for t in df.dtypes],
            "pct_missing": [float(df[c].isna().mean() * 100) for c in df.columns],
            "n_unique": [int(df[c].nunique()) for c in df.columns],
            "n_outliers": [None] * len(df.columns),
        }
    )


@pytest.fixture
def df_contoh() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "kota": ["JAKARTA", "jakarta ", "Bandung", "bandung", None],
            "jumlah": ["1.234,5", "10", "abc", "2,5", ""],
            "harga": [1.0, 2.0, 3.0, 4.0, 100.0],
        }
    )


# --- build_summary ----------------------------------------------------------


def test_build_summary_struktur(df_contoh):
    hasil = build_summary(df_contoh, _profil(df_contoh), 2)
    assert hasil["n_baris"] == 5
    assert hasil["n_duplikat"] == 2
    assert [k["kolom"] for k in hasil["kolom"]] == ["kota", "jumlah", "harga"]
    json.dumps(hasil)  # harus bisa diserialisasi


def test_build_summary_jakarta_dihitung_satu_nilai(df_contoh):
    kota = build_summary(df_contoh, _profil(df_contoh), 0)["kolom"][0]
    assert kota["n_unique"] == 4
    assert kota["n_unique_normalized"] == 2  # jakarta, bandung


def test_build_summary_spasi_ganda_dirapikan():
    df = pd.DataFrame({"kota": ["jakarta  selatan", "Jakarta Selatan"]})
    kota = build_summary(df, _profil(df), 0)["kolom"][0]
    assert kota["n_unique_normalized"] == 1


def test_build_summary_format_indonesia_numeric_like(df_contoh):
    jumlah = build_summary(df_contoh, _profil(df_contoh), 0)["kolom"][1]
    # "" diabaikan; 3 dari 4 nilai terisi mirip angka ("abc" tidak)
    assert jumlah["pct_numeric_like"] == 75.0


def test_build_summary_kolom_numerik_metrik_none(df_contoh):
    harga = build_summary(df_contoh, _profil(df_contoh), 0)["kolom"][2]
    assert harga["n_unique_normalized"] is None
    assert harga["pct_numeric_like"] is None


def test_build_summary_tidak_mengubah_input(df_contoh):
    salinan = df_contoh.copy()
    build_summary(df_contoh, _profil(df_contoh), 0)
    pd.testing.assert_frame_equal(df_contoh, salinan)


# --- validate_suggestions ---------------------------------------------------


def _raw(*saran: dict) -> str:
    return json.dumps(list(saran))


def test_validate_saran_valid_lolos_apa_adanya():
    saran = [
        {"kolom": "(semua)", "aksi": "drop_duplicates", "parameter": {}, "alasan": "a"},
        {"kolom": "kota", "aksi": "standardize_text", "parameter": {}, "alasan": "b"},
        {"kolom": "jumlah", "aksi": "convert_type", "parameter": {"target": "float"}, "alasan": "c"},
        {"kolom": "harga", "aksi": "handle_outliers", "parameter": {"action": "cap"}, "alasan": "d"},
        {"kolom": "harga", "aksi": "impute", "parameter": {"strategy": "median"}, "alasan": "e"},
    ]
    assert validate_suggestions(json.dumps(saran), KOLOM) == saran


def test_validate_aksi_asing_dibuang():
    hasil = validate_suggestions(
        _raw({"kolom": "harga", "aksi": "normalize", "parameter": {}, "alasan": "x"}), KOLOM
    )
    assert hasil == []


def test_validate_kolom_asing_dibuang():
    hasil = validate_suggestions(
        _raw(
            {"kolom": "alamat", "aksi": "standardize_text", "parameter": {}, "alasan": "x"},
            {"kolom": "(semua)", "aksi": "standardize_text", "parameter": {}, "alasan": "x"},
        ),
        KOLOM,
    )
    assert hasil == []


@pytest.mark.parametrize(
    "aksi, parameter",
    [
        ("impute", {"strategy": "rata-rata"}),
        ("impute", {}),
        ("handle_outliers", {"action": "delete"}),
        ("handle_outliers", {"action": "cap", "lower": 0, "upper": 10}),
        ("convert_type", {"target": "bool"}),
        ("standardize_text", {"lower": True}),
        ("drop_duplicates", {"subset": ["kota"]}),
        ("impute", "median"),
    ],
)
def test_validate_parameter_salah_dibuang(aksi, parameter):
    kolom = "(semua)" if aksi == "drop_duplicates" else "harga"
    hasil = validate_suggestions(
        _raw({"kolom": kolom, "aksi": aksi, "parameter": parameter, "alasan": "x"}), KOLOM
    )
    assert hasil == []


def test_validate_json_rusak_raise():
    with pytest.raises(LLMUnavailable):
        validate_suggestions('[{"kolom": "harga", ', KOLOM)


def test_validate_bukan_list_raise():
    with pytest.raises(LLMUnavailable):
        validate_suggestions('{"kolom": "harga"}', KOLOM)


def test_validate_pagar_kode_markdown_diterima():
    raw = '```json\n[{"kolom": "kota", "aksi": "standardize_text", "parameter": {}, "alasan": "x"}]\n```'
    assert len(validate_suggestions(raw, KOLOM)) == 1


def test_validate_list_kosong():
    assert validate_suggestions("[]", KOLOM) == []


# --- get_suggestions --------------------------------------------------------


def test_get_suggestions_tanpa_api_key_raise(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setattr(llm_suggest, "load_dotenv", lambda *a, **k: False)

    def _jangan_dipanggil(system, user):
        raise AssertionError("_call_llm tidak boleh dipanggil tanpa API key")

    monkeypatch.setattr(llm_suggest, "_call_llm", _jangan_dipanggil)
    with pytest.raises(LLMUnavailable, match="LLM_API_KEY belum diatur"):
        get_suggestions({"n_baris": 1, "n_duplikat": 0, "kolom": []})


def test_get_suggestions_dengan_mock(monkeypatch, df_contoh):
    monkeypatch.setenv("LLM_API_KEY", "kunci-uji")
    monkeypatch.setattr(llm_suggest, "load_dotenv", lambda *a, **k: False)
    terkirim = {}

    def _palsu(system, user):
        terkirim["system"], terkirim["user"] = system, user
        return _raw(
            {"kolom": "kota", "aksi": "standardize_text", "parameter": {}, "alasan": "ok"},
            {"kolom": "alamat", "aksi": "impute", "parameter": {"strategy": "mode"}, "alasan": "x"},
        )

    monkeypatch.setattr(llm_suggest, "_call_llm", _palsu)
    summary = build_summary(df_contoh, _profil(df_contoh), 0)
    hasil = get_suggestions(summary)

    assert terkirim["system"] == llm_suggest.SYSTEM_PROMPT
    assert json.loads(terkirim["user"]) == summary
    assert [s["kolom"] for s in hasil] == ["kota"]  # kolom asing dibuang


def test_get_suggestions_error_jaringan_jadi_llm_unavailable(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "kunci-uji")
    monkeypatch.setattr(llm_suggest, "load_dotenv", lambda *a, **k: False)

    def _gagal(system, user):
        raise LLMUnavailable("Gagal menghubungi layanan saran AI")

    monkeypatch.setattr(llm_suggest, "_call_llm", _gagal)
    with pytest.raises(LLMUnavailable, match="Gagal menghubungi"):
        get_suggestions({"n_baris": 0, "n_duplikat": 0, "kolom": []})


def test_modul_tidak_mengimpor_streamlit():
    import inspect

    assert "import streamlit" not in inspect.getsource(llm_suggest)


# --- suggest_cleaning (kontrak app.py) --------------------------------------


def _profil_app(df: pd.DataFrame) -> pd.DataFrame:
    """Meniru keluaran profile_columns: kolom 'kolom', tanpa n_outliers."""
    from src.profiler import profile_columns

    return profile_columns(df)


def _mock_llm(monkeypatch, *saran: dict) -> dict:
    monkeypatch.setenv("LLM_API_KEY", "kunci-uji")
    monkeypatch.setattr(llm_suggest, "load_dotenv", lambda *a, **k: False)
    terkirim: dict = {}

    def _palsu(system, user):
        terkirim["user"] = json.loads(user)
        return _raw(*saran)

    monkeypatch.setattr(llm_suggest, "_call_llm", _palsu)
    return terkirim


def test_suggest_cleaning_format_kontrak(monkeypatch, df_contoh):
    _mock_llm(
        monkeypatch,
        {"kolom": "(semua)", "aksi": "drop_duplicates", "parameter": {}, "alasan": "a"},
        {"kolom": "harga", "aksi": "impute", "parameter": {"strategy": "median"}, "alasan": "b"},
        {"kolom": "harga", "aksi": "handle_outliers", "parameter": {"action": "cap"}, "alasan": "c"},
        {"kolom": "jumlah", "aksi": "convert_type", "parameter": {"target": "float"}, "alasan": "d"},
        {"kolom": "kota", "aksi": "standardize_text", "parameter": {}, "alasan": "e"},
    )
    hasil = llm_suggest.suggest_cleaning(
        _profil_app(df_contoh), n_rows=5, n_duplicates=0, inf_counts={}, df=df_contoh
    )
    assert hasil["source"] == "llm"
    assert hasil["summary"]
    assert hasil["notice"] is None
    assert [s["rekomendasi"] for s in hasil["suggestions"]] == [
        "Seluruh kolom",
        "Strategi: Nilai Tengah (Median)",
        "Aksi: Potong ke Batas (Cap)",
        "Tipe tujuan: Bilangan Desimal (Float)",
        "Huruf kecil & rapikan spasi",
    ]
    assert hasil["suggestions"][1]["parameter"] == {"strategy": "median"}


def test_suggest_cleaning_menghitung_metrik_dari_df(monkeypatch, df_contoh):
    terkirim = _mock_llm(monkeypatch)
    llm_suggest.suggest_cleaning(
        _profil_app(df_contoh), n_rows=5, n_duplicates=1, df=df_contoh
    )
    ringkasan = terkirim["user"]
    assert ringkasan["n_baris"] == 5 and ringkasan["n_duplikat"] == 1
    per_kolom = {k["kolom"]: k for k in ringkasan["kolom"]}
    assert per_kolom["kota"]["n_unique_normalized"] == 2
    assert per_kolom["jumlah"]["pct_numeric_like"] == 75.0
    assert per_kolom["harga"]["n_outliers"] == 1  # 100 di luar batas IQR


def test_suggest_cleaning_tanpa_df_tetap_jalan(monkeypatch, df_contoh):
    terkirim = _mock_llm(monkeypatch)
    hasil = llm_suggest.suggest_cleaning(_profil_app(df_contoh), n_rows=5, n_duplicates=0)
    assert hasil["suggestions"] == []
    assert hasil["summary"]  # tidak kosong agar app tidak jatuh ke fallback
    kota = next(k for k in terkirim["user"]["kolom"] if k["kolom"] == "kota")
    assert kota["n_unique_normalized"] is None and kota["n_outliers"] is None


def test_suggest_cleaning_tidak_mengirim_isi_data(monkeypatch, df_contoh):
    terkirim = _mock_llm(monkeypatch)
    llm_suggest.suggest_cleaning(
        _profil_app(df_contoh), n_rows=5, n_duplicates=0, df=df_contoh
    )
    teks = json.dumps(terkirim["user"])
    for nilai in ("JAKARTA", "Bandung", "1.234,5", "abc"):
        assert nilai not in teks


def test_suggest_cleaning_tanpa_api_key_raise(monkeypatch, df_contoh):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setattr(llm_suggest, "load_dotenv", lambda *a, **k: False)
    with pytest.raises(LLMUnavailable):
        llm_suggest.suggest_cleaning(_profil_app(df_contoh), n_rows=5, n_duplicates=0)


# --- route provider (google | openrouter) -----------------------------------


class _ResponPalsu:
    def __init__(self, data: dict):
        self._isi = json.dumps(data).encode("utf-8")

    def read(self):
        return self._isi

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _set_env(monkeypatch, provider: str | None, model: str | None = None):
    monkeypatch.setenv("LLM_API_KEY", "kunci-uji")
    if provider is None:
        monkeypatch.delenv("LLM_PROVIDER", raising=False)
    else:
        monkeypatch.setenv("LLM_PROVIDER", provider)
    if model is None:
        monkeypatch.delenv("LLM_MODEL", raising=False)
    else:
        monkeypatch.setenv("LLM_MODEL", model)


def test_call_llm_default_ke_google(monkeypatch):
    _set_env(monkeypatch, None)
    dipanggil = {}

    def _google(system, user, api_key):
        dipanggil["key"] = api_key
        return "[]"

    monkeypatch.setitem(llm_suggest._PROVIDER, "google", _google)
    assert llm_suggest._call_llm("s", "u") == "[]"
    assert dipanggil["key"] == "kunci-uji"


def test_call_llm_openrouter_mengirim_request_benar(monkeypatch):
    _set_env(monkeypatch, "OpenRouter", model="")  # model kosong -> default
    terkirim = {}

    def _urlopen(req, timeout):
        terkirim["url"] = req.full_url
        terkirim["auth"] = req.get_header("Authorization")
        terkirim["body"] = json.loads(req.data)
        terkirim["timeout"] = timeout
        return _ResponPalsu({"choices": [{"message": {"content": "[]"}}]})

    monkeypatch.setattr(llm_suggest.urllib.request, "urlopen", _urlopen)
    assert llm_suggest._call_llm("SISTEM", "RINGKASAN") == "[]"
    assert terkirim["url"] == llm_suggest.OPENROUTER_URL
    assert terkirim["auth"] == "Bearer kunci-uji"
    assert terkirim["timeout"] == llm_suggest.TIMEOUT_DETIK
    assert terkirim["body"]["model"] == llm_suggest.MODEL_DEFAULT["openrouter"]
    assert terkirim["body"]["messages"] == [
        {"role": "system", "content": "SISTEM"},
        {"role": "user", "content": "RINGKASAN"},
    ]


def test_call_llm_openrouter_memakai_llm_model(monkeypatch):
    _set_env(monkeypatch, "openrouter", model="meta-llama/llama-3.3-70b-instruct:free")
    terkirim = {}

    def _urlopen(req, timeout):
        terkirim["model"] = json.loads(req.data)["model"]
        return _ResponPalsu({"choices": [{"message": {"content": "[]"}}]})

    monkeypatch.setattr(llm_suggest.urllib.request, "urlopen", _urlopen)
    llm_suggest._call_llm("s", "u")
    assert terkirim["model"] == "meta-llama/llama-3.3-70b-instruct:free"


def test_call_llm_openrouter_http_error_jadi_llm_unavailable(monkeypatch):
    import io
    import urllib.error

    _set_env(monkeypatch, "openrouter")

    def _urlopen(req, timeout):
        raise urllib.error.HTTPError(
            req.full_url, 401, "Unauthorized", {}, io.BytesIO(b'{"error":"bad key"}')
        )

    monkeypatch.setattr(llm_suggest.urllib.request, "urlopen", _urlopen)
    with pytest.raises(LLMUnavailable, match="401"):
        llm_suggest._call_llm("s", "u")


def test_call_llm_openrouter_respons_aneh_jadi_llm_unavailable(monkeypatch):
    _set_env(monkeypatch, "openrouter")
    monkeypatch.setattr(
        llm_suggest.urllib.request,
        "urlopen",
        lambda req, timeout: _ResponPalsu({"error": {"message": "model not found"}}),
    )
    with pytest.raises(LLMUnavailable, match="tidak dikenali"):
        llm_suggest._call_llm("s", "u")


def test_call_llm_provider_tidak_dikenal(monkeypatch):
    _set_env(monkeypatch, "openai")
    with pytest.raises(LLMUnavailable, match="tidak dikenal"):
        llm_suggest._call_llm("s", "u")


def test_call_llm_jawaban_kosong(monkeypatch):
    _set_env(monkeypatch, "openrouter")
    monkeypatch.setattr(
        llm_suggest.urllib.request,
        "urlopen",
        lambda req, timeout: _ResponPalsu({"choices": [{"message": {"content": None}}]}),
    )
    with pytest.raises(LLMUnavailable, match="tidak mengembalikan jawaban"):
        llm_suggest._call_llm("s", "u")


# --- regresi review PR #56 ---------------------------------------------------


def test_validate_drop_duplicates_kolom_null_dinormalkan():
    hasil = validate_suggestions(
        _raw(
            {"kolom": None, "aksi": "drop_duplicates", "parameter": {}, "alasan": "a"},
            {"kolom": "", "aksi": "drop_duplicates", "parameter": {}, "alasan": "b"},
        ),
        KOLOM,
    )
    assert [s["kolom"] for s in hasil] == ["(semua)", "(semua)"]


def test_validate_kolom_null_untuk_aksi_lain_tetap_dibuang():
    hasil = validate_suggestions(
        _raw({"kolom": None, "aksi": "standardize_text", "parameter": {}, "alasan": "a"}),
        KOLOM,
    )
    assert hasil == []


def test_validate_parameter_null_dinormalkan_jadi_dict_kosong():
    hasil = validate_suggestions(
        _raw(
            {"kolom": "kota", "aksi": "standardize_text", "parameter": None, "alasan": "a"},
            {"kolom": "(semua)", "aksi": "drop_duplicates", "alasan": "b"},
        ),
        KOLOM,
    )
    assert [s["parameter"] for s in hasil] == [{}, {}]


def test_system_prompt_menyebut_kolom_semua():
    assert '"(semua)"' in llm_suggest.SYSTEM_PROMPT


def test_build_summary_kolom_bernama_angka():
    from src.profiler import profile_columns

    df = pd.DataFrame({2024: [1.0, 2.0, 3.0, 100.0], 2025: ["A", "a ", "b", "B"]})
    hasil = build_summary(df, profile_columns(df), 0)
    per_kolom = {k["kolom"]: k for k in hasil["kolom"]}
    assert per_kolom["2024"]["n_outliers"] == 1
    assert per_kolom["2025"]["n_unique_normalized"] == 2
    assert per_kolom["2025"]["pct_numeric_like"] == 0.0
