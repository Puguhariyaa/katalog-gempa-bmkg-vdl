# Katalog Gempa BMKG 1998-2024

Aplikasi visualisasi interaktif Final Project mata kuliah
Visualisasi Data Lanjut, Magister Informatika Telkom University.
Pengguna sasarannya analis BMKG regional yang memeriksa beban
gempa besar, perbandingan antar pusat regional (RC), tren pangsa
gempa M>=5, hubungan magnitudo dengan kedalaman, dan rincian
kejadian M>=7.

Keadaan awal menampilkan seluruh Indonesia pada 2009-2024. Tahun
2021 ditandai tidak lengkap karena katalog tahun itu tidak berisi
data pusat nasional (NC) sehingga gempa M>=5 kosong. Klik satu
batang RC pada panel perbandingan untuk menyaring peta, tren,
kelas kedalaman, dan tabel rincian ke RC itu; selectbox pusat
pemrosesan di bilah sisi adalah cadangan yang tersinkron.

## Menjalankan

```bash
pip install -r requirements.txt
streamlit run app.py
```

Berkas data ringkas yang dibaca aplikasi ada di folder `data/`,
terpecah menjadi 6 bagian `katalog_gempa_01.csv` sampai
`katalog_gempa_06.csv`, masing-masing di bawah 2 MB dengan
header yang sama. Pemecahan ini perlu karena konektor GitHub
menolak body dorongan 11 MB; aplikasi membaca dan menggabungkan
keenam bagian menurut urutan nama. Isinya teks UTF-8 dengan
hanya kolom yang
dipakai: waktu UTC, tahun, lintang dan bujur 2 desimal,
magnitudo 1 desimal, kedalaman, pusat pemrosesan, dan Event ID.
Event ID hanya dipertahankan untuk kejadian M>=7 dan dikosongkan
untuk baris lain, karena mempertahankannya untuk semua 217.807
baris membuat berkas melewati 15 MB. Ketelitian lintang, bujur,
dan magnitudo mengikuti katalog sumber. Untuk membuatnya ulang
dari katalog mentah:

```bash
python scripts/siapkan_data.py [path_csv_mentah] [folder_keluaran]
```

## Sumber data

Indonesian Earthquake Catalog (BMKG), 1998-2024, Mendeley Data.
DOI: 10.17632/zmzywny59b.1. Alamat sumber:
https://data.mendeley.com/datasets/zmzywny59b/1
Lisensi CC BY 4.0. Katalog berisi 217.807 kejadian dari 9 Januari
1998 sampai 31 Desember 2024, waktu asal UTC.

## Catatan kelengkapan katalog

Katalog ini gabungan segmen pusat pemrosesan, bukan pencatatan
yang seragam sepanjang periode:

- 1998-2008 hanya berisi RC_04 dan RC_09 dengan magnitudo
  maksimum 4,9. Tidak ada satu pun M>=5 pada periode itu.
- 2021 tidak berisi NC sama sekali, sehingga M>=5 kosong
  setahun penuh akibat bolong pencatatan.
- Semua RC berhenti di magnitudo 4,9; seluruh M>=5 berasal
  dari NC.
- Jumlah tercatat naik dari ratusan per tahun menjadi 36.187
  pada 2024, terutama karena kelengkapan pencatatan.
- Kedalaman tepat 10 km muncul 74.069 kali, jadi sebagian
  kedalaman adalah nilai bawaan pemrosesan.
- Jenis magnitudo tidak dinyatakan pada 43,8% baris dan berubah
  antarperiode, jadi magnitudo antarera tidak sepenuhnya
  sebanding.

Karena itu periode bawaan aplikasi 2009-2024, pangsa M>=5 memakai
penyebut kejadian tercatat di luar 2021, dan 2021 ditandai pada
panel tren. Semua baris katalog dipertahankan apa adanya,
termasuk 7 pasang baris dengan waktu, lokasi, dan magnitudo yang
sama.
