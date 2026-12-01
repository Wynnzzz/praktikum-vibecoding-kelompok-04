"""Generator dataset kotor bergaya Indonesia hingga 50.000 baris (Issue #15 / AC1).

Menghasilkan file CSV deterministik (menggunakan ``numpy.random.default_rng``
dengan seed tetap) berskema 11 kolom yang sama dengan ``dirty_sales_id.csv``:
pemisah titik koma (``;``), pemisah desimal koma (``,``), encoding UTF-8,
serta kekotoran terukur (nilai kosong, baris duplikat persis, outlier IQR pada
``jumlah``, teks spasi/kapital tidak seragam, kolom bertipe campuran, dan
4 format tanggal campuran).

Contoh penggunaan:
    python scripts/generate_dirty_data.py --rows 50000 --seed 42 --out data/sample/dirty_sales_50k.csv
"""

from __future__ import annotations

import argparse
import time
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

KOLOM_SKEMA: list[str] = [
    "id_transaksi",
    "tanggal",
    "nama_pelanggan",
    "kota",
    "produk",
    "kategori",
    "jumlah",
    "harga_satuan",
    "diskon_persen",
    "total_bayar",
    "catatan",
]

_NAMA_POOL = np.array(
    [
        "  Budi  Santoso ",
        "Budi Santoso",
        "ANI WIJAYA",
        "Ani Wijaya",
        "citra   lestari",
        "Dedi Pratama",
        " eka  putri",
        "Fajar Nugroho ",
        "GITA  PERMATASARI",
        "hendra kusuma",
        "Indah   Sari ",
        "Kartika Dewi",
        "  lukman hakim ",
    ],
    dtype=object,
)

_KOTA_POOL = np.array(
    [
        " JAKARTA ",
        "jakarta",
        "Jakarta Selatan",
        "jakarta  selatan",
        " Bandung ",
        "BANDUNG",
        "bandung",
        "Surabaya",
        "  surabaya ",
        "Yogyakarta",
        "  yogyakarta",
        "Semarang",
        "Medan",
    ],
    dtype=object,
)

_PRODUK_POOL = np.array(
    [
        "Café Latte",
        "Kopi  Susu",
        " Teh Tarik ",
        "ROTI BAKAR",
        "Croissant",
        "Matcha  Latte",
        "Nasi Goreng",
        "Mie  Ayam",
        "Es  Kopi Gula Aren",
        "Kue Cubit",
    ],
    dtype=object,
)

_KATEGORI_POOL = np.array(
    ["Minuman", "Makanan", "Snack", "minuman", " MAKANAN ", " snack "],
    dtype=object,
)

_CATATAN_POOL = np.array(
    [
        "Pelanggan tetap",
        "Minta struk",
        "  prioritas  ",
        "Promo akhir pekan",
        "Pengiriman cepat",
    ],
    dtype=object,
)

_HARGA_STR_POOL = np.array(
    [
        "15000,50",
        "18.750,00",
        "25.000,00",
        "32.500,75",
        "45.000,00",
        "75.000,50",
        "85.500,00",
        "120.000,00",
        "135.000,50",
    ],
    dtype=object,
)
_HARGA_NUM_POOL = np.array(
    [15000.5, 18750.0, 25000.0, 32500.75, 45000.0, 75000.5, 85500.0, 120000.0, 135000.5],
    dtype=np.float64,
)

_DISKON_STR_POOL = np.array(
    ["0,0", "2,5", "5,5", "10,0", "12,25", "15,5", "20,0"],
    dtype=object,
)
_DISKON_NUM_POOL = np.array([0.0, 2.5, 5.5, 10.0, 12.25, 15.5, 20.0], dtype=np.float64)

_TOTAL_INVALID = np.array(
    ["abc", "dua belas", "Rp 50.000", "tidak diketahui", "-"],
    dtype=object,
)

_BULAN_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _buat_tabel_tanggal(n_hari: int = 365) -> list[np.ndarray]:
    """Menyiapkan 4 array lookup tanggal berformat campur agar generasi 50k baris cepat."""
    awal = date(2026, 1, 1)
    fmt0, fmt1, fmt2, fmt3 = [], [], [], []
    for offset in range(n_hari):
        d = awal + timedelta(days=offset)
        fmt0.append(d.strftime("%Y-%m-%d"))
        fmt1.append(d.strftime("%d/%m/%Y"))
        fmt2.append(f"{d.day} {_BULAN_EN[d.month - 1]} {d.year}")
        fmt3.append(d.strftime("%d.%m.%Y"))
    return [
        np.array(fmt0, dtype=object),
        np.array(fmt1, dtype=object),
        np.array(fmt2, dtype=object),
        np.array(fmt3, dtype=object),
    ]


def _format_angka_id(nilai: float) -> str:
    """Memformat angka float ke string bergaya Indonesia (ribuan '.', desimal ',')."""
    bagian_int, bagian_dec = f"{nilai:.2f}".split(".")
    int_bertitik = f"{int(bagian_int):,}".replace(",", ".")
    return f"{int_bertitik},{bagian_dec}"


def build_dirty_dataframe(
    n_rows: int = 50_000,
    seed: int = 42,
    dup_frac: float = 0.01,
    missing_frac: float = 0.05,
    outlier_frac: float = 0.001,
) -> pd.DataFrame:
    """Membangun DataFrame kotor sintetis bergaya Indonesia secara deterministik.

    Args:
        n_rows: Jumlah total baris keluaran (termasuk duplikat). Minimal 20.
        seed: Seed RNG untuk hasil yang 100% reprodusibel.
        dup_frac: Proporsi baris duplikat penuh (default 1% -> 500 pada 50k baris).
        missing_frac: Proporsi nilai kosong acuan (default 5% pada ``jumlah``).
        outlier_frac: Proporsi outlier ekstrem pada ``jumlah`` (default 0,1%).

    Returns:
        ``pd.DataFrame`` berisi seluruh nilai berbentuk string siap ditulis ke CSV
        dengan pemisah ``;`` dan desimal ``,``.
    """
    if n_rows < 20:
        raise ValueError("n_rows minimal 20 baris agar pola kekotoran valid.")
    if not (0.0 <= dup_frac < 0.5):
        raise ValueError("dup_frac harus berada pada rentang [0, 0.5).")
    if not (0.0 <= missing_frac < 0.5):
        raise ValueError("missing_frac harus berada pada rentang [0, 0.5).")
    if not (0.0 <= outlier_frac < 0.2):
        raise ValueError("outlier_frac harus berada pada rentang [0, 0.2).")

    rng = np.random.default_rng(seed)
    n_dup = max(1, int(round(n_rows * dup_frac))) if dup_frac > 0 else 0
    n_unique = n_rows - n_dup

    # ID transaksi unik
    lebar_id = max(4, len(str(n_unique)))
    id_transaksi = np.array(
        [f"TRX-{i + 1:0{lebar_id}d}" for i in range(n_unique)],
        dtype=object,
    )

    # Tanggal 4 format campur via lookup table
    tabel_tgl = _buat_tabel_tanggal(365)
    hari_idx = rng.integers(0, 365, size=n_unique)
    mode_idx = np.arange(n_unique) % 4
    tanggal = np.empty(n_unique, dtype=object)
    for m in range(4):
        pilih = mode_idx == m
        tanggal[pilih] = tabel_tgl[m][hari_idx[pilih]]

    nama_pelanggan = _NAMA_POOL[rng.integers(0, len(_NAMA_POOL), size=n_unique)]
    kota = _KOTA_POOL[rng.integers(0, len(_KOTA_POOL), size=n_unique)]
    produk = _PRODUK_POOL[rng.integers(0, len(_PRODUK_POOL), size=n_unique)]
    kategori = _KATEGORI_POOL[rng.integers(0, len(_KATEGORI_POOL), size=n_unique)]

    qty_num = rng.integers(1, 21, size=n_unique)
    jumlah = qty_num.astype(str).astype(object)

    h_idx = rng.integers(0, len(_HARGA_STR_POOL), size=n_unique)
    harga_satuan = _HARGA_STR_POOL[h_idx].copy()

    d_idx = rng.integers(0, len(_DISKON_STR_POOL), size=n_unique)
    diskon_persen = _DISKON_STR_POOL[d_idx].copy()

    total_num = np.round(
        qty_num * _HARGA_NUM_POOL[h_idx] * (1.0 - _DISKON_NUM_POOL[d_idx] / 100.0), 2
    )
    total_bayar = np.array([_format_angka_id(v) for v in total_num], dtype=object)

    catatan = _CATATAN_POOL[rng.integers(0, len(_CATATAN_POOL), size=n_unique)]

    # Sisakan indeks 0..n_dup-1 sebagai baris bersih untuk diduplikasi di akhir
    pool = np.arange(n_dup, n_unique)
    n_pool = len(pool)

    # Injeksi outlier ekstrem pada kolom 'jumlah'
    n_out = max(3, int(round(n_rows * outlier_frac))) if outlier_frac > 0 else 0
    n_out = min(n_out, max(0, n_pool // 10))
    out_indices = rng.choice(pool, size=n_out, replace=False) if n_out > 0 else np.array([], dtype=int)
    out_vals = np.array(["250", "350", "500"], dtype=object)
    for k, idx in enumerate(out_indices):
        jumlah[int(idx)] = out_vals[k % len(out_vals)]

    out_set = set(int(i) for i in out_indices)
    pool_tanpa_out = np.array([int(i) for i in pool if int(i) not in out_set], dtype=int)

    def tanam_kosong(arr: np.ndarray, fraksi: float, kandidat: np.ndarray = pool) -> None:
        jml = min(int(round(n_rows * fraksi)), len(kandidat))
        if jml > 0:
            terpilih = rng.choice(kandidat, size=jml, replace=False)
            arr[terpilih] = ""

    tanam_kosong(tanggal, min(missing_frac * 0.4, 0.02))
    tanam_kosong(nama_pelanggan, min(missing_frac * 0.7, 0.035))
    tanam_kosong(kota, min(missing_frac * 0.6, 0.03))
    tanam_kosong(kategori, min(missing_frac * 0.8, 0.04))
    tanam_kosong(jumlah, missing_frac, kandidat=pool_tanpa_out)
    tanam_kosong(harga_satuan, min(missing_frac * 0.7, 0.035))
    tanam_kosong(diskon_persen, min(missing_frac * 1.2, 0.06))
    tanam_kosong(catatan, 0.70)

    # Kolom campuran total_bayar: ~2% teks tidak valid + ~2% kosong
    n_tb_invalid = max(3, int(round(n_rows * 0.02)))
    n_tb_empty = max(2, int(round(n_rows * 0.02)))
    n_tb_total = min(n_tb_invalid + n_tb_empty, len(pool))
    tb_pick = rng.choice(pool, size=n_tb_total, replace=False)
    for k, idx in enumerate(tb_pick[:n_tb_invalid]):
        total_bayar[int(idx)] = _TOTAL_INVALID[k % len(_TOTAL_INVALID)]
    total_bayar[tb_pick[n_tb_invalid:]] = ""

    df_unik = pd.DataFrame(
        {
            "id_transaksi": id_transaksi,
            "tanggal": tanggal,
            "nama_pelanggan": nama_pelanggan,
            "kota": kota,
            "produk": produk,
            "kategori": kategori,
            "jumlah": jumlah,
            "harga_satuan": harga_satuan,
            "diskon_persen": diskon_persen,
            "total_bayar": total_bayar,
            "catatan": catatan,
        },
        columns=KOLOM_SKEMA,
    )

    if n_dup > 0:
        df_dup = df_unik.iloc[:n_dup].copy()
        return pd.concat([df_unik, df_dup], ignore_index=True)

    return df_unik


def write_dirty_csv(df: pd.DataFrame, out_path: Path) -> None:
    """Menulis DataFrame ke CSV berpemisah titik koma (``;``) UTF-8."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, sep=";", index=False, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Bangkitkan dataset penjualan kotor bergaya Indonesia (default 50.000 baris)."
    )
    parser.add_argument("--rows", type=int, default=50_000, help="Jumlah baris total (default: 50000).")
    parser.add_argument("--seed", type=int, default=42, help="Seed RNG deterministik (default: 42).")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/sample/dirty_sales_50k.csv"),
        help="Lokasi file CSV keluaran (default: data/sample/dirty_sales_50k.csv).",
    )
    parser.add_argument("--dup-frac", type=float, default=0.01, help="Fraksi baris duplikat (default: 0.01).")
    parser.add_argument("--missing-frac", type=float, default=0.05, help="Fraksi nilai kosong acuan (default: 0.05).")
    parser.add_argument("--outlier-frac", type=float, default=0.001, help="Fraksi outlier jumlah (default: 0.001).")
    args = parser.parse_args()

    t0 = time.perf_counter()
    df = build_dirty_dataframe(
        n_rows=args.rows,
        seed=args.seed,
        dup_frac=args.dup_frac,
        missing_frac=args.missing_frac,
        outlier_frac=args.outlier_frac,
    )
    write_dirty_csv(df, args.out)
    durasi = time.perf_counter() - t0
    ukuran_mb = args.out.stat().st_size / (1024 * 1024)

    print(
        f"Selesai membuat '{args.out}' ({len(df):,} baris x {len(df.columns)} kolom, "
        f"{ukuran_mb:.2f} MB) dalam {durasi:.2f} detik [seed={args.seed}]."
    )


if __name__ == "__main__":
    main()
