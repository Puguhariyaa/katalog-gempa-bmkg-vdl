"""Siapkan berkas data ringkas dari katalog gempa BMKG mentah.

Pemakaian:
    python scripts/siapkan_data.py [path_csv_mentah] [folder_keluaran]

Tanpa argumen, skrip membaca katalog mentah di folder data proyek
dan menulis bagian-bagian data/katalog_gempa_NN.csv di folder
aplikasi ini. Data dipecah menjadi beberapa berkas CSV teks,
masing-masing di bawah 2 MB dengan header yang sama, karena
konektor GitHub menolak body dorongan 11 MB.
Hanya kolom yang dipakai aplikasi yang disimpan, sebagai teks
UTF-8 supaya dapat didorong ke repo publik. Lintang dan bujur
ditulis 2 desimal, magnitudo 1 desimal, sesuai ketelitian katalog
sumber. Event ID hanya dipertahankan untuk kejadian M>=7, karena
mempertahankannya untuk semua baris membuat berkas melewati
15 MB; kolom event_id baris lain dikosongkan. Semua baris
dipertahankan apa adanya, termasuk 7 pasang baris dengan waktu,
lokasi, dan magnitudo yang sama, supaya angka aplikasi sama
dengan katalog sumber.
"""

from pathlib import Path
import sys

import pandas as pd

APP_DIR = Path(__file__).resolve().parent.parent
DEFAULT_RAW = (
    APP_DIR.parent
    / "data"
    / "raw"
    / "Indonesian Earthquake Catalog (BMKG), 1998–2024"
    / "BMKG_Earthquake_Catalog.csv"
)
DEFAULT_OUT_DIR = APP_DIR / "data"
BARIS_PER_BAGIAN = 36_500


def siapkan(path_mentah: Path) -> pd.DataFrame:
    mentah = pd.read_csv(path_mentah, low_memory=False)
    waktu = pd.to_datetime(
        mentah["Date"] + " " + mentah["Time (UTC)"],
        format="%d-%b-%Y %H:%M:%S",
    )
    ringkas = pd.DataFrame(
        {
            "event_id": mentah["Event ID"].where(
                mentah["Magnitude"] >= 7, ""
            ).astype(str),
            "waktu_utc": waktu,
            "tahun": waktu.dt.year.astype("int16"),
            "lintang": mentah["Latitude"].astype("float32"),
            "bujur": mentah["Longitude"].astype("float32"),
            "magnitudo": mentah["Magnitude"].astype("float32"),
            "kedalaman_km": mentah["Depth (km)"].astype("float32"),
            "sumber": mentah["Source"].astype(str),
        }
    )
    return ringkas.sort_values("waktu_utc").reset_index(drop=True)


def main() -> None:
    path_mentah = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_RAW
    folder_keluaran = (
        Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUT_DIR
    )
    ringkas = siapkan(path_mentah)
    folder_keluaran.mkdir(parents=True, exist_ok=True)
    keluar = ringkas.copy()
    keluar["waktu_utc"] = keluar["waktu_utc"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    keluar["lintang"] = keluar["lintang"].map(lambda v: f"{v:.2f}")
    keluar["bujur"] = keluar["bujur"].map(lambda v: f"{v:.2f}")
    keluar["magnitudo"] = keluar["magnitudo"].map(
        lambda v: f"{v:.1f}"
    )
    keluar["kedalaman_km"] = keluar["kedalaman_km"].map(
        lambda v: str(int(v)) if float(v).is_integer() else str(v)
    )
    for lama in folder_keluaran.glob("katalog_gempa_*.csv"):
        lama.unlink()
    bagian = [
        keluar.iloc[awal:awal + BARIS_PER_BAGIAN]
        for awal in range(0, len(keluar), BARIS_PER_BAGIAN)
    ]
    print(f"Baris: {len(ringkas)}")
    print(f"Rentang waktu UTC: {ringkas['waktu_utc'].min()} sampai "
          f"{ringkas['waktu_utc'].max()}")
    for nomor, potong in enumerate(bagian, start=1):
        path_bagian = folder_keluaran / f"katalog_gempa_{nomor:02d}.csv"
        potong.to_csv(path_bagian, index=False, encoding="utf-8")
        print(f"Ditulis ke: {path_bagian} "
              f"({len(potong)} baris, "
              f"{path_bagian.stat().st_size} byte)")


if __name__ == "__main__":
    main()
