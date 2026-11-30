import requests, json

queries = [
    ("yield_gap_seasia", "rice yield gap Southeast Asia Indonesia Vietnam farm size irrigation"),
    ("indonesia_rice_factors", "determinants rice productivity Indonesia irrigation mechanization land fragmentation"),
]
out = {}
for k, q in queries:
    r = requests.get("https://api.openalex.org/works", params={
        "search": q, "filter": "open_access.is_oa:true,has_doi:true,publication_year:2020-2026", "per-page": 6
    }, timeout=20)
    r.raise_for_status()
    items = []
    for w in r.json().get("results", []):
        oa = w.get("open_access", {})
        if not oa.get("is_oa"): continue
        loc = w.get("primary_location") or {}
        src = (loc.get("source") or {}).get("display_name")
        items.append({
            "title": w.get("title"), "year": w.get("publication_year"),
            "doi": w.get("doi"), "source": src, "cited_by": w.get("cited_by_count"),
            "oa_status": oa.get("oa_status"), "authors": [a["author"]["display_name"] for a in w.get("authorships", [])[:6]],
            "biblio": w.get("biblio"),
        })
    out[k] = items[:4]
    for it in items[:3]:
        print(f"[{k}] ({it['year']}) {it['doi']} | {it['title'][:75]}")
with open(r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026\data\openalex_multifactor.json", "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
