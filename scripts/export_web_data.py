import json, os
import pandas as pd

base = r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026"
with open(os.path.join(base, "data", "agricp_results.json"), "r", encoding="utf-8") as f:
    res = json.load(f)

pred = pd.read_csv(os.path.join(base, "data", "agricp_test_predictions_2024_2025.csv"))
wb = pd.read_csv(os.path.join(base, "data", "wb_idn_vnm_agri.csv"))

# Compact weekly-sampled (every 3 days -> ~240 points per location) real 2024-2025 series for buttery-smooth 60fps canvas charts
series = {}
coords = {
    "Indramayu": {"lat": -6.33, "lon": 108.33, "prov": "Jawa Barat"},
    "Grobogan":  {"lat": -7.03, "lon": 110.92, "prov": "Jawa Tengah"},
    "Lamongan":  {"lat": -7.12, "lon": 112.42, "prov": "Jawa Timur"},
    "Jember":    {"lat": -8.17, "lon": 113.70, "prov": "Jawa Timur"},
    "Pinrang":   {"lat": -3.79, "lon": 119.65, "prov": "Sulawesi Selatan"},
}

for loc in ["Lamongan", "Jember", "Indramayu", "Grobogan", "Pinrang"]:
    sub = pred[pred["location"] == loc].sort_values("time").iloc[::3]
    series[loc] = {
        "meta": coords[loc],
        "stats": res["regional_performance"][loc],
        "dates": sub["time"].tolist(),
        "actual": [round(float(x), 1) for x in sub["target_dr_h7"]],
        "pred": [round(float(x), 1) for x in sub["pred_point"]],
        "lo": [round(float(x), 1) for x in sub["qlo_aci"]],
        "hi": [round(float(x), 1) for x in sub["qhi_aci"]],
        "prob": [round(float(x), 3) for x in sub["prob_stress"]],
        "zone": sub["decision_zone"].tolist(),
        "precip": [round(float(x), 1) for x in sub["precipitation_sum"]],
        "et0": [round(float(x), 2) for x in sub["et0_fao_evapotranspiration"]],
        "cdd": [int(x) for x in sub["cdd_days"]],
    }

wb_yield = wb[wb["indicator"] == "cereal_yield_kg_ha"].sort_values("year")
wb_data = {
    "years": sorted(wb_yield["year"].unique().tolist()),
    "idn": [round(float(x), 1) for x in wb_yield[wb_yield["iso3"] == "IDN"]["value"]],
    "vnm": [round(float(x), 1) for x in wb_yield[wb_yield["iso3"] == "VNM"]["value"]],
}

bundle = {
    "results": res,
    "series": series,
    "wb": wb_data,
}

out_js = os.path.join(base, "web", "agricp_web_data.js")
with open(out_js, "w", encoding="utf-8") as f:
    f.write("window.AGRICP_DATA = ")
    json.dump(bundle, f, separators=(",", ":"), ensure_ascii=False)
    f.write(";\n")
print(f"Wrote {out_js} ({os.path.getsize(out_js)/1024:.1f} KB)")
