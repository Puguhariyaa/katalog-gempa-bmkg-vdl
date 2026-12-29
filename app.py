"""Aplikasi visualisasi interaktif katalog gempa BMKG 1998-2024.

Pengguna sasaran: analis BMKG regional yang memeriksa beban gempa
besar, perbandingan antar pusat regional (RC), tren pangsa gempa
M>=5, hubungan magnitudo dengan kedalaman, dan rincian kejadian
M>=7 pada katalog Indonesian Earthquake Catalog (BMKG), 1998-2024.

Keadaan awal: seluruh Indonesia, periode 2009-2024, tahun 2021
ditandai tidak lengkap karena katalog tahun itu tidak berisi data
pusat nasional (NC) sehingga gempa M>=5 kosong. Pangsa M>=5 selalu
memakai penyebut kejadian tercatat di luar 2021.
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR / "data"

SEMUA = "Semua pusat"
TAHUN_TIDAK_LENGKAP = 2021
KELAS_KEDALAMAN = ["<=30", "31-70", "71-150", "151-300", ">300"]
BATAS_KEDALAMAN = [float("-inf"), 30, 70, 150, 300, float("inf")]

TINTA = "#1d3557"
MERAH = "#c1272d"
KERTAS = "#f7f3ea"
GARIS = "#d8d2c4"


# ------------------------------------------------------------------
# Fungsi data dan agregasi. Fungsi ini tidak menyentuh Streamlit
# supaya dapat diuji dari skrip verifikasi.
# ------------------------------------------------------------------

def muat_data(folder: Path = DATA_DIR) -> pd.DataFrame:
    """Baca dan gabungkan bagian CSV katalog menurut urutan nama.

    Data dipecah menjadi beberapa berkas katalog_gempa_NN.csv,
    masing-masing di bawah 2 MB, karena konektor GitHub menolak
    body dorongan 11 MB. Tiap bagian memakai header yang sama.
    """
    bagian = sorted(folder.glob("katalog_gempa_*.csv"))
    if not bagian:
        raise FileNotFoundError(
            f"Tidak ada bagian katalog_gempa_*.csv di {folder}"
        )
    df = pd.concat(
        (
            pd.read_csv(
                path,
                parse_dates=["waktu_utc"],
                dtype={"sumber": str, "event_id": str},
            )
            for path in bagian
        ),
        ignore_index=True,
    )
    df["event_id"] = df["event_id"].fillna("")
    return df


def saring(df: pd.DataFrame, tahun_awal: int, tahun_akhir: int,
           pusat: str = SEMUA) -> pd.DataFrame:
    hasil = df[df["tahun"].between(tahun_awal, tahun_akhir)]
    if pusat != SEMUA:
        hasil = hasil[hasil["sumber"] == pusat]
    return hasil


def pangsa_m5(df: pd.DataFrame) -> tuple[int, int, float]:
    """Jumlah M>=5, penyebut di luar 2021, dan pangsa persen."""
    penyebut_df = df[df["tahun"] != TAHUN_TIDAK_LENGKAP]
    jumlah = int((df["magnitudo"] >= 5).sum())
    penyebut = int(len(penyebut_df))
    pangsa = (jumlah / penyebut * 100) if penyebut else float("nan")
    return jumlah, penyebut, pangsa


def ikhtisar(df: pd.DataFrame, tahun_awal: int,
             tahun_akhir: int) -> dict:
    """Ikhtisar rentang terpilih beserta pembanding dua paruh.

    Pembandingnya paruh pertama lawan paruh kedua rentang yang sama,
    keduanya di luar 2021. Pada keadaan awal 2009-2024 pembanding
    itu 2009-2016 lawan 2017-2024.
    """
    jumlah, penyebut, pangsa = pangsa_m5(df)
    tengah = (tahun_awal + tahun_akhir) // 2
    paruh1 = df[df["tahun"] <= tengah]
    paruh2 = df[df["tahun"] > tengah]
    _, _, pangsa1 = pangsa_m5(paruh1)
    _, _, pangsa2 = pangsa_m5(paruh2)
    return {
        "jumlah_m5": jumlah,
        "penyebut": penyebut,
        "pangsa": pangsa,
        "tengah": tengah,
        "pangsa_paruh1": pangsa1,
        "pangsa_paruh2": pangsa2,
    }


def per_rc(df: pd.DataFrame) -> pd.DataFrame:
    """Kejadian tercatat per pusat regional, terurut menurun."""
    rc = df[df["sumber"].str.startswith("RC_")]
    hasil = (
        rc.groupby("sumber")
        .size()
        .rename("kejadian")
        .reset_index()
        .rename(columns={"sumber": "rc"})
        .sort_values("kejadian", ascending=False)
        .reset_index(drop=True)
    )
    total = hasil["kejadian"].sum()
    hasil["pangsa_rc"] = hasil["kejadian"] / total * 100 if total else 0.0
    return hasil


def tren_tahunan(df: pd.DataFrame, tahun_awal: int,
                 tahun_akhir: int) -> pd.DataFrame:
    """Pangsa M>=5 per tahun. Tahun 2021 dikosongkan dan ditandai."""
    baris = []
    for tahun in range(tahun_awal, tahun_akhir + 1):
        sub = df[df["tahun"] == tahun]
        jumlah = int((sub["magnitudo"] >= 5).sum())
        n = int(len(sub))
        pangsa = jumlah / n * 100 if n else float("nan")
        if tahun == TAHUN_TIDAK_LENGKAP:
            pangsa = float("nan")
        baris.append(
            {"tahun": tahun, "kejadian": n, "m5": jumlah,
             "pangsa": pangsa}
        )
    return pd.DataFrame(baris)


def per_kelas_kedalaman(df: pd.DataFrame) -> pd.DataFrame:
    """Pangsa M>=5 per kelas kedalaman, penyebut di luar 2021."""
    sub = df[df["tahun"] != TAHUN_TIDAK_LENGKAP].copy()
    sub["kelas"] = pd.cut(
        sub["kedalaman_km"], bins=BATAS_KEDALAMAN,
        labels=KELAS_KEDALAMAN,
    )
    hasil = (
        sub.groupby("kelas", observed=False)
        .agg(kejadian=("magnitudo", "size"),
             m5=("magnitudo", lambda s: int((s >= 5).sum())))
        .reset_index()
    )
    hasil["pangsa"] = hasil["m5"] / hasil["kejadian"] * 100
    return hasil


def tabel_m7(df: pd.DataFrame) -> pd.DataFrame:
    """Kejadian M>=7 terurut waktu, yang paling awal di atas."""
    hasil = df[df["magnitudo"] >= 7].sort_values("waktu_utc")
    return hasil.reset_index(drop=True)


# ------------------------------------------------------------------
# Pemformatan angka Indonesia
# ------------------------------------------------------------------

def fmt_int(nilai: int) -> str:
    return f"{nilai:,}".replace(",", ".")


def fmt_desimal(nilai: float, digit: int = 2) -> str:
    return f"{nilai:.{digit}f}".replace(".", ",")


def fmt_persen(nilai: float, digit: int = 2) -> str:
    return fmt_desimal(nilai, digit) + "%"


# ------------------------------------------------------------------
# Antarmuka
# ------------------------------------------------------------------

@st.cache_data
def muat_data_cache() -> pd.DataFrame:
    return muat_data()


def gaya_grafik(fig: go.Figure, tinggi: int = 360) -> go.Figure:
    fig.update_layout(
        height=tinggi,
        margin=dict(l=70, r=10, t=30, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=TINTA),
        xaxis=dict(gridcolor=GARIS, zerolinecolor=GARIS),
        yaxis=dict(gridcolor=GARIS, zerolinecolor=GARIS),
    )
    return fig


def main() -> None:
    st.set_page_config(
        page_title="Katalog Gempa BMKG 1998-2024",
        layout="wide",
    )

    # Terapkan klik batang RC dari putaran sebelumnya sebelum
    # widget apa pun dibuat, supaya selectbox ikut tersinkron.
    if "rc_pending" in st.session_state:
        st.session_state["rc_aktif"] = st.session_state.pop("rc_pending")
        st.session_state["rc_select"] = st.session_state["rc_aktif"]
    st.session_state.setdefault("rc_aktif", SEMUA)
    st.session_state.setdefault("rc_select", SEMUA)
    st.session_state.setdefault("rc_klik_terakhir", None)

    df = muat_data_cache()
    daftar_rc = sorted(
        s for s in df["sumber"].unique() if s.startswith("RC_")
    )
    pilihan_pusat = [SEMUA, "NC"] + daftar_rc

    def sinkron_selectbox() -> None:
        st.session_state["rc_aktif"] = st.session_state["rc_select"]

    with st.sidebar:
        st.header("Kendali")
        tahun_awal, tahun_akhir = st.slider(
            "Rentang tahun",
            min_value=1998, max_value=2024, value=(2009, 2024),
        )
        ambang_peta = st.slider(
            "Ambang magnitudo peta",
            min_value=3.0, max_value=7.0, value=5.0, step=0.5,
            help="Nilai bawaan M>=5 supaya peta terbaca dan cepat "
                 "dimuat. Turunkan untuk melihat kejadian kecil "
                 "yang diproses RC.",
        )
        st.selectbox(
            "Pusat pemrosesan",
            options=pilihan_pusat,
            key="rc_select",
            on_change=sinkron_selectbox,
            help="Cadangan untuk klik batang RC pada panel "
                 "perbandingan. NC adalah pusat nasional.",
        )
        st.caption(
            "Periode bawaan 2009-2024 karena mulai 2009 pusat "
            "nasional masuk katalog dan gempa M>=5 tercatat. "
            "Rentang dapat digeser sampai 1998, tetapi 1998-2008 "
            "hanya berisi RC_04 dan RC_09 tanpa satu pun M>=5."
        )

    pusat = st.session_state["rc_aktif"]
    terpilih = saring(df, tahun_awal, tahun_akhir, pusat)
    rentang_teks = f"{tahun_awal}–{tahun_akhir}"
    pusat_teks = (
        "seluruh Indonesia" if pusat == SEMUA
        else f"pusat pemrosesan {pusat}"
    )

    st.title("Katalog Gempa BMKG 1998–2024")
    st.write(
        "Untuk analis BMKG regional: beban gempa besar, "
        "perbandingan antar pusat regional (RC), tren pangsa "
        "gempa M>=5, hubungan magnitudo dengan kedalaman, dan "
        "rincian kejadian M>=7. Keadaan awal menampilkan "
        f"{pusat_teks} pada {rentang_teks}."
    )
    st.warning(
        "Catatan kelengkapan: tahun 2021 tidak berisi data pusat "
        "nasional (NC), sehingga gempa M>=5 kosong pada tahun itu "
        "akibat bolong pencatatan, bukan karena tidak ada gempa "
        "besar. Pangsa M>=5 di aplikasi ini selalu memakai "
        "penyebut kejadian tercatat di luar 2021, dan 2021 "
        "ditandai pada panel tren."
    )

    # Panel 1: ikhtisar
    st.subheader(f"1. Ikhtisar gempa M>=5, {rentang_teks}")
    ringkas = ikhtisar(terpilih, tahun_awal, tahun_akhir)
    kolom1, kolom2, kolom3 = st.columns(3)
    kolom1.metric(
        "Gempa M>=5 tercatat",
        fmt_int(ringkas["jumlah_m5"]),
        help="Jumlah kejadian M>=5 pada pilihan saat ini.",
    )
    kolom2.metric(
        "Pangsa dari kejadian tercatat",
        fmt_persen(ringkas["pangsa"]),
        help="Penyebutnya kejadian tercatat di luar 2021 yang "
             "tidak lengkap.",
    )
    kolom3.metric(
        f"Pangsa {ringkas['tengah'] + 1}–{tahun_akhir} "
        f"lawan {tahun_awal}–{ringkas['tengah']}",
        fmt_persen(ringkas["pangsa_paruh2"]),
        delta=(
            fmt_desimal(
                ringkas["pangsa_paruh2"] - ringkas["pangsa_paruh1"]
            )
            + " poin persen dari "
            + fmt_persen(ringkas["pangsa_paruh1"])
        ),
        delta_color="off",
        help="Pembanding periode sebelumnya: paruh pertama "
             "rentang terpilih, keduanya di luar 2021.",
    )
    st.caption(
        f"Penyebut pangsa: {fmt_int(ringkas['penyebut'])} kejadian "
        f"tercatat di luar 2021. Kenaikan jumlah tercatat antar "
        f"tahun terutama kelengkapan pencatatan, bukan bukti "
        f"kegempaan naik."
    )

    # Panel 2: peta
    st.subheader(
        f"2. Peta lokasi kejadian M>={fmt_desimal(ambang_peta, 1)}, "
        f"{rentang_teks}"
    )
    titik = terpilih[terpilih["magnitudo"] >= ambang_peta]
    batas_titik = 20000
    if len(titik) > batas_titik:
        st.caption(
            f"Ditampilkan {fmt_int(batas_titik)} titik pertama "
            f"terurut waktu dari {fmt_int(len(titik))} kejadian, "
            f"supaya peta tetap cepat. Naikkan ambang magnitudo "
            f"untuk melihat semuanya."
        )
        titik = titik.head(batas_titik)
    if titik.empty:
        st.info(
            "Tidak ada kejadian pada ambang dan pilihan ini. "
            "Seluruh gempa M>=5 di katalog diproses pusat "
            "nasional (NC); kejadian yang diproses RC berhenti "
            "di magnitudo 4,9. Turunkan ambang magnitudo peta "
            "atau pilih Semua pusat."
        )
    else:
        fig_peta = go.Figure()
        biasa = titik[titik["magnitudo"] < 7]
        besar = titik[titik["magnitudo"] >= 7]
        for sub, warna, nama in (
            (biasa, TINTA, "M<7"),
            (besar, MERAH, "M>=7"),
        ):
            if sub.empty:
                continue
            fig_peta.add_trace(go.Scattergl(
                x=sub["bujur"], y=sub["lintang"], mode="markers",
                name=nama,
                marker=dict(
                    size=(sub["magnitudo"] - 2.5) * 4,
                    color=warna, opacity=0.55,
                    line=dict(width=0.4, color=KERTAS),
                ),
                customdata=sub[["magnitudo", "kedalaman_km",
                                "sumber"]].to_numpy(),
                hovertemplate=(
                    "Bujur %{x:.2f}, lintang %{y:.2f}<br>"
                    "Magnitudo %{customdata[0]:.1f}, kedalaman "
                    "%{customdata[1]:.0f} km<br>"
                    "Pusat %{customdata[2]}<extra></extra>"
                ),
            ))
        fig_peta.update_layout(
            xaxis_title="Bujur (derajat timur)",
            yaxis_title="Lintang (derajat)",
            legend_title_text="Magnitudo",
        )
        fig_peta.update_xaxes(range=[94, 142])
        fig_peta.update_yaxes(
            range=[-15, 7.5],
            scaleanchor="x", scaleratio=1,
        )
        st.plotly_chart(gaya_grafik(fig_peta, 460), width="stretch")
        st.caption(
            f"{fmt_int(len(titik))} titik, ukuran titik sebanding "
            f"magnitudo, titik merah adalah M>=7. Sumbu bujur dan "
            f"lintang memakai skala derajat yang sama."
        )

    # Panel 3: perbandingan RC, klik batang menyaring panel lain
    st.subheader(f"3. Kejadian tercatat per RC, {rentang_teks}")
    st.caption(
        "Klik satu batang RC untuk menyaring peta, tren, kelas "
        "kedalaman, dan tabel rincian ke RC itu. Pilih Semua "
        "pusat pada kendali untuk melepas saringan."
    )
    rc_df = per_rc(saring(df, tahun_awal, tahun_akhir))
    fig_rc = go.Figure(go.Bar(
        x=rc_df["kejadian"], y=rc_df["rc"], orientation="h",
        marker_color=[
            TINTA if rc == pusat else "#8fa6bf" for rc in rc_df["rc"]
        ],
        customdata=rc_df[["rc", "pangsa_rc"]].to_numpy(),
        text=[fmt_int(n) for n in rc_df["kejadian"]],
        textposition="outside",
        hovertemplate=(
            "%{customdata[0]}: %{x} kejadian, "
            "%{customdata[1]:.1f}% dari kejadian RC"
            "<extra></extra>"
        ),
    ))
    fig_rc.update_layout(
        xaxis_title="Kejadian tercatat",
        yaxis_title="Pusat regional (RC)",
        yaxis=dict(autorange="reversed"),
        showlegend=False,
    )
    hasil_klik = st.plotly_chart(
        gaya_grafik(fig_rc, 380),
        width="stretch",
        on_select="rerun",
        selection_mode="points",
        key="grafik_rc",
    )
    try:
        titik_terpilih = hasil_klik.selection.points
    except AttributeError:
        titik_terpilih = []
    if titik_terpilih:
        rc_diklik = titik_terpilih[0]["customdata"][0]
        if rc_diklik != st.session_state["rc_klik_terakhir"]:
            st.session_state["rc_klik_terakhir"] = rc_diklik
            if rc_diklik != pusat:
                st.session_state["rc_pending"] = rc_diklik
                st.rerun()
    if not rc_df.empty:
        teratas = rc_df.iloc[0]
        st.caption(
            f"Terbanyak: {teratas['rc']} dengan "
            f"{fmt_int(int(teratas['kejadian']))} kejadian, "
            f"{fmt_persen(float(teratas['pangsa_rc']), 1)} dari "
            f"kejadian yang diproses RC. Source adalah pusat "
            f"pemrosesan, bukan nama wilayah kejadian."
        )

    # Panel 4: tren pangsa M>=5
    st.subheader(f"4. Tren pangsa gempa M>=5, {rentang_teks}")
    tren = tren_tahunan(terpilih, tahun_awal, tahun_akhir)
    fig_tren = go.Figure(go.Scatter(
        x=tren["tahun"], y=tren["pangsa"], mode="lines+markers",
        line=dict(color=TINTA), marker=dict(color=TINTA, size=7),
        customdata=tren[["m5", "kejadian"]].to_numpy(),
        hovertemplate=(
            "Tahun %{x}: pangsa %{y:.2f}% "
            "(%{customdata[0]} dari %{customdata[1]} kejadian)"
            "<extra></extra>"
        ),
        connectgaps=False,
    ))
    if tahun_awal <= TAHUN_TIDAK_LENGKAP <= tahun_akhir:
        fig_tren.add_vrect(
            x0=TAHUN_TIDAK_LENGKAP - 0.4,
            x1=TAHUN_TIDAK_LENGKAP + 0.4,
            fillcolor=MERAH, opacity=0.12, line_width=0,
        )
        fig_tren.add_annotation(
            x=TAHUN_TIDAK_LENGKAP, y=1, yref="paper",
            text="2021 tidak lengkap:<br>data NC tidak ada",
            showarrow=False, font=dict(color=MERAH, size=11),
            yanchor="top",
        )
    fig_tren.update_layout(
        xaxis_title="Tahun",
        yaxis_title="Pangsa M>=5 (%)",
        showlegend=False,
    )
    st.plotly_chart(gaya_grafik(fig_tren, 360), width="stretch")
    arah = (
        "turun" if ringkas["pangsa_paruh2"] < ringkas["pangsa_paruh1"]
        else "naik"
    )
    st.caption(
        f"Pangsa M>=5 {arah} dari "
        f"{fmt_persen(ringkas['pangsa_paruh1'])} pada "
        f"{tahun_awal}–{ringkas['tengah']} menjadi "
        f"{fmt_persen(ringkas['pangsa_paruh2'])} pada "
        f"{ringkas['tengah'] + 1}–{tahun_akhir} di luar 2021. "
        f"Penurunan pangsa terutama karena kejadian kecil makin "
        f"lengkap tercatat sehingga penyebutnya membesar."
    )
    if pusat.startswith("RC_"):
        st.caption(
            f"Catatan: {pusat} tidak memproses gempa M>=5 di "
            f"katalog ini, jadi pangsanya nol pada semua tahun."
        )

    # Panel 5: hubungan kelas kedalaman
    st.subheader(
        f"5. Pangsa M>=5 per kelas kedalaman, {rentang_teks}"
    )
    kelas = per_kelas_kedalaman(terpilih)
    fig_kelas = go.Figure(go.Bar(
        x=kelas["kelas"].astype(str), y=kelas["pangsa"],
        marker_color=TINTA,
        customdata=kelas[["m5", "kejadian"]].to_numpy(),
        text=[fmt_persen(p) for p in kelas["pangsa"]],
        textposition="outside",
        hovertemplate=(
            "Kedalaman %{x} km: pangsa %{y:.2f}% "
            "(%{customdata[0]} dari %{customdata[1]} kejadian)"
            "<extra></extra>"
        ),
    ))
    fig_kelas.update_layout(
        xaxis_title="Kelas kedalaman (km)",
        yaxis_title="Pangsa M>=5 (%)",
        showlegend=False,
    )
    st.plotly_chart(gaya_grafik(fig_kelas, 360), width="stretch")
    if kelas["kejadian"].sum():
        tertinggi = kelas.loc[kelas["pangsa"].idxmax()]
        st.caption(
            f"Pangsa tertinggi pada kelas kedalaman "
            f"{tertinggi['kelas']} km sebesar "
            f"{fmt_persen(float(tertinggi['pangsa']))} "
            f"({fmt_int(int(tertinggi['m5']))} dari "
            f"{fmt_int(int(tertinggi['kejadian']))} kejadian, "
            f"di luar 2021). Kedalaman tepat 10 km sangat sering "
            f"muncul di katalog, jadi sebagian kedalaman adalah "
            f"nilai bawaan pemrosesan."
        )

    # Panel 6: rincian M>=7
    st.subheader(f"6. Rincian kejadian M>=7, {rentang_teks}")
    m7 = tabel_m7(terpilih)
    if m7.empty:
        st.info(
            "Tidak ada kejadian M>=7 pada pilihan ini. Seluruh "
            "M>=7 diproses pusat nasional (NC)."
        )
    else:
        awal = m7.iloc[0]
        bulan = [
            "Januari", "Februari", "Maret", "April", "Mei", "Juni",
            "Juli", "Agustus", "September", "Oktober", "November",
            "Desember",
        ][awal["waktu_utc"].month - 1]
        st.write(
            f"Ada {fmt_int(len(m7))} kejadian M>=7. Yang paling "
            f"awal {awal['waktu_utc'].day} {bulan} "
            f"{awal['waktu_utc'].year} pukul "
            f"{awal['waktu_utc']:%H.%M.%S} "
            f"UTC, magnitudo {fmt_desimal(float(awal['magnitudo']), 1)}, "
            f"kedalaman {fmt_int(int(awal['kedalaman_km']))} km, "
            f"lintang {fmt_desimal(float(awal['lintang']))}, "
            f"bujur {fmt_desimal(float(awal['bujur']))}."
        )
        tabel = pd.DataFrame({
            "Waktu (UTC)": m7["waktu_utc"].dt.strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "Magnitudo": m7["magnitudo"].round(1),
            "Kedalaman (km)": m7["kedalaman_km"].round(0),
            "Lintang": m7["lintang"].round(2),
            "Bujur": m7["bujur"].round(2),
            "Pusat": m7["sumber"],
            "Event ID": m7["event_id"],
        })
        st.dataframe(tabel, width="stretch", hide_index=True)
        st.caption(
            "Tabel dapat diurutkan dengan mengeklik judul kolom. "
            "Urutan bawaan waktu, yang paling awal di atas."
        )

    st.divider()
    st.caption(
        "Sumber data: Indonesian Earthquake Catalog (BMKG), "
        "1998–2024, Mendeley Data, DOI 10.17632/zmzywny59b.1, "
        "lisensi CC BY 4.0. Katalog ini gabungan segmen pusat "
        "pemrosesan: 1998-2008 hanya RC_04 dan RC_09 tanpa "
        "M>=5, 2021 tanpa NC, dan semua RC berhenti di "
        "magnitudo 4,9. Jenis magnitudo tidak dinyatakan pada "
        "43,8% baris dan berubah antarperiode, jadi magnitudo "
        "antarera tidak sepenuhnya sebanding."
    )


if __name__ == "__main__":
    main()
