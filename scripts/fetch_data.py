import requests, pandas as pd, time, os

locations = [
    ("Probolinggo", -7.7543, 113.2159),
    ("Pasuruan",    -7.6453, 112.9075),
    ("Lumajang",    -8.1335, 113.2248),
    ("Jember",      -8.1724, 113.7007),
    ("Bojonegoro",  -7.1502, 111.8817),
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
    "wind_gusts_10m_max",
    "shortwave_radiation_sum",
    "et0_fao_evapotranspiration",
]

out_dir = r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026\data"
frames = []

# Fetch each with polite wait + retry on 429
for idx, (name, lat, lon) in enumerate(locations):
    cache_path = os.path.join(out_dir, f"era5_{name.lower()}.csv")
    if os.path.exists(cache_path):
        df = pd.read_csv(cache_path)
        print(f"Cached {name}: {len(df)} rows")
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
    for attempt in range(5):
        r = requests.get(url, params=params, timeout=60)
        if r.status_code == 429:
            wait = 8 * (attempt + 1)
            print(f"429 for {name}, sleeping {wait}s...")
            time.sleep(wait)
            continue
        r.raise_for_status()
        js = r.json()
        df = pd.DataFrame(js["daily"])
        df["location"] = name
        df["latitude"] = js.get("latitude", lat)
        df["longitude"] = js.get("longitude", lon)
        df["elevation_m"] = js.get("elevation", None)
        df.to_csv(cache_path, index=False)
        frames.append(df)
        print(f"Fetched {name}: {len(df)} rows, precip>=20mm: {(df['precipitation_sum']>=20).sum()}, precip>=50mm: {(df['precipitation_sum']>=50).sum()}, max={df['precipitation_sum'].max():.1f}mm")
        time.sleep(5)
        break

full = pd.concat(frames, ignore_index=True)
out_path = os.path.join(out_dir, "jatim_era5_2015_2025.csv")
full.to_csv(out_path, index=False)
print(f"SAVED {out_path} shape={full.shape}, nulls={full.isna().sum().to_dict()}")
