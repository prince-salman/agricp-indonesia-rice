import requests, json, os, time

dois = [
    ("pham2021", "10.1007/s13593-021-00705-z"),
    ("duong2024", "10.47836/pjtas.47.3.02"),
    ("nguyen2023", "10.1177/0193841x231200775"),
    ("satria2025", "10.24843/soca.2024.v18.i03.p01"),
    ("dibbern2024", "10.1016/j.atech.2024.100459"),
    ("gumbi2023", "10.3390/su151612530"),
    ("widyastutik2026", "10.15408/sjie.v15i1.50435"),
    ("nsoh2024", "10.3390/s24237480"),
    ("delcoco2024", "10.3390/info15060306"),
    ("pereira2020", "10.1016/j.agwat.2020.106357"),
    ("chang2025", "10.3390/agronomy15092038"),
    ("acharki2025", "10.1038/s41598-024-83859-6"),
    ("siddiqui2026", "10.1016/j.apples.2026.100357"),
    ("su2026", "10.1016/j.atech.2026.102178"),
    ("mulyaqin2026", "10.55043/jaast.v10i1.503"),
    ("hanifa2024", "10.29244/j.agromet.38.2.78-87"),
    ("munoz2021", "10.5194/essd-13-4349-2021"),
    ("irwandi2023", "10.1038/s41598-023-29592-y"),
    ("suhardono2026", "10.12912/27197050/225934"),
    ("angelopoulos2023", "10.1561/2200000101"),
    ("gibbs2021", "10.48550/arxiv.2106.00170"),
    ("zaffran2022", "10.48550/arxiv.2202.07282"),
    ("sesia2020", "10.1002/sta4.261"),
    ("kakhani2024", "10.3390/rs16030438"),
    ("singh2024", "10.1038/s41598-024-65954-w"),
    ("shi2022", "10.52202/068431-1367"),
    ("yuan2022", "10.1038/s43016-022-00477-z"),
    ("tirtalistyani2022", "10.3390/su141912477"),
    ("haryana2026", "10.36574/jpp.v10i2.804"),
    ("chang2024", "10.1007/s13593-024-00960-w"),
]

verified = []
for key, doi in dois:
    url = f"https://api.openalex.org/works/https://doi.org/{doi}"
    r = requests.get(url, timeout=20)
    if r.status_code != 200:
        print(f"FAIL {key} ({doi}): HTTP {r.status_code}")
        continue
    w = r.json()
    oa = w.get("open_access", {})
    if not oa.get("is_oa"):
        print(f"NOT OA {key} ({doi})!")
        continue
    loc = w.get("primary_location") or {}
    src = (loc.get("source") or {}).get("display_name") or ""
    authors = [a["author"]["display_name"] for a in w.get("authorships", [])]
    bib = w.get("biblio") or {}
    entry = {
        "key": key,
        "doi": f"https://doi.org/{doi}",
        "doi_raw": doi,
        "title": w.get("title"),
        "year": w.get("publication_year"),
        "journal": src,
        "volume": bib.get("volume"),
        "issue": bib.get("issue"),
        "first_page": bib.get("first_page"),
        "last_page": bib.get("last_page"),
        "authors": authors,
        "oa_status": oa.get("oa_status"),
        "oa_url": oa.get("oa_url") or loc.get("pdf_url"),
    }
    verified.append(entry)
    print(f"OK [{entry['oa_status']:7s}] {key:16s} ({entry['year']}) | {entry['title'][:65]}")
    time.sleep(0.15)

out_json = r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026\data\verified_refs.json"
with open(out_json, "w", encoding="utf-8") as f:
    json.dump(verified, f, indent=2, ensure_ascii=False)
print(f"\nTOTAL VERIFIED OPEN ACCESS REFS: {len(verified)}/{len(dois)}")
