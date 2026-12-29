"""Verifikasi kelima kunci jawaban dari fungsi agregasi app.py.

Jalankan dari folder aplikasi:
    python scripts/verifikasi_kunci.py
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app


def main() -> None:
    mulai = time.perf_counter()
    df = app.muat_data()
    waktu_muat = time.perf_counter() - mulai
    print(f"Muat data ringkas: {len(df)} baris dalam "
          f"{waktu_muat:.3f} detik")

    terpilih = app.saring(df, 2009, 2024)
    ringkas = app.ikhtisar(terpilih, 2009, 2024)
    print(f"Q1 M>=5 2009-2024: {ringkas['jumlah_m5']}, pangsa "
          f"{ringkas['pangsa']:.2f}% dari {ringkas['penyebut']}")
    assert ringkas["jumlah_m5"] == 4777
    assert round(ringkas["pangsa"], 2) == 2.35
    assert ringkas["penyebut"] == 203306

    rc = app.per_rc(terpilih)
    print(f"Q2 RC terbanyak: {rc.iloc[0]['rc']} "
          f"{int(rc.iloc[0]['kejadian'])} kejadian")
    assert rc.iloc[0]["rc"] == "RC_03"
    assert int(rc.iloc[0]["kejadian"]) == 28890

    print(f"Q3 pangsa 2009-2016: {ringkas['pangsa_paruh1']:.2f}%, "
          f"2017-2024 di luar 2021: "
          f"{ringkas['pangsa_paruh2']:.2f}%")
    assert round(ringkas["pangsa_paruh1"], 2) == 4.86
    assert round(ringkas["pangsa_paruh2"], 2) == 1.57

    kelas = app.per_kelas_kedalaman(terpilih)
    tertinggi = kelas.loc[kelas["pangsa"].idxmax()]
    print(f"Q4 kelas kedalaman tertinggi: {tertinggi['kelas']} km "
          f"{tertinggi['pangsa']:.2f}%")
    assert str(tertinggi["kelas"]) == ">300"
    assert round(float(tertinggi["pangsa"]), 2) == 8.40

    m7 = app.tabel_m7(terpilih)
    awal = m7.iloc[0]
    print(f"Q5 M>=7: {len(m7)} kejadian, paling awal "
          f"{awal['waktu_utc']} UTC, M{awal['magnitudo']:.1f}, "
          f"kedalaman {awal['kedalaman_km']:.0f} km")
    assert len(m7) == 34
    assert str(awal["waktu_utc"]) == "2009-01-03 19:43:55"
    assert round(float(awal["magnitudo"]), 1) == 7.9
    assert float(awal["kedalaman_km"]) == 17

    print("Kelima kunci sesuai.")


if __name__ == "__main__":
    main()
