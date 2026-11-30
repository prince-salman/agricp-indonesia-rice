# AGRI-CP: Kerangka AI Prediksi Stres Air Padi Tanpa Sensor Berbasis Neraca Air FAO-56 dan Adaptive Conformal Prediction

Repositori resmi kode eksperimen, kurasi data agroklimat terbuka, skrip pembuatan grafik ilmiah, ekspor pustaka Mendeley, dan purwarupa antarmuka web luring untuk naskah:

> **AGRI-CP: KERANGKA AI PREDIKSI STRES AIR PADI TANPA SENSOR BERBASIS NERACA AIR FAO-56 DAN ADAPTIVE CONFORMAL PREDICTION**  
> Penulis: **Muhamad Salman** (President University)  
> Kompetisi: Lomba Penulisan Artikel Ilmiah Nasional UNUJA 2026 (Subtema: Artificial Intelligence)

## Ringkasan Metodologi & Reproduksibilitas
- **Data Terbuka:** Reanalisis agroklimat harian ERA5-Land (2015–2025, 11 tahun penuh) melalui Open-Meteo Historical Archive pada **5 sentra lumbung padi latih/uji** (Indramayu, Grobogan, Lamongan, Jember, Pinrang; 20.090 baris) serta **3 sentra uji baru (*zero-shot unseen regions*)** lintas pulau (Ngawi, Karawang, Lampung Tengah; 12.054 baris), ditambah indikator produktivitas serealia Indonesia vs Vietnam (2010–2024) dari World Bank Open Data.
- **Target Proksi Fisika:** Defisit air zona akar harian $D_{r,t}$ ($TAW = 100\text{ mm}$, $RAW = 45\text{ mm}$, $K_c = 1{,}05$) merupakan **estimasi proksi berbasis neraca air FAO-56**, bukan pengukuran langsung sensor kelembapan tanah di sawah.
- **Validasi Temporal Tanpa Kebocoran (*7-Day Purge/Embargo Gap*):** Pemisahan kronologis ketat dengan jeda penyangga 7 hari antarpartisi agar target $H+7$ tidak pernah tumpang tindih lintas batas latih (`<= 2021-12-24`), kalibrasi (`2022-01-01` s.d. `2023-12-24`), dan uji luar-sampel (`>= 2024-01-01`).
- **Uji Ketahanan Lanjutan:**
  1. Uji Ablasi Fitur Fisika FAO-56 vs Fitur Cuaca Mentah.
  2. Uji Generalisasi Spasial *Zero-Shot* pada 3 wilayah baru (Ngawi, Karawang, Lampung Tengah).
  3. Analisis Sensitivitas 5 rezim parameter tanah & fase tumbuh FAO-56 ($TAW \in \{80, 100, 120\}\text{ mm}$, $K_c \in \{0{,}90, 1{,}05, 1{,}20\}$).
  4. Uji Stres Pergeseran Distribusi Iklim (*La Nina 2020–2022* menuju *El Nino Ekstrem 2023*).

## Struktur Repositori
```text
.
├── data/                       # Data CSV ERA5-Land, World Bank, hasil JSON & referensi terverifikasi
├── figures/                    # Grafik publikasi monokrom 300 DPI
├── output/                     # Ekspor pustaka Mendeley (.bib, .ris) & purwarupa ringkas
├── scripts/
│   ├── fetch_agri_data.py      # Akuisisi ERA5-Land 5 lumbung padi & World Bank RI-Vietnam
│   ├── fetch_unseen_data.py    # Akuisisi 3 wilayah uji baru (zero-shot)
│   ├── run_agricp_experiment.py# Pipeline eksperimen penuh (LightGBM, CQR, Delayed ACI, Sensitivitas, Stress Test)
│   ├── generate_figures.py     # Generator grafik publikasi ilmiah 300 DPI
│   ├── verify_refs.py          # Verifikasi aktif seluruh DOI Open Access via OpenAlex API
│   └── export_mendeley.py      # Ekspor BibTeX (.bib) dan RIS (.ris) siap impor Mendeley
└── web/
    ├── index.html              # Purwarupa Web UI/UX luring (tanpa server) untuk BPP / PPL
    └── agricp_web_data.js      # Bundel data aktual 2024–2025 untuk visualisasi web
```

## Cara Menjalankan Reproduksi Eksperimen
```bash
pip install -r requirements.txt
python scripts/run_agricp_experiment.py
python scripts/generate_figures.py
```
Untuk menjalankan purwarupa antarmuka web luring, cukup buka berkas `web/index.html` langsung di peramban (Chrome/Edge/Firefox) tanpa memerlukan koneksi peladen atau GPU.

## Lisensi & Transparansi
Kode eksperimen dan dokumentasi disediakan terbuka untuk kepentingan reproduksi ilmiah dan pengembangan sistem pendukung keputusan pertanian presisi bagi petani gurem Indonesia.
