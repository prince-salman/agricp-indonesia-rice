import json, os

BASE_DIR = r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026"
VERIFIED_PATH = os.path.join(BASE_DIR, "data", "verified_refs.json")
OUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUT_DIR, exist_ok=True)

JOURNAL_FIX = {
    "neural information processing systems": "Advances in Neural Information Processing Systems",
    "Earth system science data": "Earth System Science Data",
    "Pertanika journal of tropical agricultural science": "Pertanika Journal of Tropical Agricultural Science",
    "JOURNAL ON SOCIAL ECONOMIC OF AGRICULTURE AND AGRIBUSINESS": "SOCA: Journal on Socio-Economics of Agriculture and Agribusiness",
    "International Conference on Machine Learning": "Proceedings of Machine Learning Research (ICML)",
    "Signifikan Jurnal Ilmu Ekonomi": "Signifikan: Jurnal Ilmu Ekonomi",
    "Jurnal Perencanaan Pembangunan The Indonesian Journal of Development Planning": "Jurnal Perencanaan Pembangunan: The Indonesian Journal of Development Planning",
}

def fmt_author_apa(name):
    if name.strip() == "Marco Del Coco":
        return "Del Coco, M."
    parts = name.strip().split()
    if len(parts) == 1:
        return parts[0]
    last = parts[-1]
    initials = " ".join([p[0].upper() + "." for p in parts[:-1] if p])
    return f"{last}, {initials}"

def fmt_authors_apa_list(authors):
    if not authors:
        return ""
    formatted = [fmt_author_apa(a) for a in authors]
    if len(formatted) == 1:
        return formatted[0]
    if len(formatted) <= 20:
        return ", ".join(formatted[:-1]) + ", & " + formatted[-1]
    return ", ".join(formatted[:19]) + ", ... " + formatted[-1]

def fmt_authors_bibtex(authors):
    out = []
    for name in authors:
        parts = name.strip().split()
        if len(parts) == 1:
            out.append(parts[0])
        else:
            out.append(f"{parts[-1]}, {' '.join(parts[:-1])}")
    return " and ".join(out)

def main():
    with open(VERIFIED_PATH, "r", encoding="utf-8") as f:
        refs = json.load(f)

    # Add official institutional open-access reports (BPS & World Bank)
    institutional = [
        {
            "key": "bps2023st",
            "type": "techreport",
            "authors": ["Badan Pusat Statistik"],
            "year": 2023,
            "title": "Hasil Pencacahan Lengkap Sensus Pertanian 2023 Tahap I",
            "journal": "Badan Pusat Statistik Republik Indonesia",
            "doi": "https://www.bps.go.id",
            "doi_raw": "",
            "oa_url": "https://sensus.bps.go.id/main/index/st2023",
            "is_institutional": True,
        },
        {
            "key": "bps2024padi",
            "type": "techreport",
            "authors": ["Badan Pusat Statistik"],
            "year": 2024,
            "title": "Luas Panen dan Produksi Padi di Indonesia 2024",
            "journal": "Badan Pusat Statistik Republik Indonesia",
            "doi": "https://www.bps.go.id",
            "doi_raw": "",
            "oa_url": "https://www.bps.go.id",
            "is_institutional": True,
        },
        {
            "key": "worldbank2024",
            "type": "techreport",
            "authors": ["World Bank"],
            "year": 2024,
            "title": "World Development Indicators: Cereal Yield and Agricultural Productivity (Indonesia and Viet Nam)",
            "journal": "The World Bank Open Data",
            "doi": "https://data.worldbank.org/indicator/AG.YLD.CREL.KG",
            "doi_raw": "",
            "oa_url": "https://data.worldbank.org/indicator/AG.YLD.CREL.KG",
            "is_institutional": True,
        },
        {
            "key": "salman2026github",
            "type": "misc",
            "authors": ["Salman, M."],
            "year": 2026,
            "title": "AGRI-CP: Sensor-Free Rice Water Stress Forecasting Framework (FAO-56, LightGBM, and Delayed Adaptive Conformal Prediction) [Repositori Kode dan Data Reproduksi]",
            "journal": "GitHub",
            "doi": "https://github.com/prince-salman/agricp-indonesia-rice",
            "doi_raw": "",
            "oa_url": "https://github.com/prince-salman/agricp-indonesia-rice",
            "is_institutional": True,
        },
    ]

    all_refs = refs + institutional

    # Generate BibTeX (.bib)
    bib_lines = []
    ris_lines = []
    apa_entries = []

    for r in all_refs:
        key = r["key"]
        is_inst = r.get("is_institutional", False)
        authors = r.get("authors", [])
        year = r.get("year", "")
        title = r.get("title", "")
        journal = JOURNAL_FIX.get(r.get("journal", ""), r.get("journal", ""))
        vol = r.get("volume")
        iss = r.get("issue")
        fp = r.get("first_page")
        lp = r.get("last_page")
        doi = r.get("doi", "")
        doi_raw = r.get("doi_raw", "")
        oa_url = r.get("oa_url", doi)

        pages = ""
        if fp and lp and fp != lp:
            pages = f"{fp}--{lp}"
            pages_apa = f"{fp}\u2013{lp}"
        elif fp:
            pages = str(fp)
            pages_apa = str(fp)
        else:
            pages_apa = ""

        # BibTeX entry
        if is_inst:
            bib_lines.append(f"@techreport{{{key},")
            bib_lines.append(f"  author = {{{{{authors[0]}}}}},")
            bib_lines.append(f"  year = {{{year}}},")
            bib_lines.append(f"  title = {{{{{title}}}}},")
            bib_lines.append(f"  institution = {{{journal}}},")
            bib_lines.append(f"  url = {{{oa_url}}}")
            bib_lines.append("}\n")
        else:
            bib_lines.append(f"@article{{{key},")
            bib_lines.append(f"  author = {{{fmt_authors_bibtex(authors)}}},")
            bib_lines.append(f"  year = {{{year}}},")
            bib_lines.append(f"  title = {{{{{title}}}}},")
            if journal:
                bib_lines.append(f"  journal = {{{journal}}},")
            if vol:
                bib_lines.append(f"  volume = {{{vol}}},")
            if iss:
                bib_lines.append(f"  number = {{{iss}}},")
            if pages:
                bib_lines.append(f"  pages = {{{pages}}},")
            if doi_raw:
                bib_lines.append(f"  doi = {{{doi_raw}}},")
            if oa_url:
                bib_lines.append(f"  url = {{{oa_url}}}")
            bib_lines.append("}\n")

        # RIS entry (Mendeley / Zotero 1-click import)
        ris_lines.append("TY  - " + ("RPRT" if is_inst else "JOUR"))
        for a in authors:
            if is_inst:
                ris_lines.append(f"AU  - {a}")
            else:
                parts = a.split()
                ris_lines.append(f"AU  - {parts[-1]}, {' '.join(parts[:-1])}" if len(parts) > 1 else f"AU  - {a}")
        ris_lines.append(f"PY  - {year}")
        ris_lines.append(f"TI  - {title}")
        if journal:
            ris_lines.append(f"JO  - {journal}")
        if vol:
            ris_lines.append(f"VL  - {vol}")
        if iss:
            ris_lines.append(f"IS  - {iss}")
        if fp:
            ris_lines.append(f"SP  - {fp}")
        if lp and lp != fp:
            ris_lines.append(f"EP  - {lp}")
        if doi_raw:
            ris_lines.append(f"DO  - {doi_raw}")
        if oa_url:
            ris_lines.append(f"UR  - {oa_url}")
        ris_lines.append("ER  - \n")

        # APA 7th structured entry
        if is_inst:
            auth_str = authors[0] if authors[0].endswith(".") else f"{authors[0]}."
            apa_entries.append({
                "key": key,
                "sort_key": authors[0].lower() + str(year),
                "author_year": f"{auth_str} ({year}). ",
                "title_part": f"{title}. ",
                "journal_italic": True if False else False,
                "title_italic": True,
                "journal": journal,
                "vol": "", "iss": "", "pages": "",
                "doi": oa_url,
            })
        else:
            auth_str = fmt_authors_apa_list(authors)
            if not auth_str.endswith("."):
                auth_str += "."
            apa_entries.append({
                "key": key,
                "sort_key": auth_str.lower() + str(year),
                "author_year": f"{auth_str} ({year}). ",
                "title_part": f"{title}. ",
                "title_italic": False,
                "journal": journal,
                "vol": str(vol) if vol else "",
                "iss": str(iss) if iss else "",
                "pages": pages_apa,
                "doi": doi,
            })

    apa_entries.sort(key=lambda x: x["sort_key"])
    with open(os.path.join(OUT_DIR, "referensi_mendeley.bib"), "w", encoding="utf-8") as f:
        f.write("\n".join(bib_lines))
    with open(os.path.join(OUT_DIR, "referensi_mendeley.ris"), "w", encoding="utf-8") as f:
        f.write("\n".join(ris_lines))
    with open(os.path.join(BASE_DIR, "data", "apa_refs_sorted.json"), "w", encoding="utf-8") as f:
        json.dump(apa_entries, f, indent=2, ensure_ascii=False)

    print(f"Exported {len(all_refs)} verified Open Access references to .bib, .ris, and apa_refs_sorted.json")

if __name__ == "__main__":
    main()
