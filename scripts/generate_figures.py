import os, json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

BASE_DIR = r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026"
DATA_DIR = os.path.join(BASE_DIR, "data")
FIG_DIR = os.path.join(BASE_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "DejaVu Sans"],
    "font.size": 9.5,
    "axes.titlesize": 10.4,
    "axes.titleweight": "bold",
    "axes.labelsize": 9.4,
    "axes.edgecolor": "#111111",
    "axes.linewidth": 0.9,
    "xtick.color": "#111111",
    "ytick.color": "#111111",
    "text.color": "#111111",
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
    "savefig.facecolor": "#FFFFFF",
    "savefig.dpi": 300,
    "axes.grid": True,
    "grid.color": "#D4D4D4",
    "grid.linestyle": "--",
    "grid.linewidth": 0.6,
    "grid.alpha": 0.85,
})

with open(os.path.join(DATA_DIR, "agricp_results.json"), "r", encoding="utf-8") as f:
    RES = json.load(f)

PRED_DF = pd.read_csv(os.path.join(DATA_DIR, "agricp_test_predictions_2024_2025.csv"))

# ------------------------------------------------------------------
# FIGURE 1: Strict Academic Monochrome Architecture Diagram (Updated for Purged Split, Proxy FAO-56, Offline-First Sync)
# ------------------------------------------------------------------
def make_fig1():
    fig, ax = plt.subplots(figsize=(9.5, 5.7))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 65)
    ax.axis("off")

    def draw_box(x, y, w, h, header, body_lines, header_fill="#EFEFEF"):
        rect = patches.Rectangle((x, y), w, h, linewidth=1.1, edgecolor="#111111", facecolor="#FFFFFF")
        ax.add_patch(rect)
        hh = 4.2
        hrect = patches.Rectangle((x, y + h - hh), w, hh, linewidth=1.1, edgecolor="#111111", facecolor=header_fill)
        ax.add_patch(hrect)
        ax.text(x + w / 2, y + h - hh / 2, header, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#111111")
        n_l = len(body_lines)
        usable_h = h - hh - 1.2
        step = usable_h / max(1, n_l)
        for i, line in enumerate(body_lines):
            ly = y + h - hh - 0.8 - (i + 0.5) * step
            ax.text(x + 1.3, ly, line, ha="left", va="center", fontsize=7.9, color="#111111")

    def arrow(x1, y1, x2, y2, label=None, lx=None, ly=None):
        ax.annotate(
            "", xy=(x2, y2), xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.1, mutation_scale=11)
        )
        if label:
            tx = lx if lx is not None else (x1 + x2) / 2
            ty = ly if ly is not None else (y1 + y2) / 2
            ax.text(tx, ty, label, ha="center", va="center", fontsize=7.5, style="italic",
                    bbox=dict(boxstyle="square,pad=0.2", facecolor="#FFFFFF", edgecolor="none"))

    draw_box(2, 48.5, 44, 14.0, "TAHAP 1: SINKRONISASI DATA TERBUKA (< 50 KB)", [
        "- Latih/Arsip: ERA5-Land (2015-2025, 5 latih + 3 uji baru)",
        "- Operasi harian BPP: BMKG/ECMWF IFS + penakar lokal",
        "- Fallback tunda > 3 hari: beku alpha_t & eskalasi Zona 3"
    ])

    draw_box(54, 48.5, 44, 14.0, "TAHAP 2: PROKSI NERACA AIR FISIKA FAO-56", [
        "- Estimasi proksi defisit akar Dr,t (bukan sensor lapangan)",
        "- Parameter standar TAW=100 mm, RAW=45 mm (+ uji sensitivitas)",
        "- 31 fitur spasial-invarian (<= t, tanpa lat/lon) + jeda 7 hari"
    ])
    arrow(46, 55.5, 54, 55.5)

    cb = RES["compute_benchmark"]
    draw_box(54, 26.2, 44, 15.8, "TAHAP 3: MESIN LIGHTGBM H+7 (PURGED SPLIT)", [
        "- Regresi kuantil: titik & pita [q0,05; q0,95] proksi Dr,t+7",
        "- Klasifikasi stres kritis (Dr,t+7 > 45 mm) + Kalibrasi Platt",
        f"- Inferensi luring CPU lokal ({cb['bundle_size_mb']:.2f} MB, median {cb['single_inference_median_ms']:.2f} ms)"
    ])
    arrow(76, 48.5, 76, 42.0, label="31 Fitur Fisika-Iklim", lx=85.5, ly=45.2)

    draw_box(2, 26.2, 44, 15.8, "TAHAP 4: KALIBRASI CONFORMAL ADAPTIF (LOKAL)", [
        "- Regresi: Delayed ACI-CQR (umpan balik kausal tunda 7 hari)",
        "  memperbarui alpha_t lokal dari cuaca aktual 7 hari terakhir",
        "- Klasifikasi: Mondrian Conformal (target cakupan 95% per",
        "  kelas Aman dan Siaga; adaptif lintas wilayah & El Nino)"
    ])
    arrow(54, 34.1, 46, 34.1)

    draw_box(2, 2.5, 29.5, 14.2, "ZONA 1: AMAN {0}", [
        "- Proksi Dr,t+7 diprediksi <= 45 mm",
        "- Tunda pompa / buka pintu irigasi",
        "- Efisiensi air & biaya BBM petani"
    ], header_fill="#F5F5F5")

    draw_box(35.25, 2.5, 29.5, 14.2, "ZONA 2: SIAGA IRIGASI {1}", [
        "- Proksi Dr,t+7 diprediksi > 45 mm",
        "- Jadwalkan giliran air P3A / AWD",
        "  dalam jendela taktis 7 hari"
    ], header_fill="#E2E2E2")

    draw_box(68.5, 2.5, 29.5, 14.2, "ZONA 3: VERIFIKASI PPL {0, 1}", [
        "- Ketidakpastian model melampaui",
        "  ambang conformal (model abstensi)",
        "- Eskalasi cek fisik petak oleh PPL"
    ], header_fill="#D2D2D2")

    ax.plot([24, 24], [26.2, 23.0], color="#111111", lw=1.1)
    ax.plot([24, 50.0], [23.0, 23.0], color="#111111", lw=1.1)
    ax.plot([50.0, 50.0], [23.0, 19.6], color="#111111", lw=1.1)
    ax.plot([16.75, 83.25], [19.6, 19.6], color="#111111", lw=1.1)
    arrow(16.75, 19.6, 16.75, 16.7)
    arrow(50.0, 19.6, 50.0, 16.7)
    arrow(83.25, 19.6, 83.25, 16.7)
    ax.text(50.0, 21.4, "Protokol Keputusan Taktis 3-Zona Berbasis Kalibrasi Conformal (Distribusi BPP ke Gapoktan)",
            ha="center", va="center", fontsize=7.9, fontweight="bold",
            bbox=dict(boxstyle="square,pad=0.25", facecolor="#FFFFFF", edgecolor="none"))

    plt.tight_layout(pad=0.3)
    plt.savefig(os.path.join(FIG_DIR, "fig1_arsitektur_agricp.png"), dpi=300, bbox_inches="tight")
    plt.close()

# ------------------------------------------------------------------
# FIGURE 2: Model Benchmark & Physics Feature Ablation
# ------------------------------------------------------------------
def make_fig2():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.2))
    reg_order = [
        ("Persistensi", "Persistensi"),
        ("Ridge Regression", "Ridge"),
        ("MLP Neural Net", "MLP"),
        ("Random Forest", "Random\nForest"),
        ("LGB Raw Weather", "LightGBM\n(Tanpa\nFAO-56)"),
        ("AGRI-CP (LightGBM)", "AGRI-CP\n(Lengkap)"),
    ]
    labels_a, vals_a, err_lo, err_hi = [], [], [], []
    for key, lbl in reg_order:
        labels_a.append(lbl)
        if key == "LGB Raw Weather":
            vals_a.append(RES["ablation"]["reg_raw_weather"]["MAE"])
            err_lo.append(0.0); err_hi.append(0.0)
        else:
            d = RES["regression_models"][key]
            vals_a.append(d["MAE"])
            err_lo.append(d["MAE"] - d["MAE_ci95"][0])
            err_hi.append(d["MAE_ci95"][1] - d["MAE"])

    x_a = np.arange(len(labels_a))
    fills = ["#FFFFFF", "#E6E6E6", "#CCCCCC", "#B3B3B3", "#FFFFFF", "#2B2B2B"]
    hatches = ["", "", "", "", "///", ""]
    bars = ax1.bar(x_a, vals_a, width=0.56, color=fills, edgecolor="#111111", linewidth=0.9, zorder=3)
    for b, h in zip(bars, hatches):
        if h: b.set_hatch(h)
    ax1.errorbar(x_a, vals_a, yerr=[err_lo, err_hi], fmt="none", ecolor="#111111", elinewidth=1.0, capsize=3.5, zorder=4)
    for i, v in enumerate(vals_a):
        ax1.text(i, v + err_hi[i] + 0.35, f"{v:.2f}", ha="center", va="bottom", fontsize=8.2,
                 fontweight="bold" if i == len(vals_a) - 1 else "normal")
    ax1.set_xticks(x_a); ax1.set_xticklabels(labels_a, fontsize=8.0)
    ax1.set_ylabel("MAE Proksi Defisit Air H+7 (mm)")
    ax1.set_title("(a) Galat Regresi H+7 & Uji Ablasi (Purged Split, 95% CI)")
    ax1.set_ylim(0, max(vals_a) * 1.24)
    ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False)

    cls_order = [
        ("Persistensi", "Persistensi"),
        ("Logistic Regression", "Regresi\nLogistik"),
        ("MLP Neural Net", "MLP"),
        ("Random Forest", "Random\nForest"),
        ("LightGBM (Uncalibrated)", "LightGBM\n(Mentah)"),
        ("AGRI-CP (Calibrated LightGBM)", "AGRI-CP\n(Terkalibrasi)"),
    ]
    labels_b = [x[1] for x in cls_order]
    pr_vals = [RES["classification_models"][k]["PR_AUC"] for k, _ in cls_order]
    f1_vals = [RES["classification_models"][k]["F1"] for k, _ in cls_order]

    x_b = np.arange(len(labels_b))
    w = 0.36
    ax2.bar(x_b - w / 2, pr_vals, width=w, color="#2B2B2B", edgecolor="#111111", linewidth=0.9, label="PR-AUC", zorder=3)
    ax2.bar(x_b + w / 2, f1_vals, width=w, color="#D9D9D9", edgecolor="#111111", linewidth=0.9, hatch="...", label="F1-Score", zorder=3)
    for i in range(len(labels_b)):
        ax2.text(x_b[i] - w / 2, pr_vals[i] + 0.011, f"{pr_vals[i]:.3f}", ha="center", va="bottom", fontsize=7.0, fontweight="bold")
        ax2.text(x_b[i] + w / 2 + 0.03, f1_vals[i] + 0.008, f"{f1_vals[i]:.3f}", ha="center", va="bottom", fontsize=6.9,
                 bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none", alpha=0.85))
    ax2.set_xticks(x_b); ax2.set_xticklabels(labels_b, fontsize=7.9)
    ax2.set_ylabel("Skor Performa Klasifikasi (0 - 1)")
    ax2.set_ylim(0.75, 1.05)
    ax2.set_title("(b) Performa Deteksi Stres Air Kritis H+7 (Dr > 45 mm)")
    ax2.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor="#111111", fontsize=8.0)
    ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False)

    plt.tight_layout(w_pad=2.2)
    plt.savefig(os.path.join(FIG_DIR, "fig2_benchmark_model_dan_ablasi.png"), dpi=300, bbox_inches="tight")
    plt.close()

# ------------------------------------------------------------------
# FIGURE 3: Temporal Prediction Interval (Lamongan) + Seasonal Coverage Stability
# ------------------------------------------------------------------
def make_fig3():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.0, 4.1), gridspec_kw={"width_ratios": [1.45, 1.0]})

    sub = PRED_DF[PRED_DF["location"] == "Lamongan"].sort_values("time").copy()
    sub["dt"] = pd.to_datetime(sub["time"])
    ax1.fill_between(sub["dt"], sub["qlo_aci"], sub["qhi_aci"], color="#D9D9D9", alpha=0.85, label="Interval 90% AGRI-CP (Delayed ACI)")
    ax1.plot(sub["dt"], sub["target_dr_h7"], color="#111111", lw=1.1, label="Proksi Aktual FAO-56 (Dr,t+7)")
    ax1.plot(sub["dt"], sub["pred_point"], color="#555555", lw=0.95, ls="--", label="Prediksi Titik LightGBM")
    ax1.axhline(45.0, color="#111111", lw=0.9, ls=":", label="Ambang Kritis RAW (45 mm)")

    ax1.set_ylabel("Proksi Defisit Air Zona Akar H+7 (mm)")
    ax1.set_xlabel("Periode Uji Out-of-Sample (2024-2025)")
    ax1.set_title("(a) Deret Waktu Prediksi & Interval 90% di Lamongan (Jatim)")
    ax1.set_ylim(-2, 108)
    ax1.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#111111", fontsize=7.5)
    ax1.tick_params(axis="x", labelsize=8.0, rotation=20)
    ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False)

    seasons = ["Hujan (DJFM)", "Peralihan (AM/ON)", "Kemarau (JJAS)"]
    s_labels = ["Hujan\n(DJFM)", "Peralihan\n(AM/ON)", "Kemarau\n(JJAS)"]
    methods = [
        ("Raw Quantile LightGBM", "Raw Quantile", "#FFFFFF", "///"),
        ("Static CQR (Split)", "Static CQR", "#BFBFBF", ""),
        ("AGRI-CP (Delayed ACI-CQR)", "AGRI-CP (ACI)", "#262626", ""),
    ]
    x = np.arange(len(seasons)); w = 0.25
    ax2.axhline(90.0, color="#111111", lw=1.1, ls="--", zorder=2, label="Target Nominal (90%)")
    for idx, (m_key, m_lbl, col, hatch) in enumerate(methods):
        vals = [RES["conformal_regression"][m_key]["seasonal"][s]["coverage"] * 100.0 for s in seasons]
        bars = ax2.bar(x + (idx - 1) * w, vals, width=w, color=col, edgecolor="#111111", linewidth=0.85, label=m_lbl, zorder=3)
        if hatch:
            for b in bars: b.set_hatch(hatch)
        for i, v in enumerate(vals):
            if idx == 2 and abs(v - 90.0) < 2.2:
                ax2.text(x[i] + (idx - 1) * w, v - 2.3, f"{v:.1f}", ha="center", va="top", fontsize=7.3,
                         fontweight="bold", color="#FFFFFF", zorder=5)
            else:
                ax2.text(x[i] + (idx - 1) * w, v + 0.9, f"{v:.1f}", ha="center", va="bottom", fontsize=7.3,
                         fontweight="bold" if idx == 2 else "normal", zorder=5,
                         bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none", alpha=0.85))
    ax2.set_xticks(x); ax2.set_xticklabels(s_labels, fontsize=8.5)
    ax2.set_ylabel("Cakupan Empiris Interval (%)")
    ax2.set_ylim(65, 102)
    ax2.set_title("(b) Stabilitas Cakupan Lintas Musim")
    ax2.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor="#111111", fontsize=7.5)
    ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False)

    plt.tight_layout(w_pad=1.8)
    plt.savefig(os.path.join(FIG_DIR, "fig3_dinamika_aci_cqr.png"), dpi=300, bbox_inches="tight")
    plt.close()

# ------------------------------------------------------------------
# FIGURE 4: Regional Generalization (5 Seen) + 3-Zone Selective Accuracy Gain
# ------------------------------------------------------------------
def make_fig4():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.0, 4.1))
    locs = ["Indramayu", "Grobogan", "Lamongan", "Jember", "Pinrang"]
    loc_lbls = ["Indramayu\n(Jabar)", "Grobogan\n(Jateng)", "Lamongan\n(Jatim)", "Jember\n(Jatim)", "Pinrang\n(Sulsel)"]
    maes = [RES["regional_performance"][l]["MAE_mm"] for l in locs]
    covs = [RES["regional_performance"][l]["ACI_coverage"] * 100.0 for l in locs]

    x = np.arange(len(locs))
    ax1.bar(x, maes, width=0.50, color="#D9D9D9", edgecolor="#111111", linewidth=0.9, label="MAE Regresi (mm)", zorder=3)
    for i, v in enumerate(maes):
        ax1.text(i, v - 0.85, f"{v:.2f}", ha="center", va="top", fontsize=8.0, fontweight="bold", color="#111111", zorder=4)
    ax1.set_xticks(x); ax1.set_xticklabels(loc_lbls, fontsize=8.1)
    ax1.set_ylabel("MAE Proksi Defisit Air H+7 (mm)")
    ax1.set_ylim(0, 16.5)
    ax1.set_title("(a) Evaluasi 5 Sentra Lumbung Padi (Data Uji 2024-2025)")
    ax1.spines["top"].set_visible(False)

    ax1_r = ax1.twinx()
    ax1_r.plot(x, covs, color="#111111", marker="s", markersize=5.5, lw=1.35, label="Cakupan ACI (%)", zorder=5)
    ax1_r.axhline(90.0, color="#555555", ls=":", lw=1.0, zorder=2)
    for i, c in enumerate(covs):
        ax1_r.text(i, c + 1.3, f"{c:.1f}%", ha="center", va="bottom", fontsize=7.8, fontweight="bold",
                   bbox=dict(boxstyle="square,pad=0.08", facecolor="#FFFFFF", edgecolor="none", alpha=0.85), zorder=6)
    ax1_r.set_ylabel("Cakupan Empiris ACI (%)")
    ax1_r.set_ylim(55, 102); ax1_r.grid(False); ax1_r.spines["top"].set_visible(False)
    h1, l1 = ax1.get_legend_handles_labels(); h2, l2 = ax1_r.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="lower left", frameon=True, facecolor="#FFFFFF", edgecolor="#111111", fontsize=7.6)

    sc = RES["selective_conformal"]
    z_labels = ["Zona 1:\nAman", "Zona 2:\nSiaga Irigasi", "Zona 3:\nVerifikasi PPL"]
    z_pcts = [sc["pct_aman"] * 100.0, sc["pct_siaga"] * 100.0, sc["pct_abstain_verifikasi"] * 100.0]
    z_cols = ["#FFFFFF", "#2B2B2B", "#BFBFBF"]; z_hatches = ["", "", "///"]
    xb = np.arange(3)
    zb = ax2.bar(xb, z_pcts, width=0.50, color=z_cols, edgecolor="#111111", linewidth=0.95, zorder=3)
    for b, h in zip(zb, z_hatches):
        if h: b.set_hatch(h)
    for i, v in enumerate(z_pcts):
        ax2.text(i, v + 1.4, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax2.set_xticks(xb); ax2.set_xticklabels(z_labels, fontsize=8.4)
    ax2.set_ylabel("Proporsi Hari Uji 2024-2025 (%)")
    ax2.set_ylim(0, max(z_pcts) * 1.34)
    ax2.set_title("(b) Distribusi Protokol Keputusan 3-Zona Selektif")
    ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False)

    note = (
        f"Akurasi Klasifikasi Titik: {sc['overall_point_accuracy']*100:.2f}%\n"
        f"Akurasi Keputusan Tegas (Z1+Z2): {sc['decisive_singleton_accuracy']*100:.2f}%\n"
        f"Reduksi Laju Galat Keputusan: -{sc['error_rate_reduction_pct']:.1f}%"
    )
    ax2.text(0.97, 0.95, note, transform=ax2.transAxes, ha="right", va="top", fontsize=7.8,
             bbox=dict(boxstyle="square,pad=0.4", facecolor="#FFFFFF", edgecolor="#111111", lw=0.85))

    plt.tight_layout(w_pad=2.0)
    plt.savefig(os.path.join(FIG_DIR, "fig4_evaluasi_regional_dan_zona.png"), dpi=300, bbox_inches="tight")
    plt.close()

# ------------------------------------------------------------------
# FIGURE 5 (NEW - POIN 5 & POIN 6): Zero-Shot Unseen Regions + El Nino 2023 Stress Test
# ------------------------------------------------------------------
def make_fig5():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.1))

    # Panel A: Zero-Shot Spatial Transfer on 3 Unseen Regions (Ngawi, Karawang, Lampung Tengah)
    zs = RES["zero_shot_unseen"]["by_location"]
    u_locs = ["Ngawi", "Karawang", "Lampung Tengah"]
    u_lbls = ["Ngawi\n(Jatim - Baru)", "Karawang\n(Jabar - Baru)", "Lampung Tengah\n(Sumatera - Baru)"]
    x = np.arange(3); w = 0.25
    ax1.axhline(90.0, color="#111111", lw=1.1, ls="--", zorder=2, label="Target Nominal (90%)")

    series_u = [
        ("Raw_coverage", "Raw Quantile (Beku)", "#FFFFFF", "///"),
        ("Static_CQR_coverage", "Static CQR (Beku)", "#BFBFBF", ""),
        ("ACI_coverage", "Delayed ACI-CQR (Adaptasi Daring)", "#262626", ""),
    ]
    for idx, (k, lbl, col, hatch) in enumerate(series_u):
        vals = [zs[l][k] * 100.0 for l in u_locs]
        bars = ax1.bar(x + (idx - 1) * w, vals, width=w, color=col, edgecolor="#111111", linewidth=0.85, label=lbl, zorder=3)
        if hatch:
            for b in bars: b.set_hatch(hatch)
        for i, v in enumerate(vals):
            if idx == 2 and abs(v - 90.0) < 2.8:
                ax1.text(x[i] + (idx - 1) * w, v - 2.3, f"{v:.1f}", ha="center", va="top", fontsize=7.3,
                         fontweight="bold", color="#FFFFFF", zorder=5)
            else:
                ax1.text(x[i] + (idx - 1) * w, v + 0.9, f"{v:.1f}", ha="center", va="bottom", fontsize=7.3,
                         fontweight="bold" if idx == 2 else "normal", zorder=5,
                         bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none", alpha=0.85))
    ax1.set_xticks(x); ax1.set_xticklabels(u_lbls, fontsize=8.2)
    ax1.set_ylabel("Cakupan Empiris Interval (%)")
    ax1.set_ylim(58, 102)
    ax1.set_title("(a) Transfer Zero-Shot pada 3 Wilayah Baru (Unseen)")
    ax1.legend(loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor="#111111", fontsize=7.4)
    ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False)

    # Panel B: El Nino 2023 Regime-Shift Stress Test (Calibrate La Nina 2020-2022 -> Test El Nino 2023)
    st = RES["stress_test_shift"]
    metrics_b = [
        ("overall_2023_coverage", "Cakupan Total\nEl Nino 2023"),
        ("peak_elnino_jjason_coverage", "Puncak Kemarau\n(Jun-Okt 2023)"),
        ("worst_90d_coverage", "Jendela Terburuk\n90 Hari Berturut"),
    ]
    xb = np.arange(3)
    ax2.axhline(90.0, color="#111111", lw=1.1, ls="--", zorder=2, label="Target Nominal (90%)")
    m_list = [
        ("Raw Quantile", "Raw Quantile", "#FFFFFF", "///"),
        ("Static CQR", "Static CQR", "#BFBFBF", ""),
        ("Delayed ACI-CQR", "Delayed ACI-CQR", "#262626", ""),
    ]
    for idx, (m_key, m_lbl, col, hatch) in enumerate(m_list):
        vals = [st[m_key][mk] * 100.0 for mk, _ in metrics_b]
        bars = ax2.bar(xb + (idx - 1) * w, vals, width=w, color=col, edgecolor="#111111", linewidth=0.85, label=m_lbl, zorder=3)
        if hatch:
            for b in bars: b.set_hatch(hatch)
        for i, v in enumerate(vals):
            if idx == 2 and abs(v - 90.0) < 2.5:
                ax2.text(xb[i] + (idx - 1) * w, v - 2.6, f"{v:.1f}", ha="center", va="top", fontsize=7.3,
                         fontweight="bold", color="#FFFFFF", zorder=5)
            else:
                ax2.text(xb[i] + (idx - 1) * w, v + 1.1, f"{v:.1f}", ha="center", va="bottom", fontsize=7.3,
                         fontweight="bold" if idx == 2 else "normal", zorder=5,
                         bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none", alpha=0.85))
    ax2.set_xticks(xb); ax2.set_xticklabels([x[1] for x in metrics_b], fontsize=8.2)
    ax2.set_ylabel("Cakupan Empiris Interval (%)")
    ax2.set_ylim(30, 104)
    ax2.set_title("(b) Uji Stres Shift: Kalibrasi La Nina -> Uji El Nino 2023")
    ax2.legend(loc="lower left", frameon=True, facecolor="#FFFFFF", edgecolor="#111111", fontsize=7.4)
    ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False)

    plt.tight_layout(w_pad=2.0)
    plt.savefig(os.path.join(FIG_DIR, "fig5_zeroshot_dan_stres_elnino.png"), dpi=300, bbox_inches="tight")
    plt.close()

if __name__ == "__main__":
    make_fig1()
    make_fig2()
    make_fig3()
    make_fig4()
    make_fig5()
    print("Generated all 5 visually clean monochrome 300 DPI figures.")
