import requests, pandas as pd, time, os

out_dir = r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026\data"
unseen_locations = [
    ("Ngawi",          -7.4038, 111.4461, "Jawa Timur"),
    ("Karawang",       -6.3227, 107.3376, "Jawa Barat"),
    ("Lampung Tengah", -4.8667, 105.2667, "Lampung"),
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
for name, lat, lon, prov in unseen_locations:
    slug = name.lower().replace(" ", "_")
    cache_path = os.path.join(out_dir, f"era5_unseen_{slug}.csv")
    if os.path.exists(cache_path):
        df = pd.read_csv(cache_path)
        frames.append(df)
        print(f"Cached unseen {name}: {len(df)} rows")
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
        print(f"Fetched unseen {name} ({prov}): {len(df)} rows, precip_mean={df['precipitation_sum'].mean():.2f}, et0_mean={df['et0_fao_evapotranspiration'].mean():.2f}")
        time.sleep(6)
        break

full = pd.concat(frames, ignore_index=True)
out_path = os.path.join(out_dir, "unseen_lumbung_padi_era5_2015_2025.csv")
full.to_csv(out_path, index=False)
print(f"SAVED {out_path} shape={full.shape}, nulls={full.isna().sum().sum()}")
