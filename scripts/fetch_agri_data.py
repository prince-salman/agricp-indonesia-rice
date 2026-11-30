import requests, pandas as pd, time, os, json

out_dir = r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026\data"
os.makedirs(out_dir, exist_ok=True)

# 1. Fetch World Bank official Indonesia vs Vietnam agricultural indicators
wb_indicators = {
    "cereal_yield_kg_ha": "AG.YLD.CREL.KG",
    "agri_val_added_per_worker_usd": "NV.AGR.EMPL.KD",
    "agri_pct_gdp": "NV.AGR.TOTL.ZS",
    "agri_emp_pct": "SL.AGR.EMPL.ZS",
}
wb_rows = []
for label, code in wb_indicators.items():
    url = f"https://api.worldbank.org/v2/country/IDN;VNM/indicator/{code}?date=2010:2024&format=json&per_page=100"
    try:
        r = requests.get(url, timeout=20)
        r.raise_for_status()
        data = r.json()
        if len(data) > 1 and data[1]:
            for item in data[1]:
                if item["value"] is not None:
                    wb_rows.append({
                        "indicator": label,
                        "code": code,
                        "country": item["country"]["value"],
                        "iso3": item["countryiso3code"],
                        "year": int(item["date"]),
                        "value": float(item["value"]),
                    })
    except Exception as e:
        print(f"WB {code} error: {e}")

wb_df = pd.DataFrame(wb_rows)
wb_df.to_csv(os.path.join(out_dir, "wb_idn_vnm_agri.csv"), index=False)
print("=== WORLD BANK IDN vs VNM (Latest Available Years) ===")
if not wb_df.empty:
    for ind in wb_df["indicator"].unique():
        sub = wb_df[wb_df["indicator"] == ind].sort_values(["iso3", "year"])
        latest = sub.groupby("iso3").tail(3)
        print(f"\n[{ind}]")
        print(latest[["iso3", "year", "value"]].to_string(index=False))

# 2. Fetch 5 Indonesian Rice-Bowl Centers (2015-2025 daily ERA5)
locations = [
    ("Indramayu", -6.3276, 108.3250, "Jawa Barat"),
    ("Grobogan",  -7.0268, 110.9228, "Jawa Tengah"),
    ("Lamongan",  -7.1167, 112.4167, "Jawa Timur"),
    ("Jember",    -8.1724, 113.7007, "Jawa Timur"),
    ("Pinrang",   -3.7858, 119.6522, "Sulawesi Selatan"),
]

daily_vars = [
    "precipitation_sum",
    "precipitation_hours",
    "temperature_2m_max",
    "temperature_2m_min",
    "temperature_2m_mean",
    "dew_point_2m_mean",
    "relative_humidity_2m_mean",
    "pressure_msl_mean",
    "wind_speed_10m_max",
    "shortwave_radiation_sum",
    "et0_fao_evapotranspiration",
]

frames = []
for name, lat, lon, prov in locations:
    cache_path = os.path.join(out_dir, f"era5_{name.lower()}.csv")
    if os.path.exists(cache_path):
        df = pd.read_csv(cache_path)
        if "province" not in df.columns:
            df["province"] = prov
            df.to_csv(cache_path, index=False)
        print(f"Cached {name} ({prov}): {len(df)} rows")
        frames.append(df)
        continue
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": "2015-01-01",
        "end_date": "2025-12-31",
        "daily": ",".join(daily_vars),
        "timezone": "Asia/Jakarta",
    }
    for attempt in range(6):
        r = requests.get(url, params=params, timeout=60)
        if r.status_code == 429:
            wait = 10 * (attempt + 1)
            print(f"429 for {name}, sleeping {wait}s...")
            time.sleep(wait)
            continue
        r.raise_for_status()
        js = r.json()
        df = pd.DataFrame(js["daily"])
        df["location"] = name
        df["province"] = prov
        df["latitude"] = js.get("latitude", lat)
        df["longitude"] = js.get("longitude", lon)
        df["elevation_m"] = js.get("elevation", None)
        df.to_csv(cache_path, index=False)
        frames.append(df)
        print(f"Fetched {name} ({prov}): {len(df)} rows, precip_mean={df['precipitation_sum'].mean():.2f}mm/d, et0_mean={df['et0_fao_evapotranspiration'].mean():.2f}mm/d")
        time.sleep(6)
        break

full = pd.concat(frames, ignore_index=True)
out_path = os.path.join(out_dir, "lumbung_padi_era5_2015_2025.csv")
full.to_csv(out_path, index=False)
print(f"\nSAVED {out_path} shape={full.shape}")
