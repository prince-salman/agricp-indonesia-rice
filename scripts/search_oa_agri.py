import requests, json

queries = [
    ("agri_ai_irrig", "machine learning smart irrigation water stress rice crop evapotranspiration"),
    ("rice_vietnam_indo", "rice productivity Vietnam Indonesia agriculture technology smallholder"),
    ("awd_vietnam", "alternate wetting drying rice Vietnam Mekong Delta water"),
    ("fao56_ml", "FAO-56 Penman-Monteith evapotranspiration machine learning LightGBM"),
    ("drought_rice_indo", "drought rice production Indonesia ENSO climate variability"),
    ("smallholder_agritech", "smallholder farmers digital agriculture adoption barriers Indonesia"),
    ("agri_conformal", "conformal prediction agriculture crop yield evapotranspiration uncertainty"),
    ("soil_moisture_ml", "soil water balance machine learning irrigation scheduling forecasting"),
]

results = {}
for key, q in queries:
    url = "https://api.openalex.org/works"
    params = {
        "search": q,
        "filter": "open_access.is_oa:true,has_doi:true,publication_year:2020-2026",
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
            clean.append({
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
        results[key] = clean[:5]
        print(f"[{key}] found {len(clean)} OA works")
    except Exception as e:
        print(f"[{key}] ERROR: {e}")

with open(r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026\data\openalex_agri.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print("Done saving openalex_agri.json")
