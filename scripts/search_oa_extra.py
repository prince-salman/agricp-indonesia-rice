import requests, json

extra_queries = [
    ("romano_cqr", "Conformalized Quantile Regression Romano Patterson Candes"),
    ("ke_lightgbm", "LightGBM A Highly Efficient Gradient Boosting Decision Tree"),
    ("hersbach_era5", "The ERA5 global reanalysis Hersbach"),
    ("nearing_flood", "Global prediction of extreme floods in ungauged watersheds Nearing"),
    ("guo_calibration", "On Calibration of Modern Neural Networks Guo Pleiss"),
    ("hydro_conformal", "conformal prediction hydrological flood precipitation uncertainty"),
    ("enso_jatim", "ENSO rainfall variability East Java Indonesia"),
]

extra = {}
for key, q in extra_queries:
    url = "https://api.openalex.org/works"
    params = {"search": q, "filter": "open_access.is_oa:true,has_doi:true", "per-page": 5}
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    out = []
    for w in r.json().get("results", []):
        oa = w.get("open_access", {})
        loc = w.get("primary_location") or {}
        src = (loc.get("source") or {}).get("display_name")
        out.append({
            "title": w.get("title"),
            "year": w.get("publication_year"),
            "doi": w.get("doi"),
            "source": src,
            "cited_by": w.get("cited_by_count"),
            "oa_status": oa.get("oa_status"),
            "oa_url": oa.get("oa_url") or loc.get("pdf_url"),
            "authors": [a["author"]["display_name"] for a in w.get("authorships", [])[:6]],
            "biblio": w.get("biblio"),
        })
    extra[key] = out[:3]
    print(f"[{key}] top: {out[0]['title'] if out else 'NONE'} ({out[0]['year'] if out else ''}) OA={out[0]['oa_status'] if out else ''}")

with open(r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026\data\openalex_extra.json", "w", encoding="utf-8") as f:
    json.dump(extra, f, indent=2, ensure_ascii=False)
