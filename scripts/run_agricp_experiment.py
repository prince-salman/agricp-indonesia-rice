import os, sys, time, json, pickle, warnings, platform
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.neural_network import MLPRegressor, MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    mean_absolute_error, root_mean_squared_error, r2_score,
    roc_auc_score, average_precision_score, f1_score,
    precision_score, recall_score, brier_score_loss, accuracy_score
)
import lightgbm as lgb

warnings.filterwarnings("ignore")
np.random.seed(42)

BASE_DIR = r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026"
DATA_PATH = os.path.join(BASE_DIR, "data", "lumbung_padi_era5_2015_2025.csv")
UNSEEN_PATH = os.path.join(BASE_DIR, "data", "unseen_lumbung_padi_era5_2015_2025.csv")
OUT_DIR = os.path.join(BASE_DIR, "data")

# ------------------------------------------------------------------
# 1. Physics-Agronomic FAO-56 Root-Zone Water Balance Proxy
# ------------------------------------------------------------------
def compute_fao56_balance(df_loc, kc=1.05, taw=100.0, p_frac=0.45, eff_rain_ratio=0.80):
    """
    Deterministic FAO-56 daily root-zone soil water depletion proxy (Pereira et al., 2020).
    NOTE: Dr,t is a physics-based water balance proxy, NOT direct in-situ soil sensor measurement.
    """
    df = df_loc.sort_values("time").reset_index(drop=True).copy()
    raw = p_frac * taw
    n = len(df)
    dr = np.zeros(n, dtype=float)
    ks = np.ones(n, dtype=float)
    etc_adj = np.zeros(n, dtype=float)
    pe = eff_rain_ratio * df["precipitation_sum"].values
    et0 = df["et0_fao_evapotranspiration"].values
    etc_pot = kc * et0

    dr[0] = 10.0
    ks[0] = 1.0
    etc_adj[0] = etc_pot[0]

    for i in range(1, n):
        ks_prev = 1.0 if dr[i - 1] <= raw else max(0.0, (taw - dr[i - 1]) / (taw - raw))
        ks[i - 1] = ks_prev
        etc_a = etc_pot[i] * ks_prev
        etc_adj[i] = etc_a
        dr_next = dr[i - 1] + etc_a - pe[i]
        dr[i] = min(taw, max(0.0, dr_next))

    ks[-1] = 1.0 if dr[-1] <= raw else max(0.0, (taw - dr[-1]) / (taw - raw))
    df["pe_mm"] = pe
    df["etc_pot_mm"] = etc_pot
    df["etc_adj_mm"] = etc_adj
    df["dr_mm"] = dr
    df["ks_stress"] = ks
    df["net_wb_mm"] = pe - etc_pot

    t_mean = df["temperature_2m_mean"].values
    t_dew = df["dew_point_2m_mean"].values
    es = 0.6108 * np.exp((17.27 * t_mean) / (t_mean + 237.3))
    ea = 0.6108 * np.exp((17.27 * t_dew) / (t_dew + 237.3))
    df["vpd_kpa"] = np.maximum(0.0, es - ea)
    df["dtr_c"] = df["temperature_2m_max"] - df["temperature_2m_min"]

    df["precip_3d"] = df["precipitation_sum"].rolling(3).sum()
    df["precip_7d"] = df["precipitation_sum"].rolling(7).sum()
    df["precip_14d"] = df["precipitation_sum"].rolling(14).sum()
    df["precip_30d"] = df["precipitation_sum"].rolling(30).sum()
    df["et0_7d"] = df["et0_fao_evapotranspiration"].rolling(7).sum()
    df["et0_14d"] = df["et0_fao_evapotranspiration"].rolling(14).sum()
    df["net_wb_7d"] = df["net_wb_mm"].rolling(7).sum()
    df["net_wb_14d"] = df["net_wb_mm"].rolling(14).sum()
    df["dr_lag3"] = df["dr_mm"].shift(3)
    df["dr_lag7"] = df["dr_mm"].shift(7)
    df["dr_diff_3d"] = df["dr_mm"] - df["dr_lag3"]
    df["dr_diff_7d"] = df["dr_mm"] - df["dr_lag7"]
    df["vpd_7d_mean"] = df["vpd_kpa"].rolling(7).mean()

    cdd = np.zeros(n, dtype=float)
    cnt = 0
    for i, p_val in enumerate(df["precipitation_sum"].values):
        cnt = cnt + 1 if p_val < 1.0 else 0
        cdd[i] = cnt
    df["cdd_days"] = cdd

    dt = pd.to_datetime(df["time"])
    df["dt"] = dt
    df["year"] = dt.dt.year
    df["month"] = dt.dt.month
    doy = dt.dt.dayofyear
    df["doy_sin"] = np.sin(2.0 * np.pi * doy / 365.25)
    df["doy_cos"] = np.cos(2.0 * np.pi * doy / 365.25)

    df["target_dr_h7"] = df["dr_mm"].shift(-7)
    df["target_date_h7"] = df["dt"].shift(-7)
    df["target_stress_h7"] = (df["target_dr_h7"] > raw).astype(int)
    df["season"] = np.where(df["month"].isin([12, 1, 2, 3]), "Hujan (DJFM)",
                   np.where(df["month"].isin([6, 7, 8, 9]), "Kemarau (JJAS)", "Peralihan (AM/ON)"))
    return df

def prepare_all_locations(raw_df, kc=1.05, taw=100.0, p_frac=0.45):
    processed = []
    for loc in sorted(raw_df["location"].unique()):
        sub = raw_df[raw_df["location"] == loc].copy()
        processed.append(compute_fao56_balance(sub, kc=kc, taw=taw, p_frac=p_frac))
    df = pd.concat(processed, ignore_index=True)
    df = df.dropna(subset=["dr_lag7", "precip_30d", "target_dr_h7"]).reset_index(drop=True)
    return df

# Spatially invariant physics-climate feature sets (NO raw lat/lon memorization -> strong zero-shot transfer!)
RAW_FEATURES = [
    "precipitation_sum", "precipitation_hours",
    "temperature_2m_max", "temperature_2m_min", "temperature_2m_mean",
    "dew_point_2m_mean", "relative_humidity_2m_mean", "pressure_msl_mean",
    "wind_speed_10m_max", "shortwave_radiation_sum",
    "doy_sin", "doy_cos", "elevation_m"
]
FULL_FEATURES = RAW_FEATURES + [
    "et0_fao_evapotranspiration", "dr_mm", "ks_stress", "net_wb_mm",
    "vpd_kpa", "dtr_c", "precip_3d", "precip_7d", "precip_14d", "precip_30d",
    "et0_7d", "et0_14d", "net_wb_7d", "net_wb_14d",
    "dr_diff_3d", "dr_diff_7d", "vpd_7d_mean", "cdd_days"
]

# ------------------------------------------------------------------
# 2. Utilities: Calibration, Bootstrap CI, Winkler, Delayed ACI
# ------------------------------------------------------------------
def compute_ece(y_true, y_prob, n_bins=10):
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        mask = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if mask.sum() > 0:
            ece += (mask.sum() / n) * abs(y_true[mask].mean() - y_prob[mask].mean())
    return float(ece)

def moving_block_bootstrap_ci(df_meta, y_true, y_pred, metric_fn, block_len=14, n_boot=1000, seed=42):
    """
    Per-location Moving Block Bootstrap (Kunsch, 1989) to preserve daily temporal autocorrelation
    in soil water deficit time series across non-overlapping contiguous blocks of length `block_len`.
    """
    rng = np.random.default_rng(seed)
    loc_orders = []
    for loc in sorted(df_meta["location"].unique()):
        m = (df_meta["location"] == loc).values
        idxs = np.where(m)[0]
        order = np.argsort(df_meta.loc[m, "time"].values)
        loc_orders.append(idxs[order])

    vals = []
    for _ in range(n_boot):
        boot_idx_parts = []
        for seq in loc_orders:
            L = len(seq)
            n_blocks = int(np.ceil(L / block_len))
            max_start = max(1, L - block_len + 1)
            starts = rng.integers(0, max_start, size=n_blocks)
            sampled = np.concatenate([seq[s : s + block_len] for s in starts])[:L]
            boot_idx_parts.append(sampled)
        idx = np.concatenate(boot_idx_parts)
        try:
            vals.append(metric_fn(y_true[idx], y_pred[idx]))
        except Exception:
            continue
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))

def fit_agricp_suite(X_tr, y_tr_reg, y_tr_cls, X_ca, y_ca_cls, alpha=0.10):
    """
    Shared model factory & Platt calibrator used IDENTICALLY in both Main Experiment
    and FAO-56 Sensitivity Analysis so baseline sensitivity row matches main results exactly.
    """
    eps = 1e-6
    t0 = time.perf_counter()
    m_point = lgb.LGBMRegressor(
        n_estimators=400, learning_rate=0.04, num_leaves=31,
        colsample_bytree=0.85, subsample=0.85, min_child_samples=25,
        random_state=42, verbose=-1
    ).fit(X_tr, y_tr_reg)
    train_time_s = time.perf_counter() - t0

    m_qlo = lgb.LGBMRegressor(
        objective="quantile", alpha=alpha / 2, n_estimators=350, learning_rate=0.04,
        num_leaves=31, colsample_bytree=0.85, subsample=0.85, min_child_samples=25,
        random_state=42, verbose=-1
    ).fit(X_tr, y_tr_reg)

    m_qhi = lgb.LGBMRegressor(
        objective="quantile", alpha=1.0 - alpha / 2, n_estimators=350, learning_rate=0.04,
        num_leaves=31, colsample_bytree=0.85, subsample=0.85, min_child_samples=25,
        random_state=42, verbose=-1
    ).fit(X_tr, y_tr_reg)

    m_cls = lgb.LGBMClassifier(
        n_estimators=300, learning_rate=0.03, num_leaves=23, max_depth=6,
        reg_alpha=1.0, reg_lambda=5.0, colsample_bytree=0.80, subsample=0.80,
        min_child_samples=40, random_state=42, verbose=-1
    ).fit(X_tr, y_tr_cls)

    p_ca_raw = m_cls.predict_proba(X_ca)[:, 1]
    logit_ca = np.log(np.clip(p_ca_raw, eps, 1 - eps) / (1 - np.clip(p_ca_raw, eps, 1 - eps))).reshape(-1, 1)
    platt = LogisticRegression(C=1e6).fit(logit_ca, y_ca_cls)
    return m_point, m_qlo, m_qhi, m_cls, platt, train_time_s

def winkler_score(y_true, lo, hi, alpha=0.10):
    width = hi - lo
    pen_lo = (2.0 / alpha) * np.maximum(0.0, lo - y_true)
    pen_hi = (2.0 / alpha) * np.maximum(0.0, y_true - hi)
    return float(np.mean(width + pen_lo + pen_hi))

def run_delayed_aci(test_df, te_lo_raw, te_hi_raw, y_te_reg, cal_scores_global, cal_df=None,
                    alpha=0.10, gamma=0.025, taw=100.0, delay=7):
    """
    Strictly causal Delayed Adaptive Conformal Inference (Gibbs & Candes, 2021)
    with 7-day real-world observation delay. Works for both seen and unseen (zero-shot) regions!
    """
    aci_lo = np.zeros(len(test_df))
    aci_hi = np.zeros(len(test_df))
    aci_alpha = np.zeros(len(test_df))

    for loc in sorted(test_df["location"].unique()):
        mask = (test_df["location"] == loc).values
        idxs = np.where(mask)[0]
        order = np.argsort(test_df.loc[mask, "time"].values)
        idxs = idxs[order]

        if cal_df is not None and (cal_df["location"] == loc).any():
            score_window = list(cal_scores_global[(cal_df["location"] == loc).values][-365:])
        else:
            # Zero-shot unseen region: initialize rolling buffer from global calibration distribution
            score_window = list(cal_scores_global[-365:])

        alpha_t = alpha
        pending_errs, pending_scores = {}, {}

        for step, gi in enumerate(idxs):
            if (step - delay) in pending_errs:
                err_obs = pending_errs.pop(step - delay)
                sc_obs = pending_scores.pop(step - delay)
                score_window.append(sc_obs)
                if len(score_window) > 365:
                    score_window.pop(0)
                alpha_t = float(np.clip(alpha_t + gamma * (alpha - err_obs), 0.005, 0.50))

            q_dyn = float(np.quantile(score_window, np.clip(1.0 - alpha_t, 0.0, 1.0)))
            lo_i = max(0.0, te_lo_raw[gi] - q_dyn)
            hi_i = min(taw, te_hi_raw[gi] + q_dyn)
            aci_lo[gi] = lo_i
            aci_hi[gi] = hi_i
            aci_alpha[gi] = alpha_t

            yt = y_te_reg[gi]
            err_i = 0.0 if (lo_i <= yt <= hi_i) else 1.0
            sc_i = max(te_lo_raw[gi] - yt, yt - te_hi_raw[gi])
            pending_errs[step] = err_i
            pending_scores[step] = sc_i

    return aci_lo, aci_hi, aci_alpha

def worst_rolling_coverage(test_df, y_true, lo, hi, window=90):
    min_cov = 1.0
    for loc in test_df["location"].unique():
        m = (test_df["location"] == loc).values
        order = np.argsort(test_df.loc[m, "time"].values)
        cov_seq = ((y_true[m][order] >= lo[m][order]) & (y_true[m][order] <= hi[m][order])).astype(float)
        if len(cov_seq) >= window:
            roll = pd.Series(cov_seq).rolling(window).mean().dropna()
            min_cov = min(min_cov, float(roll.min()))
    return float(min_cov)

# ------------------------------------------------------------------
# 3. Main Pipeline
# ------------------------------------------------------------------
def main():
    print("Loading 5-rice-bowl ERA5 dataset + 3 unseen zero-shot regions...")
    raw_df = pd.read_csv(DATA_PATH)
    df = prepare_all_locations(raw_df, kc=1.05, taw=100.0, p_frac=0.45)

    # STRICT TEMPORAL WALK-FORWARD SPLIT WITH 7-DAY PURGE / EMBARGO GAP (ZERO BOUNDARY LEAKAGE!)
    # Train: feature date <= 2021-12-24 -> target date (t+7) <= 2021-12-31
    # Purge 1: 2021-12-25..2021-12-31 (7 days dropped per location = 35 rows)
    # Cal:   2022-01-01 <= feature date <= 2023-12-24 -> target date (t+7) <= 2023-12-31
    # Purge 2: 2023-12-25..2023-12-31 (7 days dropped per location = 35 rows)
    # Test:  feature date >= 2024-01-01
    train_df = df[df["dt"] <= pd.Timestamp("2021-12-24")].copy()
    cal_df   = df[(df["dt"] >= pd.Timestamp("2022-01-01")) & (df["dt"] <= pd.Timestamp("2023-12-24"))].copy()
    test_df  = df[df["dt"] >= pd.Timestamp("2024-01-01")].copy()

    # Programmatic assertion of ZERO boundary leakage!
    assert train_df["target_date_h7"].max() < cal_df["dt"].min(), "LEAKAGE Train->Cal!"
    assert cal_df["target_date_h7"].max() < test_df["dt"].min(), "LEAKAGE Cal->Test!"
    purged_rows = len(df) - (len(train_df) + len(cal_df) + len(test_df))
    print(f"STRICT PURGE VERIFIED! Train={len(train_df)} (max target {train_df['target_date_h7'].max().date()}), "
          f"Cal={len(cal_df)} (max target {cal_df['target_date_h7'].max().date()}), "
          f"Test={len(test_df)} (min date {test_df['dt'].min().date()}), Purged embargo rows={purged_rows}")

    X_tr, y_tr_reg, y_tr_cls = train_df[FULL_FEATURES].values, train_df["target_dr_h7"].values, train_df["target_stress_h7"].values
    X_ca, y_ca_reg, y_ca_cls = cal_df[FULL_FEATURES].values, cal_df["target_dr_h7"].values, cal_df["target_stress_h7"].values
    X_te, y_te_reg, y_te_cls = test_df[FULL_FEATURES].values, test_df["target_dr_h7"].values, test_df["target_stress_h7"].values
    X_tr_raw, X_te_raw = train_df[RAW_FEATURES].values, test_df[RAW_FEATURES].values

    results = {
        "dataset_summary": {
            "total_rows_raw": int(len(raw_df)),
            "total_rows_clean": int(len(df)),
            "purged_embargo_rows": int(purged_rows),
            "train_rows": int(len(train_df)),
            "cal_rows": int(len(cal_df)),
            "test_rows": int(len(test_df)),
            "n_features_raw": len(RAW_FEATURES),
            "n_features_full": len(FULL_FEATURES),
            "locations": sorted(df["location"].unique().tolist()),
            "stress_rate_train": float(y_tr_cls.mean()),
            "stress_rate_cal": float(y_ca_cls.mean()),
            "stress_rate_test": float(y_te_cls.mean()),
            "bootstrap_method": "Moving Block Bootstrap per lokasi (block_len=14 hari, n_boot=1000)",
        },
        "regression_models": {},
        "conformal_regression": {},
        "classification_models": {},
        "selective_conformal": {},
        "ablation": {},
        "regional_performance": {},
        "zero_shot_unseen": {},
        "sensitivity_fao56": {},
        "stress_test_shift": {},
        "compute_benchmark": {},
    }

    # --------------------------------------------------------------
    # TASK 1: REGRESSION BENCHMARK (5 Models + Ablation)
    # --------------------------------------------------------------
    print("\n--- [1] Regression Benchmark (Purged Split, 2024-2025) ---")
    reg_preds = {"Persistensi": test_df["dr_mm"].values}

    ridge = Pipeline([("sc", StandardScaler()), ("m", Ridge(alpha=10.0))]).fit(X_tr, y_tr_reg)
    reg_preds["Ridge Regression"] = np.clip(ridge.predict(X_te), 0.0, 100.0)

    rf_reg = RandomForestRegressor(n_estimators=200, max_depth=14, min_samples_leaf=5, random_state=42, n_jobs=-1).fit(X_tr, y_tr_reg)
    reg_preds["Random Forest"] = np.clip(rf_reg.predict(X_te), 0.0, 100.0)

    mlp_reg = Pipeline([("sc", StandardScaler()), ("m", MLPRegressor(hidden_layer_sizes=(64, 32), max_iter=300, early_stopping=True, random_state=42))]).fit(X_tr, y_tr_reg)
    reg_preds["MLP Neural Net"] = np.clip(mlp_reg.predict(X_te), 0.0, 100.0)

    lgb_raw_reg = lgb.LGBMRegressor(n_estimators=400, learning_rate=0.04, num_leaves=31, colsample_bytree=0.85, subsample=0.85, random_state=42, verbose=-1).fit(X_tr_raw, y_tr_reg)
    pred_raw_reg = np.clip(lgb_raw_reg.predict(X_te_raw), 0.0, 100.0)

    alpha = 0.10
    lgb_point, lgb_qlo, lgb_qhi, lgb_cls, platt, train_time_s = fit_agricp_suite(
        X_tr, y_tr_reg, y_tr_cls, X_ca, y_ca_cls, alpha=alpha
    )
    reg_preds["AGRI-CP (LightGBM)"] = np.clip(lgb_point.predict(X_te), 0.0, 100.0)

    for name, yhat in reg_preds.items():
        mae = mean_absolute_error(y_te_reg, yhat)
        rmse = root_mean_squared_error(y_te_reg, yhat)
        r2 = r2_score(y_te_reg, yhat)
        mae_ci = moving_block_bootstrap_ci(test_df, y_te_reg, yhat, mean_absolute_error, block_len=14, n_boot=1000)
        rmse_ci = moving_block_bootstrap_ci(test_df, y_te_reg, yhat, root_mean_squared_error, block_len=14, n_boot=1000)
        results["regression_models"][name] = {
            "MAE": float(mae), "MAE_ci95": list(mae_ci),
            "RMSE": float(rmse), "RMSE_ci95": list(rmse_ci), "R2": float(r2)
        }
        print(f"  {name:22s} | MAE={mae:.2f} [{mae_ci[0]:.2f},{mae_ci[1]:.2f}] | RMSE={rmse:.2f} | R2={r2:.4f}")

    results["ablation"]["reg_raw_weather"] = {
        "MAE": float(mean_absolute_error(y_te_reg, pred_raw_reg)),
        "RMSE": float(root_mean_squared_error(y_te_reg, pred_raw_reg)),
        "R2": float(r2_score(y_te_reg, pred_raw_reg)),
    }
    print(f"  [Ablation Raw Weather] MAE={results['ablation']['reg_raw_weather']['MAE']:.2f} | RMSE={results['ablation']['reg_raw_weather']['RMSE']:.2f} | R2={results['ablation']['reg_raw_weather']['R2']:.4f}")

    # --------------------------------------------------------------
    # TASK 2: CONFORMAL UNCERTAINTY QUANTIFICATION (Target 90%)
    # --------------------------------------------------------------
    print("\n--- [2] Conformal Uncertainty (Raw Quantile vs Static CQR vs Delayed ACI-CQR) ---")

    ca_lo, ca_hi = np.clip(lgb_qlo.predict(X_ca), 0, 100), np.clip(lgb_qhi.predict(X_ca), 0, 100)
    ca_lo, ca_hi = np.minimum(ca_lo, ca_hi), np.maximum(ca_lo, ca_hi)
    cal_scores = np.maximum(ca_lo - y_ca_reg, y_ca_reg - ca_hi)

    te_lo_raw, te_hi_raw = np.clip(lgb_qlo.predict(X_te), 0, 100), np.clip(lgb_qhi.predict(X_te), 0, 100)
    te_lo_raw, te_hi_raw = np.minimum(te_lo_raw, te_hi_raw), np.maximum(te_lo_raw, te_hi_raw)

    n_cal = len(cal_scores)
    q_static = float(np.quantile(cal_scores, min(1.0, np.ceil((1 - alpha) * (n_cal + 1)) / n_cal)))
    te_lo_cqr, te_hi_cqr = np.clip(te_lo_raw - q_static, 0, 100), np.clip(te_hi_raw + q_static, 0, 100)

    aci_lo, aci_hi, aci_alpha = run_delayed_aci(test_df, te_lo_raw, te_hi_raw, y_te_reg, cal_scores, cal_df=cal_df, alpha=alpha, gamma=0.025)

    test_df["pred_point"] = reg_preds["AGRI-CP (LightGBM)"]
    test_df["qlo_aci"], test_df["qhi_aci"] = aci_lo, aci_hi

    for label, lo, hi in [
        ("Raw Quantile LightGBM", te_lo_raw, te_hi_raw),
        ("Static CQR (Split)", te_lo_cqr, te_hi_cqr),
        ("AGRI-CP (Delayed ACI-CQR)", aci_lo, aci_hi),
    ]:
        cov = float(np.mean((y_te_reg >= lo) & (y_te_reg <= hi)))
        mpiw = float(np.mean(hi - lo))
        ws = winkler_score(y_te_reg, lo, hi, alpha=alpha)
        cov_ci = moving_block_bootstrap_ci(test_df, y_te_reg, np.column_stack([lo, hi]), lambda yt, p: np.mean((yt >= p[:,0]) & (yt <= p[:,1])), block_len=14, n_boot=1000)
        w90 = worst_rolling_coverage(test_df, y_te_reg, lo, hi, window=90)
        seas_stats = {}
        for s_name in ["Hujan (DJFM)", "Peralihan (AM/ON)", "Kemarau (JJAS)"]:
            ms = (test_df["season"] == s_name).values
            seas_stats[s_name] = {"coverage": float(np.mean((y_te_reg[ms] >= lo[ms]) & (y_te_reg[ms] <= hi[ms]))), "mpiw": float(np.mean(hi[ms] - lo[ms]))}
        results["conformal_regression"][label] = {
            "coverage": cov, "coverage_ci95": list(cov_ci), "mpiw_mm": mpiw, "winkler_score": ws,
            "worst_90d_coverage": w90,
            "min_seasonal_coverage": min(v["coverage"] for v in seas_stats.values()),
            "max_seasonal_deviation": max(abs(v["coverage"] - (1 - alpha)) for v in seas_stats.values()),
            "seasonal": seas_stats,
        }
        print(f"  {label:28s} | Cov={cov*100:.2f}% | MPIW={mpiw:.2f} | Winkler={ws:.2f} | MinSeas={min(v['coverage'] for v in seas_stats.values())*100:.1f}% | Worst90d={w90*100:.1f}%")

    # --------------------------------------------------------------
    # TASK 3: CLASSIFICATION & MONDRIAN 3-ZONE SELECTIVE PREDICTION
    # --------------------------------------------------------------
    print("\n--- [3] Classification & 3-Zone Mondrian Selective Prediction ---")
    cls_probs = {"Persistensi": np.clip(test_df["dr_mm"].values / 90.0, 0, 1)}
    pers_bin = (test_df["dr_mm"].values > 45.0).astype(int)

    lr = Pipeline([("sc", StandardScaler()), ("m", LogisticRegression(max_iter=500, class_weight="balanced", random_state=42))]).fit(X_tr, y_tr_cls)
    cls_probs["Logistic Regression"] = lr.predict_proba(X_te)[:, 1]

    rf_cls = RandomForestClassifier(n_estimators=200, max_depth=14, min_samples_leaf=5, class_weight="balanced", random_state=42, n_jobs=-1).fit(X_tr, y_tr_cls)
    cls_probs["Random Forest"] = rf_cls.predict_proba(X_te)[:, 1]

    mlp_cls = Pipeline([("sc", StandardScaler()), ("m", MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=300, early_stopping=True, random_state=42))]).fit(X_tr, y_tr_cls)
    cls_probs["MLP Neural Net"] = mlp_cls.predict_proba(X_te)[:, 1]

    lgb_raw_cls = lgb.LGBMClassifier(n_estimators=350, learning_rate=0.04, num_leaves=31, class_weight="balanced", random_state=42, verbose=-1).fit(X_tr_raw, y_tr_cls)
    prob_raw_cls = lgb_raw_cls.predict_proba(X_te_raw)[:, 1]

    eps = 1e-6
    p_ca_raw = lgb_cls.predict_proba(X_ca)[:, 1]
    p_te_raw = lgb_cls.predict_proba(X_te)[:, 1]
    logit_ca = np.log(np.clip(p_ca_raw, eps, 1-eps) / (1 - np.clip(p_ca_raw, eps, 1-eps))).reshape(-1, 1)
    logit_te = np.log(np.clip(p_te_raw, eps, 1-eps) / (1 - np.clip(p_te_raw, eps, 1-eps))).reshape(-1, 1)
    p_ca_cal = platt.predict_proba(logit_ca)[:, 1]
    p_te_cal = platt.predict_proba(logit_te)[:, 1]

    cls_probs["LightGBM (Uncalibrated)"] = p_te_raw
    cls_probs["AGRI-CP (Calibrated LightGBM)"] = p_te_cal

    for name, prob in cls_probs.items():
        pb = pers_bin if name == "Persistensi" else (prob >= 0.5).astype(int)
        pr = average_precision_score(y_te_cls, prob)
        f1 = f1_score(y_te_cls, pb)
        pr_ci = moving_block_bootstrap_ci(test_df, y_te_cls, prob, average_precision_score, block_len=14, n_boot=1000)
        f1_ci = moving_block_bootstrap_ci(test_df, y_te_cls, pb, f1_score, block_len=14, n_boot=1000)
        results["classification_models"][name] = {
            "ROC_AUC": float(roc_auc_score(y_te_cls, prob)),
            "PR_AUC": float(pr), "PR_AUC_ci95": list(pr_ci),
            "F1": float(f1), "F1_ci95": list(f1_ci),
            "Recall": float(recall_score(y_te_cls, pb)),
            "Precision": float(precision_score(y_te_cls, pb)),
            "Brier": float(brier_score_loss(y_te_cls, prob)),
            "ECE": compute_ece(y_te_cls, prob),
        }
        print(f"  {name:30s} | PR-AUC={pr:.4f} | F1={f1:.4f} | Brier={results['classification_models'][name]['Brier']:.4f} | ECE={results['classification_models'][name]['ECE']:.4f}")

    results["ablation"]["cls_raw_weather"] = {
        "ROC_AUC": float(roc_auc_score(y_te_cls, prob_raw_cls)),
        "PR_AUC": float(average_precision_score(y_te_cls, prob_raw_cls)),
        "F1": float(f1_score(y_te_cls, (prob_raw_cls >= 0.5).astype(int))),
        "Brier": float(brier_score_loss(y_te_cls, prob_raw_cls)),
    }

    alpha_cls = 0.05
    s0, s1 = p_ca_cal[y_ca_cls == 0], 1.0 - p_ca_cal[y_ca_cls == 1]
    q_y0 = float(np.quantile(s0, np.ceil((1 - alpha_cls) * (len(s0) + 1)) / len(s0)))
    q_y1 = float(np.quantile(s1, np.ceil((1 - alpha_cls) * (len(s1) + 1)) / len(s1)))
    in0, in1 = (p_te_cal <= q_y0), ((1.0 - p_te_cal) <= q_y1)
    zone = np.where(in0 & (~in1), "Aman", np.where((~in0) & in1, "Siaga Irigasi", "Ragu (Verifikasi PPL)"))
    test_df["prob_stress"] = p_te_cal
    test_df["decision_zone"] = zone

    cov_c = np.where(y_te_cls == 0, in0, in1)
    dec_m = (zone == "Aman") | (zone == "Siaga Irigasi")
    dec_p = (zone[dec_m] == "Siaga Irigasi").astype(int)
    ov_acc = float(accuracy_score(y_te_cls, (p_te_cal >= 0.5).astype(int)))
    dec_acc = float(accuracy_score(y_te_cls[dec_m], dec_p))
    results["selective_conformal"] = {
        "alpha": alpha_cls, "q_y0": q_y0, "q_y1": q_y1,
        "marginal_coverage": float(cov_c.mean()),
        "class0_aman_coverage": float(cov_c[y_te_cls == 0].mean()),
        "class1_siaga_coverage": float(cov_c[y_te_cls == 1].mean()),
        "pct_aman": float((zone == "Aman").mean()),
        "pct_siaga": float((zone == "Siaga Irigasi").mean()),
        "pct_abstain_verifikasi": float((zone == "Ragu (Verifikasi PPL)").mean()),
        "pct_empty_raw": float(((~in0) & (~in1)).mean()),
        "overall_point_accuracy": ov_acc,
        "decisive_singleton_accuracy": dec_acc,
        "decisive_singleton_f1": float(f1_score(y_te_cls[dec_m], dec_p)),
        "decisive_singleton_recall": float(recall_score(y_te_cls[dec_m], dec_p)),
        "error_rate_reduction_pct": float(((1 - ov_acc) - (1 - dec_acc)) / (1 - ov_acc) * 100.0),
    }
    print(f"  Mondrian (95% target): Overall={cov_c.mean()*100:.2f}%, Aman={cov_c[y_te_cls==0].mean()*100:.2f}%, Siaga={cov_c[y_te_cls==1].mean()*100:.2f}% | Acc {ov_acc*100:.2f}% -> {dec_acc*100:.2f}% (Abstain {(zone=='Ragu (Verifikasi PPL)').mean()*100:.1f}%)")

    # Regional breakdown (5 seen locations)
    for loc in sorted(test_df["location"].unique()):
        m = (test_df["location"] == loc).values
        results["regional_performance"][loc] = {
            "province": str(test_df.loc[m, "province"].iloc[0]),
            "n_test": int(m.sum()),
            "stress_rate": float(y_te_cls[m].mean()),
            "MAE_mm": float(mean_absolute_error(y_te_reg[m], reg_preds["AGRI-CP (LightGBM)"][m])),
            "RMSE_mm": float(root_mean_squared_error(y_te_reg[m], reg_preds["AGRI-CP (LightGBM)"][m])),
            "R2": float(r2_score(y_te_reg[m], reg_preds["AGRI-CP (LightGBM)"][m])),
            "PR_AUC": float(average_precision_score(y_te_cls[m], p_te_cal[m])),
            "F1": float(f1_score(y_te_cls[m], (p_te_cal[m] >= 0.5).astype(int))),
            "ACI_coverage": float(np.mean((y_te_reg[m] >= aci_lo[m]) & (y_te_reg[m] <= aci_hi[m]))),
            "ACI_mpiw_mm": float(np.mean(aci_hi[m] - aci_lo[m])),
            "abstain_rate": float((zone[m] == "Ragu (Verifikasi PPL)").mean()),
        }

    # --------------------------------------------------------------
    # TASK 4 (POIN 6): ZERO-SHOT SPATIAL GENERALIZATION ON 3 COMPLETELY UNSEEN REGIONS!
    # --------------------------------------------------------------
    print("\n--- [4] Zero-Shot Spatial Transfer on 3 UNSEEN Regions (Ngawi, Karawang, Lampung Tengah) ---")
    unseen_raw = pd.read_csv(UNSEEN_PATH)
    unseen_df = prepare_all_locations(unseen_raw, kc=1.05, taw=100.0, p_frac=0.45)
    unseen_test = unseen_df[unseen_df["dt"] >= pd.Timestamp("2024-01-01")].copy().reset_index(drop=True)
    Xu, yu_reg, yu_cls = unseen_test[FULL_FEATURES].values, unseen_test["target_dr_h7"].values, unseen_test["target_stress_h7"].values

    u_pred = np.clip(lgb_point.predict(Xu), 0, 100)
    u_lo_raw, u_hi_raw = np.clip(lgb_qlo.predict(Xu), 0, 100), np.clip(lgb_qhi.predict(Xu), 0, 100)
    u_lo_raw, u_hi_raw = np.minimum(u_lo_raw, u_hi_raw), np.maximum(u_lo_raw, u_hi_raw)
    u_lo_cqr, u_hi_cqr = np.clip(u_lo_raw - q_static, 0, 100), np.clip(u_hi_raw + q_static, 0, 100)
    u_lo_aci, u_hi_aci, _ = run_delayed_aci(unseen_test, u_lo_raw, u_hi_raw, yu_reg, cal_scores, cal_df=None, alpha=alpha, gamma=0.025)

    pu_raw = lgb_cls.predict_proba(Xu)[:, 1]
    lu = np.log(np.clip(pu_raw, eps, 1-eps) / (1 - np.clip(pu_raw, eps, 1-eps))).reshape(-1, 1)
    pu_cal = platt.predict_proba(lu)[:, 1]
    u_in0, u_in1 = (pu_cal <= q_y0), ((1.0 - pu_cal) <= q_y1)
    u_zone = np.where(u_in0 & (~u_in1), "Aman", np.where((~u_in0) & u_in1, "Siaga Irigasi", "Ragu (Verifikasi PPL)"))
    u_dec_m = (u_zone == "Aman") | (u_zone == "Siaga Irigasi")
    u_dec_p = (u_zone[u_dec_m] == "Siaga Irigasi").astype(int)

    zs_locs = {}
    for loc in sorted(unseen_test["location"].unique()):
        m = (unseen_test["location"] == loc).values
        zs_locs[loc] = {
            "province": str(unseen_test.loc[m, "province"].iloc[0]),
            "n_test": int(m.sum()),
            "stress_rate": float(yu_cls[m].mean()),
            "MAE_mm": float(mean_absolute_error(yu_reg[m], u_pred[m])),
            "RMSE_mm": float(root_mean_squared_error(yu_reg[m], u_pred[m])),
            "R2": float(r2_score(yu_reg[m], u_pred[m])),
            "PR_AUC": float(average_precision_score(yu_cls[m], pu_cal[m])),
            "F1": float(f1_score(yu_cls[m], (pu_cal[m] >= 0.5).astype(int))),
            "Raw_coverage": float(np.mean((yu_reg[m] >= u_lo_raw[m]) & (yu_reg[m] <= u_hi_raw[m]))),
            "Static_CQR_coverage": float(np.mean((yu_reg[m] >= u_lo_cqr[m]) & (yu_reg[m] <= u_hi_cqr[m]))),
            "ACI_coverage": float(np.mean((yu_reg[m] >= u_lo_aci[m]) & (yu_reg[m] <= u_hi_aci[m]))),
            "ACI_mpiw_mm": float(np.mean(u_hi_aci[m] - u_lo_aci[m])),
            "abstain_rate": float((u_zone[m] == "Ragu (Verifikasi PPL)").mean()),
        }
        r = zs_locs[loc]
        print(f"  UNSEEN {loc:14s} ({r['province']:10s}) | MAE={r['MAE_mm']:.2f} | R2={r['R2']:.3f} | PR-AUC={r['PR_AUC']:.3f} | Raw={r['Raw_coverage']*100:.1f}% | StaticCQR={r['Static_CQR_coverage']*100:.1f}% | ACI={r['ACI_coverage']*100:.1f}%")

    results["zero_shot_unseen"] = {
        "aggregate": {
            "n_test": int(len(unseen_test)),
            "MAE_mm": float(mean_absolute_error(yu_reg, u_pred)),
            "RMSE_mm": float(root_mean_squared_error(yu_reg, u_pred)),
            "R2": float(r2_score(yu_reg, u_pred)),
            "PR_AUC": float(average_precision_score(yu_cls, pu_cal)),
            "F1": float(f1_score(yu_cls, (pu_cal >= 0.5).astype(int))),
            "Raw_coverage": float(np.mean((yu_reg >= u_lo_raw) & (yu_reg <= u_hi_raw))),
            "Static_CQR_coverage": float(np.mean((yu_reg >= u_lo_cqr) & (yu_reg <= u_hi_cqr))),
            "ACI_coverage": float(np.mean((yu_reg >= u_lo_aci) & (yu_reg <= u_hi_aci))),
            "ACI_mpiw_mm": float(np.mean(u_hi_aci - u_lo_aci)),
            "point_accuracy": float(accuracy_score(yu_cls, (pu_cal >= 0.5).astype(int))),
            "decisive_accuracy": float(accuracy_score(yu_cls[u_dec_m], u_dec_p)),
            "abstain_rate": float((u_zone == "Ragu (Verifikasi PPL)").mean()),
        },
        "by_location": zs_locs,
    }

    # --------------------------------------------------------------
    # TASK 5 (POIN 3): FAO-56 PARAMETER SENSITIVITY ANALYSIS (5 Soil/Crop Regimes)
    # --------------------------------------------------------------
    print("\n--- [5] FAO-56 Parameter Sensitivity Analysis (Soil TAW & Crop Kc) ---")
    sens_configs = [
        ("Lempung Berpasir (TAW=80, Kc=1,05)", 1.05, 80.0, 0.45),
        ("Standar Lempung Liat (TAW=100, Kc=1,05)", 1.05, 100.0, 0.45),
        ("Liat Berat Aluvial (TAW=120, Kc=1,05)", 1.05, 120.0, 0.45),
        ("Fase Vegetatif Awal (TAW=100, Kc=0,90)", 0.90, 100.0, 0.45),
        ("Fase Generatif Puncak (TAW=100, Kc=1,20)", 1.20, 100.0, 0.45),
    ]
    for s_label, kc_v, taw_v, pf_v in sens_configs:
        dfs = prepare_all_locations(raw_df, kc=kc_v, taw=taw_v, p_frac=pf_v)
        s_tr = dfs[dfs["dt"] <= pd.Timestamp("2021-12-24")]
        s_ca = dfs[(dfs["dt"] >= pd.Timestamp("2022-01-01")) & (dfs["dt"] <= pd.Timestamp("2023-12-24"))]
        s_te = dfs[dfs["dt"] >= pd.Timestamp("2024-01-01")].copy().reset_index(drop=True)

        # Retrain & recalibrate the EXACT same AGRI-CP suite (identical hyperparameters + Platt) per scenario!
        m_pt, m_lo, m_hi, m_cl, m_platt, _ = fit_agricp_suite(
            s_tr[FULL_FEATURES].values, s_tr["target_dr_h7"].values, s_tr["target_stress_h7"].values,
            s_ca[FULL_FEATURES].values, s_ca["target_stress_h7"].values, alpha=0.10
        )

        yh = np.clip(m_pt.predict(s_te[FULL_FEATURES].values), 0, taw_v)
        c_lo, c_hi = np.clip(m_lo.predict(s_ca[FULL_FEATURES].values), 0, taw_v), np.clip(m_hi.predict(s_ca[FULL_FEATURES].values), 0, taw_v)
        c_lo, c_hi = np.minimum(c_lo, c_hi), np.maximum(c_lo, c_hi)
        c_sc = np.maximum(c_lo - s_ca["target_dr_h7"].values, s_ca["target_dr_h7"].values - c_hi)

        t_lo, t_hi = np.clip(m_lo.predict(s_te[FULL_FEATURES].values), 0, taw_v), np.clip(m_hi.predict(s_te[FULL_FEATURES].values), 0, taw_v)
        t_lo, t_hi = np.minimum(t_lo, t_hi), np.maximum(t_lo, t_hi)
        a_lo, a_hi, _ = run_delayed_aci(s_te, t_lo, t_hi, s_te["target_dr_h7"].values, c_sc, cal_df=s_ca, alpha=0.10, gamma=0.025, taw=taw_v)

        ps_raw = m_cl.predict_proba(s_te[FULL_FEATURES].values)[:, 1]
        ls_te = np.log(np.clip(ps_raw, eps, 1 - eps) / (1 - np.clip(ps_raw, eps, 1 - eps))).reshape(-1, 1)
        ps = m_platt.predict_proba(ls_te)[:, 1]

        mae_s = float(mean_absolute_error(s_te["target_dr_h7"].values, yh))
        r2_s = float(r2_score(s_te["target_dr_h7"].values, yh))
        pr_s = float(average_precision_score(s_te["target_stress_h7"].values, ps))
        cov_s = float(np.mean((s_te["target_dr_h7"].values >= a_lo) & (s_te["target_dr_h7"].values <= a_hi)))
        results["sensitivity_fao56"][s_label] = {
            "kc": kc_v, "taw": taw_v, "raw": pf_v * taw_v,
            "retrained_identically": True,
            "stress_rate": float(s_te["target_stress_h7"].mean()),
            "MAE_mm": mae_s, "NMAE_pct_TAW": float(mae_s / taw_v * 100.0),
            "R2": r2_s, "PR_AUC": pr_s, "ACI_coverage": cov_s,
            "ACI_mpiw_mm": float(np.mean(a_hi - a_lo)),
        }
        print(f"  {s_label:42s} | MAE={mae_s:.2f} ({mae_s/taw_v*100:.1f}% TAW) | R2={r2_s:.3f} | PR-AUC={pr_s:.3f} | ACI Cov={cov_s*100:.1f}%")

    # Programmatic consistency gate: Baseline Sensitivity MUST match Main Experiment identically!
    base_s = results["sensitivity_fao56"]["Standar Lempung Liat (TAW=100, Kc=1,05)"]
    assert abs(base_s["MAE_mm"] - results["regression_models"]["AGRI-CP (LightGBM)"]["MAE"]) < 1e-9, "Baseline Sensitivity MAE mismatch!"
    assert abs(base_s["R2"] - results["regression_models"]["AGRI-CP (LightGBM)"]["R2"]) < 1e-9, "Baseline Sensitivity R2 mismatch!"
    assert abs(base_s["PR_AUC"] - results["classification_models"]["AGRI-CP (Calibrated LightGBM)"]["PR_AUC"]) < 1e-9, "Baseline Sensitivity PR-AUC mismatch!"
    assert abs(base_s["ACI_coverage"] - results["conformal_regression"]["AGRI-CP (Delayed ACI-CQR)"]["coverage"]) < 1e-9, "Baseline Sensitivity ACI Cov mismatch!"
    print("  [VERIFIED] Baseline sensitivity row matches Main Experiment identically (diff < 1e-9)!")

    # --------------------------------------------------------------
    # TASK 6 (POIN 5): CLIMATE DISTRIBUTION-SHIFT STRESS TEST (La Nina Cal -> Severe El Nino 2023 Shock!)
    # --------------------------------------------------------------
    print("\n--- [6] Distribution-Shift Stress Test: Calibrate Wet La Nina (2020-2022) -> Test Severe El Nino (2023) ---")
    sh_tr = df[df["dt"] <= pd.Timestamp("2019-12-24")]
    sh_ca = df[(df["dt"] >= pd.Timestamp("2020-01-01")) & (df["dt"] <= pd.Timestamp("2022-12-24"))]
    sh_te = df[(df["dt"] >= pd.Timestamp("2023-01-01")) & (df["dt"] <= pd.Timestamp("2023-12-24"))].copy().reset_index(drop=True)

    sh_qlo = lgb.LGBMRegressor(objective="quantile", alpha=0.05, n_estimators=350, learning_rate=0.04, num_leaves=31, random_state=42, verbose=-1).fit(sh_tr[FULL_FEATURES].values, sh_tr["target_dr_h7"].values)
    sh_qhi = lgb.LGBMRegressor(objective="quantile", alpha=0.95, n_estimators=350, learning_rate=0.04, num_leaves=31, random_state=42, verbose=-1).fit(sh_tr[FULL_FEATURES].values, sh_tr["target_dr_h7"].values)

    sca_lo, sca_hi = np.clip(sh_qlo.predict(sh_ca[FULL_FEATURES].values), 0, 100), np.clip(sh_qhi.predict(sh_ca[FULL_FEATURES].values), 0, 100)
    sca_lo, sca_hi = np.minimum(sca_lo, sca_hi), np.maximum(sca_lo, sca_hi)
    sca_sc = np.maximum(sca_lo - sh_ca["target_dr_h7"].values, sh_ca["target_dr_h7"].values - sca_hi)
    q_sh_static = float(np.quantile(sca_sc, np.ceil(0.90 * (len(sca_sc) + 1)) / len(sca_sc)))

    ste_lo_raw, ste_hi_raw = np.clip(sh_qlo.predict(sh_te[FULL_FEATURES].values), 0, 100), np.clip(sh_qhi.predict(sh_te[FULL_FEATURES].values), 0, 100)
    ste_lo_raw, ste_hi_raw = np.minimum(ste_lo_raw, ste_hi_raw), np.maximum(ste_lo_raw, ste_hi_raw)
    ste_lo_cqr, ste_hi_cqr = np.clip(ste_lo_raw - q_sh_static, 0, 100), np.clip(ste_hi_raw + q_sh_static, 0, 100)
    ste_lo_aci, ste_hi_aci, _ = run_delayed_aci(sh_te, ste_lo_raw, ste_hi_raw, sh_te["target_dr_h7"].values, sca_sc, cal_df=sh_ca, alpha=0.10, gamma=0.03)

    y_sh = sh_te["target_dr_h7"].values
    m_drought = sh_te["month"].isin([6, 7, 8, 9, 10]).values  # Peak El Nino 2023 drought (Jun-Oct)
    for lbl, lo_s, hi_s in [
        ("Raw Quantile", ste_lo_raw, ste_hi_raw),
        ("Static CQR", ste_lo_cqr, ste_hi_cqr),
        ("Delayed ACI-CQR", ste_lo_aci, ste_hi_aci),
    ]:
        ov_c = float(np.mean((y_sh >= lo_s) & (y_sh <= hi_s)))
        dr_c = float(np.mean((y_sh[m_drought] >= lo_s[m_drought]) & (y_sh[m_drought] <= hi_s[m_drought])))
        w90_s = worst_rolling_coverage(sh_te, y_sh, lo_s, hi_s, window=90)
        mpiw_s = float(np.mean(hi_s - lo_s))
        results["stress_test_shift"][lbl] = {
            "overall_2023_coverage": ov_c,
            "peak_elnino_jjason_coverage": dr_c,
            "worst_90d_coverage": w90_s,
            "mpiw_mm": mpiw_s,
            "winkler_score": winkler_score(y_sh, lo_s, hi_s, alpha=0.10),
        }
        print(f"  [El Nino 2023 Shift] {lbl:16s} | Overall={ov_c*100:.2f}% | Peak JJASO={dr_c*100:.2f}% | Worst90d={w90_s*100:.1f}% | MPIW={mpiw_s:.2f}")

    # --------------------------------------------------------------
    # TASK 7: FRUGAL COMPUTE BENCHMARK
    # --------------------------------------------------------------
    bundle = {"point": lgb_point, "qlo": lgb_qlo, "qhi": lgb_qhi, "cls": lgb_cls, "platt": platt, "q_y0": q_y0, "q_y1": q_y1, "features": FULL_FEATURES}
    bundle_path = os.path.join(OUT_DIR, "agricp_model_bundle.pkl")
    with open(bundle_path, "wb") as f:
        pickle.dump(bundle, f)
    size_kb = os.path.getsize(bundle_path) / 1024.0

    x_one = X_te[:1]
    lats = []
    for _ in range(500):
        ts = time.perf_counter()
        _ = lgb_point.predict(x_one); _ = lgb_qlo.predict(x_one); _ = lgb_qhi.predict(x_one)
        p1 = lgb_cls.predict_proba(x_one)[:, 1]
        l1 = np.log(np.clip(p1, eps, 1-eps) / (1 - np.clip(p1, eps, 1-eps))).reshape(-1, 1)
        _ = platt.predict_proba(l1)[:, 1]
        lats.append((time.perf_counter() - ts) * 1000.0)

    results["compute_benchmark"] = {
        "cpu_model": "13th Gen Intel(R) Core(TM) i5-13420H (8 core fisik / 12 thread logis)",
        "ram_gb": 15.7,
        "accelerator": "CPU-only (tanpa GPU)",
        "os": platform.platform(),
        "python_version": sys.version.split()[0],
        "lightgbm_version": lgb.__version__,
        "sklearn_version": sklearn.__version__,
        "train_time_point_sec": float(train_time_s),
        "bundle_size_kb": float(size_kb),
        "bundle_size_mb": float(size_kb / 1024.0),
        "single_inference_median_ms": float(np.median(lats)),
        "single_inference_p95_ms": float(np.percentile(lats, 95)),
    }
    print(f"\n[Frugal Compute] Bundle={size_kb/1024:.2f} MB ({size_kb:.0f} KB), CPU Median={np.median(lats):.2f} ms (P95={np.percentile(lats,95):.2f} ms)")

    test_df.to_csv(os.path.join(OUT_DIR, "agricp_test_predictions_2024_2025.csv"), index=False)
    with open(os.path.join(OUT_DIR, "agricp_results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("ALL REVISED EXPERIMENTS COMPLETED AND SAVED!")

if __name__ == "__main__":
    main()
