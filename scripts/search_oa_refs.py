import requests, json

queries = [
    ("conformal_ts", "adaptive conformal inference distribution shift time series"),
    ("cqr", "conformalized quantile regression Romano"),
    ("conformal_intro", "gentle introduction to conformal prediction Angelopoulos"),
    ("lightgbm", "LightGBM highly efficient gradient boosting decision tree Ke"),
    ("precip_ml_indo", "extreme precipitation forecasting machine learning Indonesia flood"),
    ("era5_indo", "ERA5 precipitation validation Indonesia rainfall"),
    ("flood_jatim", "flood susceptibility hazard East Java Indonesia machine learning"),
    ("calibration_ml", "probability calibration uncertainty quantification weather forecasting machine learning"),
    ("selective_pred", "selective classification abstention uncertainty machine learning"),
    ("precip_conformal", "conformal prediction weather rainfall hydrological forecasting"),
    ("enso_java", "ENSO IOD extreme rainfall Java Indonesia"),
    ("early_warning_ai", "artificial intelligence flood early warning system developing countries"),
]

results = {}
for key, q in queries:
    url = "https://api.openalex.org/works"
    params = {
        "search": q,
        "filter": "open_access.is_oa:true,has_doi:true,publication_year:2017-2026",
        "per-page": 8,
        "sort": "relevance_score:desc",
    }
    try:
        r = requests.get(url, params=params, timeout=20)
        r.raise_for_status()
        works = r.json().get("results", [])
        clean = []
        for w in works:
            oa = w.get("open_access", {})
            if not oa.get("is_oa"):
                continue
            loc = w.get("primary_location") or {}
            src = (loc.get("source") or {}).get("display_name")
            pdf_url = oa.get("oa_url") or loc.get("pdf_url")
            authors = [a["author"]["display_name"] for a in w.get("authorships", [])[:5]]
            clean.append({
                "title": w.get("title"),
                "year": w.get("publication_year"),
                "doi": w.get("doi"),
                "source": src,
                "cited_by": w.get("cited_by_count"),
                "oa_status": oa.get("oa_status"),
                "oa_url": pdf_url,
                "authors": authors,
                "biblio": w.get("biblio"),
            })
        results[key] = clean[:5]
        print(f"[{key}] found {len(clean)} OA works")
    except Exception as e:
        print(f"[{key}] ERROR: {e}")

with open(r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026\data\openalex_candidates.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print("Done saving openalex_candidates.json")
