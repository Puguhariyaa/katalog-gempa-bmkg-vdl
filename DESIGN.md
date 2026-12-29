# Arah desain aplikasi katalog gempa BMKG

Arah: kertas seismograf. Latar kertas hangat, tinta biru tua untuk
teks dan data utama, garis kisi tipis seperti kertas grafik alat
pencatat gempa. Satu aksen merah sinyal hanya untuk kejadian M>=7
pada peta dan penanda tahun 2021 yang tidak lengkap. Tidak ada
warna lain yang bersaing dengan dua makna itu.

- Palet: kertas #f7f3ea, panel kendali #efe9db, tinta #1d3557,
  merah sinyal #c1272d, garis kisi #d8d2c4.
- Tipografi: bawaan Streamlit, tanpa font tambahan, supaya muat
  awal cepat dan terbaca di layar penguji.
- Tata letak: satu halaman, panel berurutan dari ikhtisar ke
  rincian, kendali di bilah sisi.
- Bentuk terlarang: tanpa gradien, tanpa kartu KPI raksasa berisi
  satu angka telanjang, tanpa gauge atau speedometer. Angka
  ikhtisar selalu disertai pangsa ternormalisasi dan pembanding
  periode sebelumnya.
- Dial: ENERGY 1, RHYTHM 1, MOTION 1. Tenang, rata, tanpa animasi
  selain bawaan Streamlit dan Plotly.
- Bahasa antarmuka Indonesia, angka memakai pemisah ribuan titik
  dan desimal koma.
