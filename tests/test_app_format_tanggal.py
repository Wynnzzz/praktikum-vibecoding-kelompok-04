"""AppTest panel "Format Tanggal Tidak Seragam" di Bagian 2 app.py (Issue #24)."""

from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

APP_FILE = str(Path(__file__).resolve().parent.parent / "app.py")


def _jalankan(df: pd.DataFrame) -> AppTest:
    at = AppTest.from_file(APP_FILE, default_timeout=30).run()
    at.session_state["df_original"] = df.copy()
    at.session_state["df_current"] = df.copy()
    return at.run()


def test_panel_format_tanggal_tampil_untuk_format_campuran():
    df = pd.DataFrame(
        {"tanggal": ["2026-08-06", "06/08/2026", "6 Agu 2026", "07.08.2026"], "n": [1, 2, 3, 4]}
    )
    at = _jalankan(df)
    assert not at.exception
    assert any("Format Tanggal Tidak Seragam" in e.label for e in at.expander)
    assert any("`tanggal` (4 format)" in w.value for w in at.warning)


def test_panel_format_tanggal_tidak_tampil_bila_seragam():
    df = pd.DataFrame({"tanggal": ["2026-08-06", "2026-08-07"], "n": [1, 2]})
    at = _jalankan(df)
    assert not at.exception
    assert not any("Format Tanggal Tidak Seragam" in e.label for e in at.expander)
