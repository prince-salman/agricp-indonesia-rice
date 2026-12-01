# AGRI-CP: Kerangka AI Prediksi Stres Air Padi Tanpa Sensor Berbasis Neraca Air FAO-56 dan Adaptive Conformal Prediction

Repositori resmi kode eksperimen, kurasi data agroklimat terbuka, skrip pembuatan grafik ilmiah, ekspor pustaka Mendeley, dan purwarupa antarmuka web luring untuk naskah:

> **AGRI-CP: KERANGKA AI PREDIKSI STRES AIR PADI TANPA SENSOR BERBASIS NERACA AIR FAO-56 DAN ADAPTIVE CONFORMAL PREDICTION**  
> Penulis: **Muhamad Salman** (President University)  
> Kompetisi: Lomba Penulisan Artikel Ilmiah Nasional UNUJA 2026 (Subtema: Artificial Intelligence)

## Ringkasan Metodologi & Reproduksibilitas
- **Data Terbuka:** Reanalisis agroklimat harian ERA5-Land (2015–2025, 11 tahun penuh) melalui Open-Meteo Historical Archive pada **5 sentra lumbung padi latih/uji** (Indramayu, Grobogan, Lamongan, Jember, Pinrang; 20.090 baris) serta **3 sentra uji baru (*zero-shot unseen regions*)** lintas pulau (Ngawi, Karawang, Lampung Tengah; 12.054 baris), ditambah indikator produktivitas serealia Indonesia vs Vietnam (2010–2024) dari World Bank Open Data.
- **Target Proksi Fisika:** Defisit air zona akar harian $D_{r,t}$ ($TAW = 100\text{ mm}$, $RAW = 45\text{ mm}$, $K_c = 1{,}05$) merupakan **estimasi proksi berbasis neraca air FAO-56**, bukan pengukuran langsung sensor kelembapan tanah di sawah.
- **Validasi Temporal Tanpa Kebocoran (*7-Day Purge/Embargo Gap*) & Moving Block Bootstrap:** Pemisahan kronologis ketat dengan jeda penyangga 7 hari antarpartisi agar target $H+7$ tidak pernah tumpang tindih lintas batas latih (`<= 2021-12-24`), kalibrasi (`2022-01-01` s.d. `2023-12-24`), dan uji luar-sampel (`>= 2024-01-01`), dilengkapi estimasi interval kepercayaan 95% berbasis **Moving Block Bootstrap per lokasi** (panjang blok 14 hari, 1.000 ulangan) guna menjaga struktur autokorelasi temporal data harian.
- **Uji Ketahanan Lanjutan:**
  1. Uji Ablasi Fitur Fisika FAO-56 (31 fitur) vs Fitur Cuaca Mentah (13 fitur).
  2. Evaluasi Lintas Wilayah pada 3 kabupaten baru (Ngawi, Karawang, Lampung Tengah) yang memisahkan tegas **transfer *zero-shot* berbobot beku** (LightGBM, Platt, Static CQR, Mondrian 3-zona tanpa pelatihan ulang) dari **adaptasi pascapelatihan daring Delayed ACI-CQR** (bobot LightGBM tetap beku, hanya parameter skalar $\alpha_t$ yang menyesuaikan secara kausal dari umpan balik cuaca tunda 7 hari).
  3. Analisis Sensitivitas 5 rezim parameter tanah & fase tumbuh FAO-56 ($TAW \in \{80, 100, 120\}\text{ mm}$, $K_c \in \{0{,}90, 1{,}05, 1{,}20\}$), di mana setiap skenario dilatih dan dikalibrasi ulang identik dengan eksperimen utama (baris dasar *Standar Lempung Liat* cocok persis dengan eksperimen utama: `MAE = 8,25 mm`, `R² = 0,891`, `PR-AUC = 0,978`, `ACI Cov = 88,7%`).
  4. Uji Stres Pergeseran Distribusi Iklim (*La Nina 2020–2022* menuju *El Nino Ekstrem 2023*).
- **Lingkungan Komputasi Terukur:** CPU-only tanpa GPU pada `13th Gen Intel(R) Core(TM) i5-13420H` (8 core fisik / 12 thread logis), `RAM 15,7 GB`, `Python 3.11.9`, `LightGBM 4.7.0`, `scikit-learn 1.9.0` (ukuran bundel model `3,61 MB`, median latensi inferensi tunggal `6,73 ms`, P95 `9,70 ms`).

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
