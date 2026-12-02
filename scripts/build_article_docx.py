import os, json, re
import docx
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

BASE_DIR = r"C:\Users\Salman\.gemini\antigravity\scratch\artikel-ilmiah-unuja-2026"
TEMPLATE_PATH = os.path.join(BASE_DIR, "guidebook", "template_artikel.docx")
RES_PATH = os.path.join(BASE_DIR, "data", "agricp_results.json")
REFS_PATH = os.path.join(BASE_DIR, "data", "apa_refs_sorted.json")
FIG_DIR = os.path.join(BASE_DIR, "figures")
OUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUT_DIR, exist_ok=True)

OUT_DOCX = os.path.join(OUT_DIR, "muhamadsalman_ai_presidentuniversity.docx")

with open(RES_PATH, "r", encoding="utf-8") as f:
    RES = json.load(f)
with open(REFS_PATH, "r", encoding="utf-8") as f:
    REFS = json.load(f)

def f_id(val, dec=2):
    s = f"{val:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")

def set_run_font(run, size=12, bold=False, italic=False, color=(0, 0, 0), font_name="Arial"):
    run.font.name = font_name
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = RGBColor(*color)
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rFonts.set(qn("w:cs"), font_name)

def add_formatted_runs(p, text, size=12, base_bold=False, base_italic=False):
    text = (text
            .replace("alpha_t+1", "{{sym}}α{{/sym}}{{sub}}t+1{{/sub}}")
            .replace("alpha_t", "{{sym}}α{{/sym}}{{sub}}t{{/sub}}")
            .replace("(alpha - err,t-7)", "(α \u2212 err{{sub}}t-7{{/sub}})")
            .replace("1 - alpha", "1 \u2212 α")
            .replace("alpha = ", "α = ")
            .replace("gamma = ", "γ = ")
            .replace("gamma x", "γ ×")
            .replace("r <= -0,75", "{{i}}r{{/i}} ≤ \u22120,75")
            .replace("r >= 0,75", "{{i}}r{{/i}} ≥ 0,75")
            .replace(" >= ", " ≥ ")
            .replace(" <= ", " ≤ ")
            .replace("Dr,t+7", "{{i}}D{{/i}}{{sub}}r,t+7{{/sub}}")
            .replace("Dr,t-1", "{{i}}D{{/i}}{{sub}}r,t-1{{/sub}}")
            .replace("Dr,t", "{{i}}D{{/i}}{{sub}}r,t{{/sub}}")
            .replace("Ks,t-1", "{{i}}K{{/i}}{{sub}}s,t-1{{/sub}}")
            .replace("Ks,t", "{{i}}K{{/i}}{{sub}}s,t{{/sub}}")
            .replace("ETc,t", "{{i}}ET{{/i}}{{sub}}c,t{{/sub}}")
            .replace("ET0,t", "{{i}}ET{{/i}}{{sub}}0,t{{/sub}}")
            .replace("ET0", "{{i}}ET{{/i}}{{sub}}0{{/sub}}")
            .replace("Pe,t", "{{i}}P{{/i}}{{sub}}e,t{{/sub}}")
            .replace("q0,05", "{{i}}q{{/i}}{{sub}}0,05{{/sub}}")
            .replace("q0,95", "{{i}}q{{/i}}{{sub}}0,95{{/sub}}")
            .replace("err,t-7", "err{{sub}}t-7{{/sub}}")
            .replace("R2", "{{i}}R{{/i}}{{sup}}2{{/sup}}")
            .replace("Kc =", "{{i}}K{{/i}}{{sub}}c{{/sub}} =")
            .replace("Kc x", "{{i}}K{{/i}}{{sub}}c{{/sub}} ×")
            .replace("Ks <", "{{i}}K{{/i}}{{sub}}s{{/sub}} <")
            .replace("Dr >", "{{i}}D{{/i}}{{sub}}r{{/sub}} >"))

    token_re = re.compile(
        r"(\{\{bi\}\}.*?\{\{/bi\}\}|\{\{b\}\}.*?\{\{/b\}\}|\{\{i\}\}.*?\{\{/i\}\}|"
        r"\{\{sub\}\}.*?\{\{/sub\}\}|\{\{sup\}\}.*?\{\{/sup\}\}|\{\{sym\}\}.*?\{\{/sym\}\})"
    )
    for part in token_re.split(text):
        if not part:
            continue
        if part.startswith("{{bi}}") and part.endswith("{{/bi}}"):
            r = p.add_run(part[6:-7]); set_run_font(r, size=size, bold=True, italic=True)
        elif part.startswith("{{b}}") and part.endswith("{{/b}}"):
            r = p.add_run(part[5:-6]); set_run_font(r, size=size, bold=True, italic=base_italic)
        elif part.startswith("{{i}}") and part.endswith("{{/i}}"):
            r = p.add_run(part[5:-6]); set_run_font(r, size=size, bold=base_bold, italic=True)
        elif part.startswith("{{sub}}") and part.endswith("{{/sub}}"):
            r = p.add_run(part[7:-8]); set_run_font(r, size=size, bold=base_bold, italic=False); r.font.subscript = True
        elif part.startswith("{{sup}}") and part.endswith("{{/sup}}"):
            r = p.add_run(part[7:-8]); set_run_font(r, size=size, bold=base_bold, italic=False); r.font.superscript = True
        elif part.startswith("{{sym}}") and part.endswith("{{/sym}}"):
            r = p.add_run(part[7:-8]); set_run_font(r, size=size, bold=base_bold, italic=False)
        else:
            r = p.add_run(part); set_run_font(r, size=size, bold=base_bold, italic=base_italic)

def add_rich_paragraph(doc, text, size=12, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
                       line_spacing=1.5, space_before=0, space_after=6,
                       first_line_indent=0.0, keep_with_next=False,
                       top_border=False, bottom_border=False):
    assert "\u2014" not in text, f"Forbidden em-dash detected in: {text[:80]}"
    assert "**" not in text, f"Forbidden markdown bold detected in: {text[:80]}"
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = line_spacing
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.widow_control = True
    if first_line_indent:
        pf.first_line_indent = Cm(first_line_indent)
    pf.keep_with_next = keep_with_next
    if top_border or bottom_border:
        pPr = p._p.get_or_add_pPr()
        b_xml = f'<w:pBdr {nsdecls("w")}>'
        if top_border:
            b_xml += '<w:top w:val="single" w:sz="6" w:space="6" w:color="333333"/>'
        if bottom_border:
            b_xml += '<w:bottom w:val="single" w:sz="6" w:space="6" w:color="333333"/>'
        b_xml += '</w:pBdr>'
        pPr.append(parse_xml(b_xml))
    add_formatted_runs(p, text, size=size)
    return p

def add_section_heading(doc, title, underline=True):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(12)
    pf.space_after = Pt(5)
    pf.keep_with_next = True
    if underline:
        pPr = p._p.get_or_add_pPr()
        pPr.append(parse_xml(
            f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="2" w:color="CCCCCC"/></w:pBdr>'
        ))
    r = p.add_run(title)
    set_run_font(r, size=12, bold=True)
    return p

def add_subsection_heading(doc, title):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt(8)
    pf.space_after = Pt(3)
    pf.keep_with_next = True
    r = p.add_run(title)
    set_run_font(r, size=12, bold=True)
    return p

def set_cell_shading(cell, fill_hex):
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))

def set_cell_margins(cell, top=60, bottom=60, left=80, right=80):
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val)); node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    cell._tc.get_or_add_tcPr().append(tcMar)

def set_table_borders(table):
    table._tbl.tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="10" w:space="0" w:color="111111"/>'
        f'<w:bottom w:val="single" w:sz="10" w:space="0" w:color="111111"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="D9D9D9"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))

def add_academic_table(doc, caption, headers, rows, col_widths_cm=None, bold_last_row=False, note=None, left_cols=(0,), page_break_before=False):
    p_cap = add_rich_paragraph(doc, caption, size=10.5, align=WD_ALIGN_PARAGRAPH.LEFT,
                               line_spacing=1.15, space_before=10, space_after=4, keep_with_next=True)
    if page_break_before:
        p_cap.paragraph_format.page_break_before = True
    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_table_borders(tbl)

    hdr_row = tbl.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader")); trPr.append(OxmlElement("w:cantSplit"))

    for j, h_text in enumerate(headers):
        cell = hdr_row.cells[j]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_shading(cell, "F2F2F2")
        set_cell_margins(cell, top=80, bottom=80, left=75, right=75)
        cell._tc.get_or_add_tcPr().append(parse_xml(
            f'<w:tcBorders {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="0" w:color="111111"/></w:tcBorders>'
        ))
        if col_widths_cm:
            cell.width = Cm(col_widths_cm[j])
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in left_cols else WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
        add_formatted_runs(p, h_text, size=9.2, base_bold=True)

    for i, row_data in enumerate(rows):
        row = tbl.rows[i + 1]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        is_bold_row = bold_last_row and (i == len(rows) - 1)
        for j, val in enumerate(row_data):
            assert "\u2014" not in str(val), f"Em-dash in table cell: {val}"
            cell = row.cells[j]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_shading(cell, "F5F5F5" if is_bold_row else "FFFFFF")
            set_cell_margins(cell, top=60, bottom=60, left=75, right=75)
            if is_bold_row:
                cell._tc.get_or_add_tcPr().append(parse_xml(
                    f'<w:tcBorders {nsdecls("w")}><w:top w:val="single" w:sz="6" w:space="0" w:color="333333"/></w:tcBorders>'
                ))
            if col_widths_cm:
                cell.width = Cm(col_widths_cm[j])
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in left_cols else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing = 1.15
            p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
            add_formatted_runs(p, str(val), size=8.9, base_bold=is_bold_row)

    if note:
        add_rich_paragraph(doc, note, size=9.2, align=WD_ALIGN_PARAGRAPH.LEFT,
                           line_spacing=1.15, space_before=4, space_after=8)
    else:
        add_rich_paragraph(doc, "", size=4, space_before=0, space_after=4, line_spacing=1.0)
    return tbl

def add_academic_figure(doc, img_path, caption, width_inches=6.2):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.line_spacing = 1.0
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(img_path, width=Inches(width_inches))
    add_rich_paragraph(doc, caption, size=10.0, align=WD_ALIGN_PARAGRAPH.CENTER,
                       line_spacing=1.15, space_before=2, space_after=10)

def build_manuscript():
    doc = docx.Document(TEMPLATE_PATH)
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Arial"
    normal_style.font.size = Pt(12)

    p0 = doc.paragraphs[0]
    for ch in list(p0._p)[2:]:
        p0._p.remove(ch)

    # Center panitia's official banner box on 1 crisp line
    banner_el = p0._p[1]
    for tb_p in banner_el.findall(".//" + qn("w:p")):
        tb_pPr = tb_p.find(qn("w:pPr"))
        if tb_pPr is not None:
            ind = tb_pPr.find(qn("w:ind"))
            if ind is not None:
                tb_pPr.remove(ind)
            jc = tb_pPr.find(qn("w:jc"))
            if jc is None:
                jc = OxmlElement("w:jc")
                tb_pPr.append(jc)
            jc.set(qn("w:val"), "center")

    # Clean Arabic page numbers at bottom right
    fp = doc.sections[0].footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    fp._p.append(parse_xml(
        f'<w:fldSimple {nsdecls("w")} w:instr="PAGE">'
        f'<w:r><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:sz w:val="20"/><w:color w:val="555555"/></w:rPr><w:t>1</w:t></w:r>'
        f'</w:fldSimple>'
    ))

    for p in list(doc.paragraphs)[1:]:
        p._element.getparent().remove(p._element)

    TITLE_TEXT = (
        "AGRI-CP: KERANGKA AI PREDIKSI STRES AIR PADI TANPA SENSOR "
        "BERBASIS NERACA AIR FAO-56 DAN ADAPTIVE CONFORMAL PREDICTION"
    )
    assert len(TITLE_TEXT.split()) <= 20
    print(f"Title word count: {len(TITLE_TEXT.split())}/20 (COMPLIANT)")

    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.line_spacing = 1.25
    p0.paragraph_format.space_before = Pt(6)
    p0.paragraph_format.space_after = Pt(6)
    set_run_font(p0.add_run(TITLE_TEXT), size=14, bold=True)

    # Author block
    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.line_spacing = 1.15; p_auth.paragraph_format.space_before = Pt(2); p_auth.paragraph_format.space_after = Pt(1)
    set_run_font(p_auth.add_run("Muhamad Salman"), size=12, bold=True)
    r_s = p_auth.add_run("1"); set_run_font(r_s, size=12, bold=True); r_s.font.superscript = True

    p_aff = doc.add_paragraph()
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.line_spacing = 1.15; p_aff.paragraph_format.space_after = Pt(1)
    r_s1 = p_aff.add_run("1"); set_run_font(r_s1, size=11); r_s1.font.superscript = True
    set_run_font(p_aff.add_run("President University, Bekasi, Jawa Barat, Indonesia"), size=11)

    p_em = doc.add_paragraph()
    p_em.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_em.paragraph_format.line_spacing = 1.15; p_em.paragraph_format.space_after = Pt(6)
    set_run_font(p_em.add_run("Email: muhamadsalman1927@gmail.com"), size=11)
    r_es = p_em.add_run("1"); set_run_font(r_es, size=11); r_es.font.superscript = True

    # Pull live verified experiment results
    ds = RES["dataset_summary"]
    rm = RES["regression_models"]
    cm = RES["classification_models"]
    cr = RES["conformal_regression"]
    sc = RES["selective_conformal"]
    ab = RES["ablation"]
    rp = RES["regional_performance"]
    zs = RES["zero_shot_unseen"]
    sn = RES["sensitivity_fao56"]
    st = RES["stress_test_shift"]
    cb = RES["compute_benchmark"]

    # Dynamic summary ranges for Abstrak & Kesimpulan
    sn_covs = [v["ACI_coverage"] * 100.0 for v in sn.values()]
    sn_nmaes = [v["NMAE_pct_TAW"] for v in sn.values()]
    sn_r2s = [v["R2"] for v in sn.values()]
    sn_prs = [v["PR_AUC"] for v in sn.values()]
    zs_aci_covs = [v["ACI_coverage"] * 100.0 for v in zs["by_location"].values()]
    zs_stat_covs = [v["Static_CQR_coverage"] * 100.0 for v in zs["by_location"].values()]
    reg_mae_red_pct = (1.0 - rm["AGRI-CP (LightGBM)"]["MAE"] / ab["reg_raw_weather"]["MAE"]) * 100.0
    reg_mae_inc_pct = (ab["reg_raw_weather"]["MAE"] / rm["AGRI-CP (LightGBM)"]["MAE"] - 1.0) * 100.0

    # ==============================================================
    # ABSTRAK & KATA KUNCI (Crisp 1-page fit, zero "menjamin", explicit FAO-56 proxy!)
    # ==============================================================
    add_rich_paragraph(doc, "{{b}}ABSTRAK:{{/b}}", size=12, align=WD_ALIGN_PARAGRAPH.LEFT,
                       line_spacing=1.5, space_before=6, space_after=2, keep_with_next=True, top_border=True)
    abs_text = (
        "Kesenjangan produktivitas serealia Indonesia dibandingkan Vietnam melebar dari 305,1 kg/ha (2010) menjadi "
        "616,4 kg/ha (2024) akibat interaksi faktor struktur lahan gurem (16,89 juta rumah tangga atau 62,05%), "
        "infrastruktur irigasi, dan lambatnya adopsi manajemen air presisi. Penelitian ini mengembangkan dan menguji "
        "AGRI-CP, kerangka kecerdasan buatan tanpa sensor yang memadukan proksi neraca air zona akar FAO-56 (estimasi "
        "fisika, bukan pengukuran sensor sawah langsung), LightGBM, {{i}}Delayed Adaptive Conformal Inference{{/i}} "
        "(ACI-CQR), dan klasifikasi selektif 3-zona Mondrian untuk memprediksi risiko stres air 7 hari ke depan (H+7). "
        "Evaluasi menggunakan arsip ERA5-Land (2015-2025) pada lima lumbung padi latih/uji serta tiga wilayah baru "
        "lintas pulau (Ngawi, Karawang, Lampung Tengah) dengan pemisahan temporal berjeda 7 hari ({{i}}embargo "
        "gap{{/i}}) guna mencegah kebocoran target batas. Pada uji luar-sampel 2024-2025, AGRI-CP meraih MAE terbaik "
        + f_id(rm["AGRI-CP (LightGBM)"]["MAE"]) + " mm (R2 " + f_id(rm["AGRI-CP (LightGBM)"]["R2"], 3)
        + "), memangkas galat " + f_id(reg_mae_red_pct, 1) + "% dibanding fitur cuaca mentah ("
        + f_id(ab["reg_raw_weather"]["MAE"]) + " mm), dan stabil lintas lima rezim sensitivitas parameter FAO-56 "
        "yang dilatih ulang identik (cakupan ACI " + f_id(min(sn_covs), 1) + "-" + f_id(max(sn_covs), 1) + "%). "
        "Pada transfer wilayah baru berbobot beku dengan adaptasi skalar daring Delayed ACI-CQR serta uji stres "
        "pergeseran La Nina ke El Nino 2023, Delayed ACI-CQR mengangkat cakupan jendela terburuk 90 hari dari "
        + f_id(st["Static CQR"]["worst_90d_coverage"] * 100, 1) + "% ke "
        + f_id(st["Delayed ACI-CQR"]["worst_90d_coverage"] * 100, 1) + "% dan menstabilkan cakupan wilayah baru di "
        + f_id(min(zs_aci_covs), 1) + "-" + f_id(max(zs_aci_covs), 1) + "%. Protokol 3-zona mencapai cakupan empiris "
        + f_id(sc["marginal_coverage"] * 100) + "% dan memangkas galat keputusan tegas "
        + f_id(sc["error_rate_reduction_pct"], 1) + "% (akurasi " + f_id(sc["decisive_singleton_accuracy"] * 100)
        + "%) pada bundel luring " + f_id(cb["bundle_size_mb"]) + " MB (median latensi CPU "
        + f_id(cb["single_inference_median_ms"]) + " ms)."
    )
    add_rich_paragraph(doc, abs_text, size=12, line_spacing=1.5, space_after=4)
    add_rich_paragraph(
        doc,
        "{{b}}KATA KUNCI:{{/b}} {{i}}Kecerdasan Buatan, Pertanian Presisi Tanpa Sensor, Proksi Neraca Air FAO-56, "
        "Adaptive Conformal Prediction, Ketahanan Pangan{{/i}}",
        size=12, line_spacing=1.5, space_after=8, bottom_border=True
    )

    # ==============================================================
    # PENDAHULUAN (Poin 9: Multifactorial RI vs Vietnam nuance!)
    # ==============================================================
    add_section_heading(doc, "PENDAHULUAN")

    add_rich_paragraph(
        doc,
        "Daya saing sektor pangan Indonesia di Asia Tenggara menghadapi tantangan struktural yang semakin nyata "
        "sepanjang satu setengah dekade terakhir. Berdasarkan data terbuka {{i}}World Development Indicators{{/i}} "
        "(World Bank, 2024), sektor pertanian Indonesia berkontribusi sebesar 12,61% terhadap Produk Domestik Bruto "
        "(PDB) pada tahun 2024, sedikit lebih tinggi daripada kontribusi sektor pertanian Vietnam sebesar 12,03%. "
        "Namun, dari sisi efisiensi hasil per satuan luas, produktivitas serealia Vietnam meningkat dari 5.177,5 kg/ha "
        "pada tahun 2010 menjadi 6.037,8 kg/ha pada tahun 2024 (tumbuh 16,6%), sedangkan Indonesia bergerak lebih lambat "
        "dari 4.872,4 kg/ha menjadi 5.421,4 kg/ha pada periode yang sama (World Bank, 2024). Selisih produktivitas "
        "serealia tersebut melebar lebih dari dua kali lipat dari 305,1 kg/ha (2010) menjadi 616,4 kg/ha (2024). Pada "
        "tingkat komoditas padi domestik (yang berbeda cakupan indikatornya dari agregat serealia World Bank sehingga "
        "tidak dibandingkan secara langsung lintas indikator), Provinsi Jawa Timur sebagai sentra produksi padi "
        "terbesar nasional mencatat produksi 9,27 juta ton gabah kering giling dari luas panen 1,62 juta hektare "
        "dengan produktivitas padi rata-rata 57,33 kuintal per hektare (Badan Pusat Statistik [BPS], 2024), "
        "menegaskan besarnya skala hamparan sawah nasional yang bergantung pada efisiensi pengelolaan air.",
        first_line_indent=1.0
    )

    add_rich_paragraph(
        doc,
        "Secara ilmiah, kesenjangan produktivitas antara Indonesia dan Vietnam tidak dapat disederhanakan sebagai "
        "akibat tunggal dari satu faktor, melainkan bersifat multifaktorial. Kajian lintas negara Asia Tenggara oleh "
        "Yuan et al. (2022) dan Chang et al. (2024) menunjukkan bahwa kesenjangan hasil padi dipengaruhi secara "
        "simultan oleh skala dan konsolidasi lahan, genetika varietas unggul, kualitas infrastruktur jaringan irigasi "
        "primer-tersier, tingkat mekanisasi budi daya dan pascapanen, orientasi pasar ekspor, serta tata kelola "
        "kelembagaan koperasi tani. Di Indonesia, Sensus Pertanian 2023 mencatat sebanyak 16.891.120 rumah tangga usaha "
        "pertanian atau 62,05% dari total petani pengguna lahan merupakan petani gurem dengan penguasaan lahan kurang "
        "dari 0,5 hektare, naik 18,54% dibandingkan tahun 2013 (BPS, 2023). Fragmentasi lahan yang ekstrem, jaringan "
        "irigasi yang memerlukan rehabilitasi (Tirtalistyani et al., 2022), serta ketergantungan pada subsidi input "
        "konvensional tanpa peningkatan {{i}}Total Factor Productivity{{/i}} membatasi lonjakan hasil gabah petani "
        "kecil (Widyastutik et al., 2026; Haryana, 2026). Sementara itu, selain dukungan konsolidasi lahan dan koperasi "
        "(Nguyen et al., 2023), salah satu pengungkit teknis yang menonjol di Delta Mekong Vietnam adalah difusi "
        "manajemen air presisi melalui irigasi berselang {{i}}Alternate Wetting and Drying{{/i}} (AWD) berbantuan "
        "pemantauan digital (Pham et al., 2021; Duong et al., 2024).",
        first_line_indent=1.0
    )

    add_rich_paragraph(
        doc,
        "Meskipun reformasi konsolidasi lahan dan rehabilitasi waduk membutuhkan waktu jangka panjang, pengelolaan "
        "risiko stres air berbasis kecerdasan buatan ({{i}}Artificial Intelligence{{/i}}, AI) menawarkan satu titik "
        "ungkit taktis berbiaya rendah yang dapat diterapkan segera pada struktur petani gurem yang ada. Urgensi ini "
        "semakin tinggi karena interaksi {{i}}El Nino-Southern Oscillation{{/i}} (ENSO) dan {{i}}Indian Ocean "
        "Dipole{{/i}} (IOD) menimbulkan anomali kekeringan serta respons penurunan produksi padi yang heterogen "
        "antarwilayah Indonesia (Hanifa & Wiratmo, 2024; Mulyaqin et al., 2026; Suhardono et al., 2026). Petani dan "
        "Perkumpulan Petani Pemakai Air (P3A) memerlukan sinyal risiko defisit air setidaknya 7 hari ke depan (H+7) "
        "agar giliran pembukaan pintu irigasi tersier dan jadwal pompanisasi dapat dikoordinasikan sebelum tanaman "
        "mengalami stres transpirasi.",
        first_line_indent=1.0
    )

    add_rich_paragraph(
        doc,
        "Penelaahan terhadap literatur terkini menunjukkan tiga keterbatasan utama pada sistem AI irigasi yang telah "
        "dikembangkan. Pertama, mayoritas solusi irigasi cerdas bergantung pada pemasangan jaringan sensor kelembapan "
        "tanah {{i}}Internet of Things{{/i}} (IoT) di petak sawah (Nsoh et al., 2024; Del Coco et al., 2024), padahal "
        "biaya modal awal, perawatan perangkat keras, dan literasi digital menjadi penghalang struktural adopsi bagi "
        "petani kecil (Gumbi et al., 2023; Dibbern et al., 2024; Satria et al., 2025). Kedua, model AI agrometeorologi "
        "mutakhir seperti Acharki et al. (2025), Chang et al. (2025), Siddiqui et al. (2026), dan Su et al. (2026) "
        "umumnya menyajikan prediksi titik deterministik tanpa menguantifikasi ketidakpastian adaptif ketika distribusi "
        "iklim bergeser atau saat model dipindahkan ke kabupaten baru yang belum pernah dilatihkan. Ketiga, studi "
        "{{i}}Conformal Prediction{{/i}} pada ilmu kebumian (Kakhani et al., 2024; Singh et al., 2024) umumnya masih "
        "memakai kalibrasi statis pada data spasial, bukan mekanisme adaptif deret waktu dengan umpan balik tertunda "
        "dan protokol abstensi operasional bagi penyuluh lapangan. Pemetaan celah riset dirangkum pada {{b}}Tabel 1{{/b}}.",
        first_line_indent=1.0
    )

    add_academic_table(
        doc,
        "{{b}}Tabel 1.{{/b}} Pemetaan Celah Penelitian Terdahulu dan Posisi Kebaruan Kerangka AGRI-CP",
        ["Studi Terdahulu", "Pendekatan Utama", "Keterbatasan untuk Konteks Petani Gurem RI", "Kontribusi Kebaruan AGRI-CP"],
        [
            ["Pham et al. (2021); Duong et al. (2024)",
             "Irigasi AWD berbasis sensor IoT di Delta Mekong, Vietnam",
             "Memerlukan belanja perangkat keras dan perawatan sensor di tiap petak sawah",
             "Tanpa sensor lahan; memanfaatkan data terbuka ERA5-Land + proksi fisika FAO-56"],
            ["Nsoh et al. (2024); Del Coco et al. (2024)",
             "Tinjauan ML dan IoT untuk otomasi irigasi waktu nyata",
             "Prediksi titik deterministik; tidak mengukur ketahanan saat anomali iklim",
             "Delayed ACI-CQR kausal teruji pada transisi La Nina ke El Nino ekstrem 2023"],
            ["Acharki et al. (2025); Siddiqui et al. (2026)",
             "Estimasi ET0 FAO-56 dengan ML hibrida dan Residual LSTM",
             "Berhenti pada ET0; belum memodelkan proksi defisit akar H+7 dan sensitivitas tanah",
             "Prediksi proksi Dr,t+7 + analisis sensitivitas 5 rezim tanah & fase tumbuh padi"],
            ["Su et al. (2026)",
             "Prediksi kelembapan tanah harian berbasis LSTM minimal-input",
             "Belum menguji transfer zero-shot lintas pulau dan belum ada abstensi selektif",
             "Teruji zero-shot pada 3 wilayah baru lintas pulau + protokol 3-zona Mondrian"],
            ["Kakhani et al. (2024); Singh et al. (2024)",
             "Conformal Prediction statis untuk observasi bumi & karbon tanah",
             "Ambang split statis rentan meleset saat pergeseran distribusi deret waktu",
             "Delayed ACI-CQR (umpan balik tunda 7 hari) + alur kerja offline-first BPP"],
        ],
        col_widths_cm=[3.6, 3.8, 4.4, 4.4],
        left_cols=(0, 1, 2, 3),
        note="Sumber: Sintesis literatur Open Access terverifikasi (2021-2026) dan spesifikasi rancangan penelitian."
    )

    add_rich_paragraph(
        doc,
        "Berdasarkan pemetaan tersebut, belum ditemukan integrasi terpadu antara proksi fisika neraca air zona akar "
        "FAO-56, algoritma {{i}}gradient boosting{{/i}} ringan spasial-invarian, kalibrasi {{i}}Delayed Adaptive "
        "Conformal Inference{{/i}} kausal, dan klasifikasi selektif 3-zona Mondrian yang dievaluasi dengan pemisahan "
        "temporal berjeda ({{i}}purged split{{/i}}), analisis sensitivitas parameter tanah/tanaman, uji stres El Nino, "
        "serta transfer {{i}}zero-shot{{/i}} lintas pulau di Indonesia. Penelitian ini merumuskan empat tujuan terukur: "
        "(1) membangun model AGRI-CP untuk memprediksi proksi defisit air dan stres air kritis H+7 berbasis data "
        "terbuka tanpa sensor pada lima sentra lumbung padi dan menguji ketahanannya pada variasi parameter FAO-56; "
        "(2) mengevaluasi keunggulan akurasi, kontribusi fitur fisika melalui uji ablasi, serta komparasi objektif "
        "antara {{i}}Static CQR{{/i}} dan {{i}}Delayed ACI-CQR{{/i}} pada periode normal maupun guncangan El Nino 2023; "
        "(3) menguji kemampuan transfer {{i}}zero-shot{{/i}} model pada tiga kabupaten sentra padi baru yang tidak "
        "pernah dilihat saat pelatihan; dan (4) merumuskan alur kerja operasional {{i}}offline-first{{/i}}, rincian "
        "estimasi biaya pilot kecamatan, serta keterbatasan dan ambang uji lapangan sebelum adopsi luas.",
        first_line_indent=1.0
    )

    # ==============================================================
    # METODE PENELITIAN (Poin 1, 2, 3, 4, 6, 7, 10!)
    # ==============================================================
    add_section_heading(doc, "METODE PENELITIAN")

    add_subsection_heading(doc, "1. Akuisisi Data Agroklimat Aktual (Wilayah Latih dan Wilayah Uji Zero-Shot)")
    add_rich_paragraph(
        doc,
        "Penelitian ini menerapkan pendekatan {{i}}Research and Development{{/i}} (R&D) berbasis eksperimen komputasi "
        "empiris yang seluruh kode, data, dan hasil pengujiannya disediakan terbuka pada repositori GitHub untuk "
        "reproduksibilitas penuh (Salman, 2026). Dataset bersumber dari reanalisis agroklimat harian ERA5-Land "
        "(resolusi spasial ~9 km) melalui Open-Meteo Historical Archive periode 1 Januari 2015 hingga 31 Desember 2025 "
        "(4.018 hari per lokasi), yang telah divalidasi secara luas pada kajian iklim Indonesia (Munoz-Sabater et al., "
        "2021; Irwandi et al., 2023; Suhardono et al., 2026). Sebanyak delapan sentra lumbung padi strategis lintas "
        "tiga pulau utama Indonesia (total 32.144 baris harian tanpa nilai kosong) dikumpulkan dalam dua kelompok "
        "terpisah: (a) {{b}}lima wilayah pengembangan dan evaluasi temporal{{/b}}, yakni Indramayu (Jawa Barat), "
        "Grobogan (Jawa Tengah), Lamongan (Jawa Timur), Jember (Jawa Timur), dan Pinrang (Sulawesi Selatan) sebanyak "
        "20.090 baris; serta (b) {{b}}tiga wilayah baru uji transfer spasial zero-shot{{/b}} yang sama sekali tidak "
        "dilibatkan pada tahap pelatihan maupun kalibrasi, yakni Kabupaten Ngawi (Jawa Timur), Kabupaten Karawang "
        "(Jawa Barat), dan Kabupaten Lampung Tengah (Provinsi Lampung, Pulau Sumatera) sebanyak 12.054 baris.",
        first_line_indent=1.0
    )

    add_subsection_heading(doc, "2. Definisi Proksi Neraca Air FAO-56, Justifikasi Parameter, dan Uji Sensitivitas")
    add_rich_paragraph(
        doc,
        "Perlu ditegaskan secara eksplisit bahwa variabel target dalam penelitian ini adalah {{b}}estimasi proksi "
        "defisit air zona akar berbasis model fisika neraca air harian FAO-56{{/b}} (Pereira et al., 2020), "
        "{{b}}bukan hasil pengukuran langsung sensor kelembapan tanah di petak sawah{{/b}}. Penggunaan indikator proksi "
        "berbasis persamaan fisika merupakan strategi terukur pada tahap pembuktian konsep tanpa sensor agar dinamika "
        "keseimbangan antara permintaan evaporatif atmosfer dan pasokan hujan dapat direkonstruksi secara konsisten "
        "sebelum divalidasi terhadap pengukuran fisik pipa paralon AWD di petak demplot. Pada konfigurasi dasar "
        "({{i}}baseline{{/i}}), diterapkan parameter standar FAO-56 untuk padi sawah tanah lempung liat dengan "
        "kedalaman akar efektif 0,5 m: kapasitas air tersedia total ({{i}}Total Available Water{{/i}}, TAW) 100,0 mm, "
        "fraksi penipisan kritis {{i}}p{{/i}} sebesar 0,45 sehingga ambang air tersedia mudah diserap ({{i}}Readily "
        "Available Water{{/i}}, RAW) bernilai 45,0 mm, koefisien tanaman fase pertengahan musim Kc = 1,05, serta curah "
        "hujan efektif Pe,t = 0,80 × {{i}}P{{/i}}{{sub}}t{{/sub}} guna memperhitungkan limpasan permukaan dan "
        "perkolasi. Persamaan neraca air harian dirumuskan pada Persamaan (1) dan (2):",
        first_line_indent=1.0
    )

    eq_tbl = doc.add_table(rows=2, cols=2)
    eq_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    eq_tbl.autofit = False
    eq_tbl._tbl.tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="none"/><w:bottom w:val="none"/><w:left w:val="none"/>'
        f'<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    ))
    eqs = [
        ("Ks,t-1 = 1,0 jika Dr,t-1 <= RAW; selain itu Ks,t-1 = maks(0, (TAW \u2212 Dr,t-1) / (TAW \u2212 RAW))", "(1)"),
        ("Dr,t = min(TAW, maks(0, Dr,t-1 + (ETc,t \u00d7 Ks,t-1) \u2212 Pe,t))", "(2)"),
    ]
    for r_idx, (eq_txt, eq_num) in enumerate(eqs):
        row = eq_tbl.rows[r_idx]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        c0, c1 = row.cells[0], row.cells[1]
        c0.width, c1.width = Cm(14.9), Cm(1.3)
        set_cell_margins(c0, top=40, bottom=40, left=20, right=20)
        set_cell_margins(c1, top=40, bottom=40, left=20, right=20)
        p0_eq = c0.paragraphs[0]; p0_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p0_eq.paragraph_format.line_spacing = 1.15; p0_eq.paragraph_format.space_before = Pt(0); p0_eq.paragraph_format.space_after = Pt(0)
        add_formatted_runs(p0_eq, eq_txt, size=10.5)
        p1_eq = c1.paragraphs[0]; p1_eq.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p1_eq.paragraph_format.line_spacing = 1.15; p1_eq.paragraph_format.space_before = Pt(0); p1_eq.paragraph_format.space_after = Pt(0)
        set_run_font(p1_eq.add_run(eq_num), size=10.5)
    add_rich_paragraph(doc, "", size=4, line_spacing=1.0, space_before=0, space_after=4)

    add_rich_paragraph(
        doc,
        "Pemilihan parameter FAO-56 seragam lintas lima wilayah pada eksperimen utama bertujuan menyediakan tolok ukur "
        "agronomi netral tanpa menyetel parameter secara subjektif karena tidak tersedianya peta tekstur tanah dan "
        "kalender tanam seragam per petak sawah. Namun, kondisi tanah dan fase pertumbuhan padi antarwilayah di "
        "Indonesia jelas beragam. Oleh karena itu, penelitian ini melaksanakan {{b}}analisis sensitivitas parameter "
        "FAO-56{{/b}} pada lima skenario agronomi: tanah lempung berpasir retensi rendah (TAW = 80 mm; RAW = 36 mm), "
        "standar lempung liat (TAW = 100 mm; RAW = 45 mm), tanah liat berat aluvial (TAW = 120 mm; RAW = 54 mm), fase "
        "vegetatif awal (Kc = 0,90), serta fase generatif puncak pembungaan (Kc = 1,20). Pada setiap skenario "
        "sensitivitas, deret proksi harian FAO-56 direkonstruksi ulang sesuai pasangan (TAW, Kc) terkait, kemudian "
        "seluruh rangkaian model AGRI-CP (regresi titik, kuantil, klasifikasi terkalibrasi Platt, dan Delayed ACI-CQR) "
        "{{b}}dilatih dan dikalibrasi ulang dari awal{{/b}} menggunakan hiperparameter serta pemisahan temporal "
        "berjeda 7 hari yang identik dengan eksperimen utama. Pada seluruh skenario, target prediksi adalah proksi "
        "Dr,t+7 (regresi) dan indikator stres air kritis biner (Dr,t+7 > RAW). Guna memastikan generalisasi spasial "
        "murni ke wilayah baru, koordinat lintang dan bujur dihapus dari fitur prediktor sehingga seluruh 31 fitur "
        "(13 fitur cuaca/elevasi/kalender dasar dan 18 fitur proksi fisika-hidrologi seperti VPD, akumulasi hujan "
        "3-30 hari, tren defisit, dan hari kering berturut-turut) bersifat spasial-invarian dan ketat hanya memakai "
        "data hingga hari ke-t.",
        first_line_indent=1.0
    )

    add_subsection_heading(doc, "3. Arsitektur AGRI-CP, Distingsi Teoretis-Empiris Conformal, dan Alur Offline-First")
    add_rich_paragraph(
        doc,
        "Alur kerja terpadu AGRI-CP disajikan pada {{b}}Gambar 1{{/b}}. Mesin prediksi inti menggunakan LightGBM "
        "(Shi et al., 2022) untuk tiga model regresi (estimasi titik, kuantil q0,05, dan kuantil q0,95) serta satu "
        "model klasifikasi terkalibrasi sigmoid (Platt). Untuk kuantifikasi ketidakpastian, skor ketidaksesuaian "
        "{{i}}Conformalized Quantile Regression{{/i}} (CQR) (Sesia & Candes, 2020) diperluas dengan {{i}}Delayed "
        "Adaptive Conformal Inference{{/i}} (ACI-CQR) kausal (Gibbs & Candes, 2021; Zaffran et al., 2022): pada hari "
        "ke-t, galat cakupan aktual dari prediksi tujuh hari lalu (err,t-7) digunakan memperbarui ambang efektif "
        "melalui alpha_t+1 = alpha_t + gamma x (alpha - err,t-7) (gamma = 0,025; jendela gulir 365 hari). Untuk "
        "klasifikasi stres kritis, diterapkan {{i}}Mondrian Conformal Prediction{{/i}} terpisah bagi kelas Aman dan "
        "Siaga pada tingkat signifikansi alpha = 0,05 (Angelopoulos & Bates, 2023). Perlu dibedakan secara ketat "
        "antara sifat teoretis dan capaian empiris: secara matematis, {{i}}Split/Mondrian Conformal{{/i}} memiliki "
        "batas cakupan sampel-hingga teoretis ≥ 1 - alpha bila asumsi {{i}}exchangeability{{/i}} terpenuhi, sedangkan "
        "ACI memiliki sifat pelacakan cakupan rerata jangka panjang secara asimtotik pada deret waktu non-stasioner "
        "(Gibbs & Candes, 2021); adapun angka cakupan pada data iklim nyata 2024-2025 dilaporkan sebagai {{b}}capaian "
        "empiris hasil eksperimen{{/b}}, bukan kepastian mutlak.",
        first_line_indent=1.0
    )

    add_academic_figure(
        doc,
        os.path.join(FIG_DIR, "fig1_arsitektur_agricp.png"),
        "{{b}}Gambar 1.{{/b}} Arsitektur AGRI-CP: Sinkronisasi Data Terbuka Offline-First, Proksi Neraca Air FAO-56 "
        "Spasial-Invarian (31 Fitur), LightGBM Kuantil, Kalibrasi Delayed ACI-CQR Lokal, dan Protokol 3-Zona Mondrian.",
        width_inches=6.3
    )

    add_rich_paragraph(
        doc,
        "Agar realistis diterapkan di Balai Penyuluhan Pertanian (BPP) kecamatan dengan koneksi internet tidak stabil, "
        "AGRI-CP dirancang dengan arsitektur {{b}}hibrida luring-utama ({{/b}}{{bi}}offline-first "
        "store-and-forward{{/bi}}{{b}}){{/b}} yang memisahkan komputasi lokal dari sinkronisasi data ringan serta "
        "membedakan tegas sumber data latih dan data operasional harian. Karena arsip reanalisis ERA5-Land memiliki "
        "jeda rilis sekitar lima hari, ERA5-Land digunakan khusus untuk pelatihan historis 11 tahun dan kalibrasi "
        "awal. Untuk operasi harian di BPP, diterapkan empat mekanisme baku: (1) {{b}}Inferensi dan Antarmuka 100% "
        "Luring:{{/b}} bundel model terlatih (~3,6 MB) dan antarmuka HTML/JavaScript tersimpan permanen di komputer "
        "BPP sehingga penghitungan rekomendasi irigasi tidak memerlukan internet ataupun peladen awan; (2) {{b}}Sumber "
        "Cuaca Operasional Harian Berlebar-Pita Rendah:{{/b}} sekali sehari atau mingguan saat sinyal 3G/4G tersedia, "
        "komputer BPP (atau ponsel penyuluh) mengunduh berkas JSON/CSV ringan (< 50 KB per kecamatan) dari umpan "
        "cuaca terbuka dekat-waktu-nyata (data observasi/prakiraan terbuka BMKG atau API ECMWF IFS/Open-Meteo "
        "Forecast) yang dipadukan dengan catatan hujan penakar manual BPP guna memperbarui proksi Dr,t hari berjalan; "
        "(3) {{b}}Siklus Umpan Balik Kalibrasi Lokal Tunda 7 Hari:{{/b}} setelah realisasi cuaca tujuh hari terbaru "
        "tervalidasi (dari observasi BMKG/penakar lokal atau pembaruan ERA5-Land tunda), skrip lokal mencocokkannya "
        "dengan interval prediksi tujuh hari sebelumnya untuk memperoleh err,t-7, lalu memperbarui nilai alpha_t dan "
        "penyangga skor lokal dalam hitungan milidetik tanpa melatih ulang pohon LightGBM; dan (4) {{b}}Protokol "
        "Cadangan Keterlambatan Pembaruan Data ({{/b}}{{bi}}Graceful Degradation{{/bi}}{{b}}):{{/b}} apabila sinkronisasi "
        "internet tertunda 1-2 hari, sistem tetap berjalan memakai prakiraan 7 hari terakhir yang tersimpan di "
        "{{i}}cache{{/i}} lokal dengan penanda status tertunda; jika keterlambatan melampaui 3 hari tanpa masukan "
        "penakar hujan manual BPP, pembaruan daring alpha_t dibekukan ({{i}}freeze{{/i}}) agar kalibrasi tidak "
        "menyimpang oleh data usang dan keluaran otomatis dieskalasi ke Zona 3 (Verifikasi PPL) disertai peringatan "
        "data kedaluwarsa hingga sinkronisasi pulih.",
        first_line_indent=1.0
    )

    add_subsection_heading(doc, "4. Pemisahan Temporal Berjeda 7 Hari (Anti-Leakage), Block Bootstrap, dan Uji Stres")
    add_rich_paragraph(
        doc,
        "Karena target prediksi berhorizon H+7, pemisahan kronologis sederhana berdasarkan tanggal fitur semata masih "
        "berpotensi menimbulkan kebocoran batas ({{i}}boundary target leakage{{/i}}) selama 7 hari terakhir partisi "
        "latih (25-31 Desember 2021, yang target H+7-nya jatuh pada 1-7 Januari 2022) maupun 7 hari terakhir partisi "
        "kalibrasi (25-31 Desember 2023, yang targetnya masuk ke awal 2024). Untuk menutup celah tersebut sepenuhnya, "
        "diterapkan {{b}}jeda penyangga 7 hari ({{/b}}{{bi}}7-day purge/embargo gap{{/bi}}{{b}}){{/b}} di setiap batas "
        "partisi: himpunan latih dibatasi hingga 24 Desember 2021 (tanggal target maksimum tepat 31 Desember 2021; "
        "N = 12.605), himpunan kalibrasi mencakup 1 Januari 2022 hingga 24 Desember 2023 (tanggal target maksimum "
        "tepat 31 Desember 2023; N = 3.615), dan himpunan uji luar-sampel dimulai 1 Januari 2024 hingga akhir 2025 "
        "(N = 3.620), dengan 70 baris perbatasan dibuang secara terprogram. Untuk memperhitungkan autokorelasi "
        "temporal deret waktu defisit air harian, interval kepercayaan 95% seluruh metrik dihitung menggunakan "
        "{{b}}Moving Block Bootstrap per lokasi{{/b}} (panjang blok 14 hari, 1.000 ulangan) menggantikan pengambilan "
        "sampel acak independen. Selain pembandingan terhadap empat model baku (Persistensi, Ridge/Logistik, "
        "{{i}}Random Forest{{/i}}, MLP) dan uji ablasi fitur (13 fitur cuaca dasar vs 31 fitur lengkap), dijalankan "
        "dua pengujian ketahanan tambahan: (a) {{b}}evaluasi lintas wilayah pada 3 kabupaten baru{{/b}} (2.172 hari "
        "uji 2024-2025 di Ngawi, Karawang, dan Lampung Tengah) yang secara tegas memisahkan {{b}}transfer zero-shot "
        "berbobot beku{{/b}} (bobot pohon LightGBM, kalibrator Platt, ambang Static CQR, dan ambang 3-zona Mondrian "
        "dibekukan penuh dari 5 wilayah latih tanpa pelatihan ulang) dari {{b}}adaptasi pascapelatihan daring Delayed "
        "ACI-CQR{{/b}} (bobot LightGBM tetap beku, hanya parameter skalar alpha_t dan penyangga skor yang menyesuaikan "
        "secara kausal memakai umpan balik cuaca tunda 7 hari di wilayah baru); serta (b) {{b}}uji stres pergeseran "
        "iklim ekstrem{{/b}} dengan melatih model pada 2015-2019, mengkalibrasi hanya pada tahun basah La Nina "
        "(2020-2022), lalu mengujinya pada tahun kekeringan berat El Nino 2023 (juga dengan jeda penyangga 7 hari).",
        first_line_indent=1.0
    )

    # ==============================================================
    # HASIL DAN PEMBAHASAN
    # ==============================================================
    add_section_heading(doc, "HASIL DAN PEMBAHASAN")

    add_subsection_heading(doc, "1. Performa Prediksi H+7 Tanpa Kebocoran Batas dan Uji Ablasi Fisika FAO-56")
    add_rich_paragraph(
        doc,
        "Setelah penerapan jeda penyangga 7 hari dan penghapusan koordinat lintang/bujur agar model belajar dari "
        "hubungan fisika-iklim, AGRI-CP mencapai kinerja regresi luar-sampel terbaik berdasarkan metrik MAE, RMSE, "
        "dan R2 di antara seluruh model pembanding. "
        "Sebagaimana tersaji pada {{b}}Tabel 2{{/b}} dan {{b}}Gambar 2(a){{/b}}, AGRI-CP meraih galat regresi "
        "terendah pada data uji 2024-2025 (N = 3.620) dengan MAE " + f_id(rm["AGRI-CP (LightGBM)"]["MAE"])
        + " mm (95% CI Moving Block Bootstrap: " + f_id(rm["AGRI-CP (LightGBM)"]["MAE_ci95"][0]) + "-"
        + f_id(rm["AGRI-CP (LightGBM)"]["MAE_ci95"][1]) + " mm), RMSE " + f_id(rm["AGRI-CP (LightGBM)"]["RMSE"])
        + " mm, dan R2 sebesar " + f_id(rm["AGRI-CP (LightGBM)"]["R2"], 3) + ", mengungguli Persistensi (MAE "
        + f_id(rm["Persistensi"]["MAE"]) + " mm), Ridge (" + f_id(rm["Ridge Regression"]["MAE"]) + " mm), "
        "{{i}}Random Forest{{/i}} (" + f_id(rm["Random Forest"]["MAE"]) + " mm), dan MLP ("
        + f_id(rm["MLP Neural Net"]["MAE"]) + " mm). Uji ablasi memperlihatkan peran krusial penyisipan proksi fisika "
        "FAO-56: ketika 18 fitur neraca air dan memori hidrologi dihapus, galat MAE melonjak sebesar "
        + f_id(reg_mae_inc_pct, 1) + "% menjadi " + f_id(ab["reg_raw_weather"]["MAE"]) + " mm (R2 merosot dari "
        + f_id(rm["AGRI-CP (LightGBM)"]["R2"], 3) + " menjadi " + f_id(ab["reg_raw_weather"]["R2"], 3) + ") dan galat "
        "probabilitas {{i}}Brier Score{{/i}} klasifikasi meningkat tajam dari "
        + f_id(cm["AGRI-CP (Calibrated LightGBM)"]["Brier"], 4) + " menjadi "
        + f_id(ab["cls_raw_weather"]["Brier"], 4) + ". Pada klasifikasi stres kritis ({{b}}Gambar 2(b){{/b}}), "
        "AGRI-CP terkalibrasi Platt mencatat kualitas kalibrasi probabilitas terbaik di antara seluruh model (Brier "
        + f_id(cm["AGRI-CP (Calibrated LightGBM)"]["Brier"], 4) + "; ECE "
        + f_id(cm["AGRI-CP (Calibrated LightGBM)"]["ECE"], 4) + ") dengan PR-AUC "
        + f_id(cm["AGRI-CP (Calibrated LightGBM)"]["PR_AUC"], 3) + " dan F1 "
        + f_id(cm["AGRI-CP (Calibrated LightGBM)"]["F1"], 3) + ", sebanding dengan Regresi Logistik (PR-AUC "
        + f_id(cm["Logistic Regression"]["PR_AUC"], 3) + "; F1 " + f_id(cm["Logistic Regression"]["F1"], 3)
        + ") karena struktur fitur fisika FAO-56 membuat batas keputusan stres air terpisah jelas.",
        first_line_indent=1.0
    )

    add_academic_table(
        doc,
        "{{b}}Tabel 2.{{/b}} Perbandingan Kinerja Model Pembanding, AGRI-CP, dan Uji Ablasi (Purged Split 2024-2025, N = 3.620)",
        ["Model / Skenario", "MAE Regresi (mm) [95% CI]", "RMSE (mm)", "R2", "PR-AUC", "F1-Score", "Brier / ECE"],
        [
            ["Persistensi (Baseline)",
             f"{f_id(rm['Persistensi']['MAE'])} [{f_id(rm['Persistensi']['MAE_ci95'][0])}-{f_id(rm['Persistensi']['MAE_ci95'][1])}]",
             f_id(rm["Persistensi"]["RMSE"]), f_id(rm["Persistensi"]["R2"], 3),
             f_id(cm["Persistensi"]["PR_AUC"], 3), f_id(cm["Persistensi"]["F1"], 3),
             f"{f_id(cm['Persistensi']['Brier'], 4)} / {f_id(cm['Persistensi']['ECE'], 4)}"],
            ["Ridge / Regresi Logistik",
             f"{f_id(rm['Ridge Regression']['MAE'])} [{f_id(rm['Ridge Regression']['MAE_ci95'][0])}-{f_id(rm['Ridge Regression']['MAE_ci95'][1])}]",
             f_id(rm["Ridge Regression"]["RMSE"]), f_id(rm["Ridge Regression"]["R2"], 3),
             f_id(cm["Logistic Regression"]["PR_AUC"], 3), f_id(cm["Logistic Regression"]["F1"], 3),
             f"{f_id(cm['Logistic Regression']['Brier'], 4)} / {f_id(cm['Logistic Regression']['ECE'], 4)}"],
            ["Random Forest",
             f"{f_id(rm['Random Forest']['MAE'])} [{f_id(rm['Random Forest']['MAE_ci95'][0])}-{f_id(rm['Random Forest']['MAE_ci95'][1])}]",
             f_id(rm["Random Forest"]["RMSE"]), f_id(rm["Random Forest"]["R2"], 3),
             f_id(cm["Random Forest"]["PR_AUC"], 3), f_id(cm["Random Forest"]["F1"], 3),
             f"{f_id(cm['Random Forest']['Brier'], 4)} / {f_id(cm['Random Forest']['ECE'], 4)}"],
            ["MLP Neural Network",
             f"{f_id(rm['MLP Neural Net']['MAE'])} [{f_id(rm['MLP Neural Net']['MAE_ci95'][0])}-{f_id(rm['MLP Neural Net']['MAE_ci95'][1])}]",
             f_id(rm["MLP Neural Net"]["RMSE"]), f_id(rm["MLP Neural Net"]["R2"], 3),
             f_id(cm["MLP Neural Net"]["PR_AUC"], 3), f_id(cm["MLP Neural Net"]["F1"], 3),
             f"{f_id(cm['MLP Neural Net']['Brier'], 4)} / {f_id(cm['MLP Neural Net']['ECE'], 4)}"],
            ["Ablasi: LightGBM Cuaca Mentah",
             f"{f_id(ab['reg_raw_weather']['MAE'])} (tanpa FAO-56)",
             f_id(ab["reg_raw_weather"]["RMSE"]), f_id(ab["reg_raw_weather"]["R2"], 3),
             f_id(ab["cls_raw_weather"]["PR_AUC"], 3), f_id(ab["cls_raw_weather"]["F1"], 3),
             f"{f_id(ab['cls_raw_weather']['Brier'], 4)} / -"],
            ["AGRI-CP (LightGBM + FAO-56)",
             f"{f_id(rm['AGRI-CP (LightGBM)']['MAE'])} [{f_id(rm['AGRI-CP (LightGBM)']['MAE_ci95'][0])}-{f_id(rm['AGRI-CP (LightGBM)']['MAE_ci95'][1])}]",
             f_id(rm["AGRI-CP (LightGBM)"]["RMSE"]), f_id(rm["AGRI-CP (LightGBM)"]["R2"], 3),
             f_id(cm["AGRI-CP (Calibrated LightGBM)"]["PR_AUC"], 3), f_id(cm["AGRI-CP (Calibrated LightGBM)"]["F1"], 3),
             f"{f_id(cm['AGRI-CP (Calibrated LightGBM)']['Brier'], 4)} / {f_id(cm['AGRI-CP (Calibrated LightGBM)']['ECE'], 4)}"],
        ],
        col_widths_cm=[4.0, 3.1, 1.6, 1.2, 1.5, 1.6, 3.2],
        bold_last_row=True,
        note="Catatan: Hasil eksperimen komputasi Python pada target proksi FAO-56 ERA5-Land 2024-2025 dengan jeda penyangga 7 hari antarpartisi; interval kepercayaan 95% dihitung melalui Moving Block Bootstrap per lokasi (panjang blok 14 hari, 1.000 ulangan)."
    )

    add_academic_figure(
        doc,
        os.path.join(FIG_DIR, "fig2_benchmark_model_dan_ablasi.png"),
        "{{b}}Gambar 2.{{/b}} Komparasi Kinerja pada Purged Split 2024-2025: (a) MAE Regresi Proksi Dr,t+7 Beserta "
        "Interval Kepercayaan 95% dan Uji Ablasi; (b) PR-AUC dan F1-Score Deteksi Stres Air Kritis.",
        width_inches=6.2
    )

    add_subsection_heading(doc, "2. Komparasi Objektif Static CQR vs Delayed ACI-CQR pada Kondisi Normal dan Guncangan El Nino")
    add_rich_paragraph(
        doc,
        "Evaluasi kuantifikasi ketidakpastian pada {{b}}Tabel 3{{/b}} dan {{b}}Gambar 3{{/b}} menegaskan bahwa regresi "
        "kuantil mentah ({{i}}Raw Quantile LightGBM{{/i}}) gagal memenuhi target cakupan 90%, dengan capaian empiris "
        "hanya " + f_id(cr["Raw Quantile LightGBM"]["coverage"] * 100) + "% dan merosot hingga 74,3% pada musim "
        "peralihan. Pada periode uji normal 2024-2025 di lima wilayah yang telah dilatihkan, kedua metode conformal "
        "memulihkan cakupan empiris mendekati target 90%, dan perlu diakui secara objektif bahwa {{i}}Static CQR{{/i}} "
        "mencatat lebar interval lebih sempit (MPIW " + f_id(cr["Static CQR (Split)"]["mpiw_mm"]) + " mm vs "
        + f_id(cr["AGRI-CP (Delayed ACI-CQR)"]["mpiw_mm"]) + " mm) serta skor Winkler lebih rendah (44,95 vs 46,62). "
        "Keunggulan efisiensi Static CQR pada kondisi tersebut wajar terjadi karena distribusi iklim 2024-2025 pada "
        "wilayah yang sama relatif tidak menyimpang ekstrem dari rentang kalibrasi 2022-2023.",
        first_line_indent=1.0
    )

    add_academic_table(
        doc,
        "{{b}}Tabel 3.{{/b}} Evaluasi Kuantifikasi Ketidakpastian pada Periode Normal (2024-2025) dan Uji Stres Shift La Nina ke El Nino 2023",
        ["Skenario & Metode", "Cakupan Total (%)", "MPIW (mm)", "Skor Winkler", "Cakupan Peralihan / Puncak (%)", "Jendela Terburuk 90 Hari (%)"],
        [
            ["Normal 2024-2025: Raw Quantile",
             f_id(cr["Raw Quantile LightGBM"]["coverage"]*100), f_id(cr["Raw Quantile LightGBM"]["mpiw_mm"]),
             f_id(cr["Raw Quantile LightGBM"]["winkler_score"]),
             f_id(cr["Raw Quantile LightGBM"]["seasonal"]["Peralihan (AM/ON)"]["coverage"]*100, 1) + " (AM/ON)",
             f_id(cr["Raw Quantile LightGBM"]["worst_90d_coverage"]*100, 1)],
            ["Normal 2024-2025: Static CQR",
             f_id(cr["Static CQR (Split)"]["coverage"]*100), f_id(cr["Static CQR (Split)"]["mpiw_mm"]),
             f_id(cr["Static CQR (Split)"]["winkler_score"]),
             f_id(cr["Static CQR (Split)"]["seasonal"]["Peralihan (AM/ON)"]["coverage"]*100, 1) + " (AM/ON)",
             f_id(cr["Static CQR (Split)"]["worst_90d_coverage"]*100, 1)],
            ["Normal 2024-2025: Delayed ACI-CQR",
             f_id(cr["AGRI-CP (Delayed ACI-CQR)"]["coverage"]*100), f_id(cr["AGRI-CP (Delayed ACI-CQR)"]["mpiw_mm"]),
             f_id(cr["AGRI-CP (Delayed ACI-CQR)"]["winkler_score"]),
             f_id(cr["AGRI-CP (Delayed ACI-CQR)"]["seasonal"]["Peralihan (AM/ON)"]["coverage"]*100, 1) + " (AM/ON)",
             f_id(cr["AGRI-CP (Delayed ACI-CQR)"]["worst_90d_coverage"]*100, 1)],
            ["Shift El Nino 2023: Raw Quantile",
             f_id(st["Raw Quantile"]["overall_2023_coverage"]*100), f_id(st["Raw Quantile"]["mpiw_mm"]),
             f_id(st["Raw Quantile"]["winkler_score"]),
             f_id(st["Raw Quantile"]["peak_elnino_jjason_coverage"]*100, 1) + " (Jun-Okt)",
             f_id(st["Raw Quantile"]["worst_90d_coverage"]*100, 1)],
            ["Shift El Nino 2023: Static CQR",
             f_id(st["Static CQR"]["overall_2023_coverage"]*100), f_id(st["Static CQR"]["mpiw_mm"]),
             f_id(st["Static CQR"]["winkler_score"]),
             f_id(st["Static CQR"]["peak_elnino_jjason_coverage"]*100, 1) + " (Jun-Okt)",
             f_id(st["Static CQR"]["worst_90d_coverage"]*100, 1)],
            ["Shift El Nino 2023: Delayed ACI-CQR",
             f_id(st["Delayed ACI-CQR"]["overall_2023_coverage"]*100), f_id(st["Delayed ACI-CQR"]["mpiw_mm"]),
             f_id(st["Delayed ACI-CQR"]["winkler_score"]),
             f_id(st["Delayed ACI-CQR"]["peak_elnino_jjason_coverage"]*100, 1) + " (Jun-Okt)",
             f_id(st["Delayed ACI-CQR"]["worst_90d_coverage"]*100, 1)],
        ],
        col_widths_cm=[4.5, 2.3, 2.0, 2.1, 2.8, 2.5],
        bold_last_row=True,
        note="Catatan: Target cakupan nominal 90% (alpha = 0,10). Uji stres Shift melatih model pada 2015-2019, kalibrasi hanya pada tahun basah La Nina (2020-2022), lalu menguji kekeringan ekstrem El Nino 2023."
    )

    add_rich_paragraph(
        doc,
        "Alasan pemilihan {{b}}Delayed ACI-CQR{{/b}} sebagai standar operasional AGRI-CP menjadi sangat jelas ketika "
        "sistem dihadapkan pada {{b}}guncangan rezim iklim dan pergeseran spasial{{/b}} ({{b}}Tabel 3{{/b}} dan "
        "{{b}}Gambar 5(b){{/b}}). Pada skenario kalibrasi tahun basah La Nina (2020-2022) lalu diuji pada tahun "
        "kekeringan berat El Nino 2023, cakupan pada jendela terburuk 90 hari berturut-turut (ukuran risiko kegagalan "
        "satu musim tanam penuh) merosot drastis hingga " + f_id(st["Raw Quantile"]["worst_90d_coverage"] * 100, 1)
        + "% pada kuantil mentah dan " + f_id(st["Static CQR"]["worst_90d_coverage"] * 100, 1) + "% pada Static CQR "
        "karena ambang kuantil statis tidak mampu menyesuaikan diri terhadap kekeringan berkepanjangan. Sebaliknya, "
        "Delayed ACI-CQR secara otomatis mendeteksi akumulasi galat dan mengangkat cakupan jendela terburuk 90 hari "
        "menjadi {{b}}" + f_id(st["Delayed ACI-CQR"]["worst_90d_coverage"] * 100, 1) + "% (+"
        + f_id((st["Delayed ACI-CQR"]["worst_90d_coverage"] - st["Static CQR"]["worst_90d_coverage"]) * 100, 1)
        + " poin persentase di atas Static CQR){{/b}}, dengan tambahan lebar interval yang terkendali ("
        + f_id(st["Delayed ACI-CQR"]["mpiw_mm"]) + " mm vs " + f_id(st["Static CQR"]["mpiw_mm"]) + " mm). Dengan "
        "demikian, rekomendasi operasional yang proporsional adalah: Static CQR memadai untuk tahun iklim stasioner "
        "di kabupaten yang sudah lama terkalibrasi, sedangkan Delayed ACI-CQR lebih tangguh dan lebih sesuai sebagai "
        "opsi kehati-hatian pada anomali iklim ekstrem maupun perluasan ke kabupaten baru, meskipun cakupan terburuk "
        "90 hari (" + f_id(st["Delayed ACI-CQR"]["worst_90d_coverage"] * 100, 1) + "%) tetap berada di bawah target "
        "nominal 90% sehingga masih memerlukan verifikasi lapangan pada fase transisi kekeringan ekstrem.",
        first_line_indent=1.0
    )

    add_academic_figure(
        doc,
        os.path.join(FIG_DIR, "fig3_dinamika_aci_cqr.png"),
        "{{b}}Gambar 3.{{/b}} Dinamika Ketidakpastian AGRI-CP (2024-2025): (a) Deret Waktu Proksi Defisit Aktual vs "
        "Pita Prediksi 90% di Lamongan; (b) Stabilitas Cakupan Empiris Lintas Tiga Musim.",
        width_inches=6.2
    )

    add_subsection_heading(doc, "3. Evaluasi 5 Wilayah Latih, Transfer Wilayah Baru (Zero-Shot Beku vs Adaptasi ACI), dan Protokol 3-Zona")
    add_rich_paragraph(
        doc,
        "Hasil evaluasi regional pada {{b}}Tabel 4{{/b}} dan {{b}}Gambar 4(a){{/b}} menunjukkan kinerja yang konsisten "
        "di kelima wilayah latih (MAE " + f_id(rp["Lamongan"]["MAE_mm"]) + " mm di Lamongan hingga "
        + f_id(rp["Pinrang"]["MAE_mm"]) + " mm di Pinrang; cakupan ACI rapat pada "
        + f_id(min(v["ACI_coverage"]*100 for v in rp.values()), 1) + "-"
        + f_id(max(v["ACI_coverage"]*100 for v in rp.values()), 1) + "%). Lebih penting lagi, pengujian pada 2.172 "
        "hari uji di tiga kabupaten baru lintas pulau yang sama sekali tidak masuk data latih maupun kalibrasi "
        "({{b}}Tabel 4{{/b}} bagian bawah dan {{b}}Gambar 5(a){{/b}}) membedakan secara tegas dua mekanisme transfer. "
        "Pertama, pada mode {{b}}transfer zero-shot berbobot beku{{/b}} (tanpa pelatihan ulang bobot pohon LightGBM, "
        "tanpa kalibrasi ulang Platt, dan tanpa penyesuaian ambang di wilayah baru), model langsung mencatat MAE "
        + f_id(zs["by_location"]["Lampung Tengah"]["MAE_mm"]) + " mm (PR-AUC "
        + f_id(zs["by_location"]["Lampung Tengah"]["PR_AUC"], 3) + ") di Lampung Tengah (Pulau Sumatera), MAE "
        + f_id(zs["by_location"]["Karawang"]["MAE_mm"]) + " mm (PR-AUC "
        + f_id(zs["by_location"]["Karawang"]["PR_AUC"], 3) + ") di Karawang, dan MAE "
        + f_id(zs["by_location"]["Ngawi"]["MAE_mm"]) + " mm (PR-AUC "
        + f_id(zs["by_location"]["Ngawi"]["PR_AUC"], 3) + ") di Ngawi, dengan agregat tiga wilayah baru MAE "
        + f_id(zs["aggregate"]["MAE_mm"]) + " mm (R2 " + f_id(zs["aggregate"]["R2"], 3) + "; PR-AUC "
        + f_id(zs["aggregate"]["PR_AUC"], 3) + "). Namun, ketika ketidakpastian dievaluasi pada mode beku murni, "
        "Static CQR mengalami dispersi cakupan spasial sebesar "
        + f_id(round(max(zs_stat_covs), 1) - round(min(zs_stat_covs), 1), 1) + " poin persentase (kekurangan cakupan "
        + f_id(zs["by_location"]["Ngawi"]["Static_CQR_coverage"]*100, 1) + "% di Ngawi namun berlebih "
        + f_id(zs["by_location"]["Lampung Tengah"]["Static_CQR_coverage"]*100, 1) + "% di Lampung Tengah). Kedua, "
        "melalui {{b}}adaptasi pascapelatihan daring Delayed ACI-CQR{{/b}}, seluruh bobot pohon LightGBM tetap dibekukan "
        "penuh (nol pelatihan ulang), tetapi parameter skalar alpha_t dan penyangga skor menyesuaikan secara kausal "
        "menggunakan umpan balik proksi cuaca tunda 7 hari dari wilayah baru tersebut. Hasilnya, cakupan di Ngawi "
        "pulih ke " + f_id(zs["by_location"]["Ngawi"]["ACI_coverage"]*100, 1) + "% dan stabilitas lintas ketiga "
        "kabupaten baru menyempit ketat pada rentang {{b}}" + f_id(min(zs_aci_covs), 1) + "-"
        + f_id(max(zs_aci_covs), 1) + "%{{/b}} (selisih hanya "
        + f_id(max(zs_aci_covs) - min(zs_aci_covs), 1) + " poin).",
        first_line_indent=1.0
    )

    zs_loc = zs["by_location"]
    add_academic_table(
        doc,
        "{{b}}Tabel 4.{{/b}} Evaluasi Regional 5 Wilayah Latih dan Uji Transfer Zero-Shot pada 3 Wilayah Baru Lintas Pulau (2024-2025)",
        ["Kabupaten (Provinsi / Status)", "MAE (mm)", "R2", "PR-AUC", "Raw Cov (%)", "Static CQR (%)", "ACI Cov (%)", "MPIW (mm)", "Zona 3 (%)"],
        [
            [f"Indramayu (Jabar - Latih)", f_id(rp["Indramayu"]["MAE_mm"]), f_id(rp["Indramayu"]["R2"], 3),
             f_id(rp["Indramayu"]["PR_AUC"], 3), "-", "-", f_id(rp["Indramayu"]["ACI_coverage"]*100, 1),
             f_id(rp["Indramayu"]["ACI_mpiw_mm"], 1), f_id(rp["Indramayu"]["abstain_rate"]*100, 1)],
            [f"Grobogan (Jateng - Latih)", f_id(rp["Grobogan"]["MAE_mm"]), f_id(rp["Grobogan"]["R2"], 3),
             f_id(rp["Grobogan"]["PR_AUC"], 3), "-", "-", f_id(rp["Grobogan"]["ACI_coverage"]*100, 1),
             f_id(rp["Grobogan"]["ACI_mpiw_mm"], 1), f_id(rp["Grobogan"]["abstain_rate"]*100, 1)],
            [f"Lamongan (Jatim - Latih)", f_id(rp["Lamongan"]["MAE_mm"]), f_id(rp["Lamongan"]["R2"], 3),
             f_id(rp["Lamongan"]["PR_AUC"], 3), "-", "-", f_id(rp["Lamongan"]["ACI_coverage"]*100, 1),
             f_id(rp["Lamongan"]["ACI_mpiw_mm"], 1), f_id(rp["Lamongan"]["abstain_rate"]*100, 1)],
            [f"Jember (Jatim - Latih)", f_id(rp["Jember"]["MAE_mm"]), f_id(rp["Jember"]["R2"], 3),
             f_id(rp["Jember"]["PR_AUC"], 3), "-", "-", f_id(rp["Jember"]["ACI_coverage"]*100, 1),
             f_id(rp["Jember"]["ACI_mpiw_mm"], 1), f_id(rp["Jember"]["abstain_rate"]*100, 1)],
            [f"Pinrang (Sulsel - Latih)", f_id(rp["Pinrang"]["MAE_mm"]), f_id(rp["Pinrang"]["R2"], 3),
             f_id(rp["Pinrang"]["PR_AUC"], 3), "-", "-", f_id(rp["Pinrang"]["ACI_coverage"]*100, 1),
             f_id(rp["Pinrang"]["ACI_mpiw_mm"], 1), f_id(rp["Pinrang"]["abstain_rate"]*100, 1)],
            [f"Ngawi (Jatim - Zero-Shot Baru)", f_id(zs_loc["Ngawi"]["MAE_mm"]), f_id(zs_loc["Ngawi"]["R2"], 3),
             f_id(zs_loc["Ngawi"]["PR_AUC"], 3), f_id(zs_loc["Ngawi"]["Raw_coverage"]*100, 1),
             f_id(zs_loc["Ngawi"]["Static_CQR_coverage"]*100, 1), f_id(zs_loc["Ngawi"]["ACI_coverage"]*100, 1),
             f_id(zs_loc["Ngawi"]["ACI_mpiw_mm"], 1), f_id(zs_loc["Ngawi"]["abstain_rate"]*100, 1)],
            [f"Karawang (Jabar - Zero-Shot Baru)", f_id(zs_loc["Karawang"]["MAE_mm"]), f_id(zs_loc["Karawang"]["R2"], 3),
             f_id(zs_loc["Karawang"]["PR_AUC"], 3), f_id(zs_loc["Karawang"]["Raw_coverage"]*100, 1),
             f_id(zs_loc["Karawang"]["Static_CQR_coverage"]*100, 1), f_id(zs_loc["Karawang"]["ACI_coverage"]*100, 1),
             f_id(zs_loc["Karawang"]["ACI_mpiw_mm"], 1), f_id(zs_loc["Karawang"]["abstain_rate"]*100, 1)],
            [f"Lampung Tengah (Sumatera - Baru)", f_id(zs_loc["Lampung Tengah"]["MAE_mm"]), f_id(zs_loc["Lampung Tengah"]["R2"], 3),
             f_id(zs_loc["Lampung Tengah"]["PR_AUC"], 3), f_id(zs_loc["Lampung Tengah"]["Raw_coverage"]*100, 1),
             f_id(zs_loc["Lampung Tengah"]["Static_CQR_coverage"]*100, 1), f_id(zs_loc["Lampung Tengah"]["ACI_coverage"]*100, 1),
             f_id(zs_loc["Lampung Tengah"]["ACI_mpiw_mm"], 1), f_id(zs_loc["Lampung Tengah"]["abstain_rate"]*100, 1)],
            ["Agregat 3 Wilayah Zero-Shot Baru", f_id(zs["aggregate"]["MAE_mm"]), f_id(zs["aggregate"]["R2"], 3),
             f_id(zs["aggregate"]["PR_AUC"], 3), f_id(zs["aggregate"]["Raw_coverage"]*100, 1),
             f_id(zs["aggregate"]["Static_CQR_coverage"]*100, 1), f_id(zs["aggregate"]["ACI_coverage"]*100, 1),
             f_id(zs["aggregate"]["ACI_mpiw_mm"], 1), f_id(zs["aggregate"]["abstain_rate"]*100, 1)],
        ],
        col_widths_cm=[4.2, 1.4, 1.2, 1.4, 1.5, 1.7, 1.6, 1.6, 1.6],
        bold_last_row=True,
        note="Catatan: Tiga wilayah baru (724 hari uji per kabupaten, N = 2.172) tidak pernah masuk data latih (2015-2021) maupun kalibrasi (2022-2023). Kolom MAE, R2, PR-AUC, Raw Cov, Static CQR, dan Zona 3 menggunakan model berbobot beku penuh (zero-shot murni), sedangkan kolom ACI Cov mempertahankan bobot LightGBM beku sembari memperbarui parameter skalar alpha_t secara daring dari umpan balik cuaca tunda 7 hari di wilayah baru."
    )

    add_rich_paragraph(
        doc,
        "Pada klasifikasi selektif 3-zona Mondrian ({{b}}Gambar 4(b){{/b}}), AGRI-CP mencapai cakupan empiris marginal "
        "sebesar " + f_id(sc["marginal_coverage"] * 100) + "% (kelas Aman " + f_id(sc["class0_aman_coverage"] * 100)
        + "%; kelas Siaga " + f_id(sc["class1_siaga_coverage"] * 100) + "%; himpunan kosong 0,0%), melampaui target "
        "kalibrasi 95% pada kedua kelas. Sebanyak 56,0% hari diputuskan tegas sebagai Zona 1 (Aman), 42,1% sebagai "
        "Zona 2 (Siaga Irigasi), dan hanya 1,9% hari perbatasan paling ambigu dieskalasi ke Zona 3 (Verifikasi PPL). "
        "Mekanisme abstensi selektif ini meningkatkan akurasi keputusan tegas dari 95,44% menjadi 96,25% (memangkas "
        "laju galat sebesar 17,8%). Pola serupa bertahan pada 3 wilayah baru {{i}}zero-shot{{/i}}, di mana akurasi "
        "keputusan tegas meningkat dari " + f_id(zs["aggregate"]["point_accuracy"] * 100) + "% menjadi "
        + f_id(zs["aggregate"]["decisive_accuracy"] * 100) + "% dengan proporsi eskalasi PPL hanya "
        + f_id(zs["aggregate"]["abstain_rate"] * 100, 1) + "%.",
        first_line_indent=1.0
    )

    add_academic_figure(
        doc,
        os.path.join(FIG_DIR, "fig4_evaluasi_regional_dan_zona.png"),
        "{{b}}Gambar 4.{{/b}} Evaluasi 5 Sentra Lumbung Padi (2024-2025): (a) MAE dan Cakupan Empiris ACI Lintas "
        "Wilayah; (b) Distribusi Protokol Keputusan 3-Zona Selektif dan Reduksi Laju Galat Keputusan Tegas.",
        width_inches=6.2
    )

    add_academic_figure(
        doc,
        os.path.join(FIG_DIR, "fig5_zeroshot_dan_stres_elnino.png"),
        "{{b}}Gambar 5.{{/b}} Uji Ketahanan Spasial dan Pergeseran Iklim: (a) Cakupan Empiris Transfer Zero-Shot pada "
        "3 Wilayah Baru (Ngawi, Karawang, Lampung Tengah); (b) Uji Stres Shift Kalibrasi La Nina ke Uji El Nino 2023.",
        width_inches=6.2
    )

    add_subsection_heading(doc, "4. Analisis Sensitivitas Parameter Tanah dan Fase Tumbuh FAO-56")
    add_rich_paragraph(
        doc,
        "Untuk menjawab keragaman karakteristik tanah dan fase tumbuh padi antarwilayah, {{b}}Tabel 5{{/b}} menyajikan "
        "hasil analisis sensitivitas terhadap variasi kapasitas air tanah (TAW 80-120 mm) dan koefisien tanaman "
        "(Kc 0,90-1,20). Pada setiap skenario, rangkaian model AGRI-CP (LightGBM titik, kuantil, klasifikasi "
        "terkalibrasi Platt, dan Delayed ACI-CQR) dilatih serta dikalibrasi ulang dari awal menggunakan hiperparameter "
        "dan pemisahan temporal berjeda 7 hari yang identik dengan eksperimen utama, sehingga baris skenario dasar "
        "({{i}}Standar Lempung Liat{{/i}}) mereproduksi hasil {{b}}Tabel 2{{/b}} dan {{b}}Tabel 3{{/b}} secara persis "
        "(MAE " + f_id(sn["Standar Lempung Liat (TAW=100, Kc=1,05)"]["MAE_mm"]) + " mm; R2 "
        + f_id(sn["Standar Lempung Liat (TAW=100, Kc=1,05)"]["R2"], 3) + "; PR-AUC "
        + f_id(sn["Standar Lempung Liat (TAW=100, Kc=1,05)"]["PR_AUC"], 3) + "; cakupan ACI "
        + f_id(sn["Standar Lempung Liat (TAW=100, Kc=1,05)"]["ACI_coverage"] * 100, 1) + "%). Seluruh lima skenario "
        "memperlihatkan stabilitas tinggi: galat relatif terhadap kapasitas air tanah (NMAE) bertahan sempit pada "
        "kisaran " + f_id(min(sn_nmaes), 1) + "% hingga " + f_id(max(sn_nmaes), 1) + "% TAW, R2 berada pada rentang "
        + f_id(min(sn_r2s), 3) + " hingga " + f_id(max(sn_r2s), 3) + ", PR-AUC klasifikasi bertahan di "
        + f_id(min(sn_prs), 3) + " hingga " + f_id(max(sn_prs), 3) + ", dan cakupan empiris Delayed ACI-CQR sangat "
        "stabil pada " + f_id(min(sn_covs), 1) + "% hingga " + f_id(max(sn_covs), 1) + "%. Temuan ini menunjukkan "
        "bahwa ketika parameter lokal sawah bergeser akibat perbedaan tekstur tanah berpasir versus liat berat maupun "
        "perpindahan fase vegetatif ke generatif, arsitektur dan alur pemodelan AGRI-CP mampu mempertahankan kualitas "
        "prediksi serta kalibrasi ketidakpastian secara konsisten setelah dilatih dan dikalibrasi ulang pada "
        "masing-masing skenario (bukan dengan memakai satu model tunggal yang sama tanpa pelatihan ulang).",
        first_line_indent=1.0
    )

    sens_rows = []
    for lbl, sv in sn.items():
        sens_rows.append([
            lbl,
            f_id(sv["raw"], 0),
            f_id(sv["stress_rate"] * 100, 1),
            f"{f_id(sv['MAE_mm'])} ({f_id(sv['NMAE_pct_TAW'], 1)}%)",
            f_id(sv["R2"], 3),
            f_id(sv["PR_AUC"], 3),
            f_id(sv["ACI_coverage"] * 100, 1),
        ])
    add_academic_table(
        doc,
        "{{b}}Tabel 5.{{/b}} Analisis Sensitivitas Kinerja AGRI-CP terhadap Variasi Tekstur Tanah (TAW) dan Fase Tumbuh Padi (Kc)",
        ["Skenario Parameter FAO-56", "RAW (mm)", "Stres (%)", "MAE mm (% TAW)", "R2", "PR-AUC", "Cakupan ACI (%)"],
        sens_rows,
        col_widths_cm=[5.3, 1.5, 1.5, 2.5, 1.4, 1.8, 2.2],
        bold_last_row=False,
        note="Catatan: Pada setiap skenario, seri proksi FAO-56 dihitung ulang dan seluruh rangkaian model AGRI-CP (LightGBM + Platt + Delayed ACI-CQR) dilatih serta dikalibrasi ulang dengan hiperparameter dan jeda penyangga 7 hari yang identik dengan eksperimen utama (2024-2025)."
    )

    add_subsection_heading(doc, "5. Kelayakan Komputasi Luring, Rincian Biaya Pilot Kecamatan, dan Jalur Implementasi")
    add_rich_paragraph(
        doc,
        "Pengukuran langsung dilaksanakan pada perangkat CPU laptop konsumen standar tanpa akselerasi kartu grafis, "
        "yakni prosesor " + cb["cpu_model"] + ", RAM " + f_id(cb["ram_gb"], 1) + " GB, menggunakan Python "
        + cb["python_version"] + ", LightGBM " + cb["lightgbm_version"] + ", dan scikit-learn " + cb["sklearn_version"]
        + ". Waktu latih model titik LightGBM tercatat hanya " + f_id(cb["train_time_point_sec"]) + " detik, ukuran "
        "total bundel empat model beserta kalibrator hanya " + f_id(cb["bundle_size_mb"]) + " MB ("
        + f_id(cb["bundle_size_kb"], 0) + " KB), dan median latensi inferensi tunggal (500 kali eksekusi berurutan) "
        "sebesar " + f_id(cb["single_inference_median_ms"]) + " ms (persentil ke-95 sebesar "
        + f_id(cb["single_inference_p95_ms"]) + " ms). Perlu dibedakan tegas antara waktu komputasi AI (median "
        + f_id(cb["single_inference_median_ms"]) + " ms per kecamatan pada perangkat uji) dan waktu respons fisik "
        "lapangan (koordinasi pembukaan pintu irigasi tersier P3A atau penjadwalan pompa kelompok tani selama 1-3 "
        "hari), sehingga jendela prakiraan H+7 menyediakan bantalan operasional yang realistis.",
        first_line_indent=1.0
    )

    add_rich_paragraph(
        doc,
        "Guna memberikan transparansi ekonomi atas klaim efisiensi tanpa sensor, {{b}}Tabel 6{{/b}} merinci estimasi "
        "rancangan awal biaya percontohan ({{i}}CAPEX pilot{{/i}}) dan operasional tahunan ({{i}}OPEX{{/i}}) untuk satu "
        "Balai Penyuluhan Pertanian (BPP) tingkat kecamatan yang melayani 10-15 desa (~2.500 hektare sawah). Total "
        "estimasi CAPEX pilot berada pada Rp 21.500.000 per kecamatan (setara ~Rp 8.600 per hektare sekali investasi) "
        "dengan OPEX tahunan Rp 2.600.000 per tahun (~Rp 1.040/ha/tahun). Perlu ditegaskan secara transparan bahwa "
        "asumsi {{b}}biaya langsung Rp 0 bagi petani gurem{{/b}} bergantung pada skema pembiayaan publik/institusional, "
        "yakni CAPEX pilot dan OPEX BPP ditanggung melalui anggaran rutin penyuluhan pemerintah daerah/pusat "
        "(APBD/APBN Dinas Pertanian), Dana Desa, atau kemitraan perguruan tinggi/CSR, mengingat sistem dijalankan pada "
        "perangkat BPP yang telah ada. Apabila suatu wilayah memilih skema iuran swadaya Gapoktan/P3A secara penuh "
        "untuk menutup OPEX tahunan, beban patungan tetap sangat ringan (~Rp 1.040/ha/tahun atau sekitar Rp 520 per "
        "petani per tahun untuk penguasaan lahan gurem 0,5 ha). Sebagai perbandingan rancangan, pengadaan node sensor "
        "kelembapan tanah IoT konvensional beserta panel surya dan pemeliharaan lapangan lazimnya membutuhkan "
        "Rp 2,5-5,0 juta per unit hamparan (atau ratusan juta rupiah untuk cakupan satu kecamatan) dan rentan rusak "
        "atau hilang di sawah (Satria et al., 2025; Dibbern et al., 2024). Implementasi AGRI-CP tidak memerlukan "
        "pembentukan lembaga baru: eksekusi memanfaatkan jaringan BPP dan PPL di bawah Kementerian Pertanian sebagai "
        "pemilik kewenangan operasional, dengan dukungan koordinasi kebijakan Kementerian Koordinator Bidang "
        "Perekonomian serta pendampingan validasi oleh perguruan tinggi daerah dan pengurus P3A.",
        first_line_indent=1.0
    )

    add_academic_table(
        doc,
        "{{b}}Tabel 6.{{/b}} Rincian Estimasi Rancangan Awal Biaya Implementasi Pilot AGRI-CP per Kecamatan (~2.500 Ha Sawah)",
        ["Kategori & Komponen Biaya", "Kuantitas", "Harga Satuan (Rp)", "Subtotal (Rp)", "Dasar Asumsi / Keterangan"],
        [
            ["CAPEX 1: Penyiapan & Integrasi Skrip Luring pada PC Eksisting BPP", "1 paket", "4.000.000", "4.000.000", "Instalasi Python/HTML luring & konfigurasi data lokal"],
            ["CAPEX 2: Pengadaan Penakar Hujan Manual + Pipa Paralon AWD Demplot", "5 unit", "1.100.000", "5.500.000", "Alat verifikasi fisik hujan & tinggi muka air (5 desa sampel)"],
            ["CAPEX 3: Lokakarya & Pelatihan Teknis PPL dan Pengurus P3A/Gapoktan", "2 hari", "3.500.000", "7.000.000", "Modul operasional 3-zona, konsumsi & materi 25 peserta"],
            ["CAPEX 4: Papan Informasi Jadwal Irigasi Mingguan Tingkat Desa", "10 unit", "500.000", "5.000.000", "Papan pengumuman fisik di balai desa/posko P3A"],
            ["Subtotal CAPEX Pilot (Investasi Awal Tahun ke-1)", "-", "-", "21.500.000", "Setara ~Rp 8.600/ha untuk cakupan 2.500 ha sawah"],
            ["OPEX 1: Paket Data Internet Ringan Sinkronisasi BPP (< 50 KB/hari)", "12 bulan", "100.000", "1.200.000", "Koneksi seluler 3G/4G dasar untuk unduh cuaca & kirim WA"],
            ["OPEX 2: Pemeliharaan Alat Verifikasi Manual & Kalibrasi Tahunan", "1 paket/thn", "1.400.000", "1.400.000", "Penggantian pipa/penakar rusak & audit kuantil tahunan"],
            ["Subtotal OPEX Operasional Tahunan (Mulai Tahun ke-1)", "-", "-", "2.600.000", "Setara ~Rp 1.040/ha/thn (Rp 0 bagi petani jika didanai APBD/APBN/CSR)"],
        ],
        col_widths_cm=[5.2, 1.8, 2.3, 2.3, 4.6],
        bold_last_row=False,
        left_cols=(0, 4),
        page_break_before=True,
        note="Catatan: Seluruh angka merupakan Estimasi Rancangan Awal berbasis asumsi harga pasar lokal Indonesia (belum divalidasi pengadaan riil). Asumsi biaya langsung petani Rp 0 berlaku bila CAPEX/OPEX BPP dibiayai melalui anggaran publik (APBD/APBN Dinas Pertanian, Dana Desa) atau hibah kemitraan; bila swadaya Gapoktan penuh, OPEX setara ~Rp 520/petani/tahun untuk lahan 0,5 ha."
    )

    add_subsection_heading(doc, "6. Keterbatasan Penelitian, Titik Gagal, dan Syarat Stop/Go Uji Lapangan")
    add_rich_paragraph(
        doc,
        "Secara objektif, terdapat empat keterbatasan utama yang wajib dicatat sebelum operasionalisasi luas. Pertama, "
        "seluruh pengujian saat ini menggunakan target proksi neraca air FAO-56 berbasis grid ERA5-Land (~9 km) yang "
        "memiliki jeda rilis ~5 hari, bukan pengukuran kelembapan tanah langsung di petak sawah; hujan konvektif "
        "lokal skala sub-kilometer, selisih umpan prakiraan harian BMKG/ECMWF IFS terhadap reanalisis ERA5-Land, "
        "serta variasi perkolasi antarpetak dapat menimbulkan deviasi dengan kondisi lapangan (Irwandi et al., 2023). "
        "Kedua, persamaan FAO-56 dalam simulasi ini belum memasukkan catatan debit aktual pintu irigasi teknis waduk "
        "atau pemompaan harian, sehingga pada daerah irigasi teknis penuh nilai Dr,t harus diperbarui dengan log "
        "pengairan P3A. Ketiga, analisis deret waktu menunjukkan bahwa performa paling menantang muncul pada musim "
        "peralihan (cakupan ACI " + f_id(cr["AGRI-CP (Delayed ACI-CQR)"]["seasonal"]["Peralihan (AM/ON)"]["coverage"]*100, 1)
        + "%) serta jendela transisi mendadak El Nino 2023 (jendela terburuk 90 hari "
        + f_id(st["Delayed ACI-CQR"]["worst_90d_coverage"]*100, 1) + "%) akibat jeda kausal 7 hari. Keempat, estimasi "
        "biaya pada Tabel 6 dan potensi dampaknya terhadap hasil gabah masih bersifat proyeksi rancangan yang "
        "memerlukan pembuktian lapangan.",
        first_line_indent=1.0
    )

    add_rich_paragraph(
        doc,
        "Oleh sebab itu, diusulkan uji coba terkendali selama dua musim tanam (12 bulan) di dua kecamatan percontohan "
        "(misalnya Lamongan dan Jember) dengan tiga syarat berhenti ({{i}}stop/go gate criteria{{/i}}) yang ketat: "
        "(1) korelasi proksi defisit air AGRI-CP (Dr,t) terhadap pengukuran langsung tinggi muka air pipa paralon AWD "
        "manual di petak demplot mencapai korelasi negatif kuat r <= -0,75 (semakin tinggi defisit air proksi, "
        "semakin rendah tinggi muka air di dalam pipa AWD; atau setara r >= 0,75 terhadap kedalaman penurunan muka "
        "air di bawah permukaan tanah); (2) cakupan empiris interval 90% pada musim peralihan terjaga >= 85% dengan "
        "proporsi eskalasi Zona 3 tidak melebihi 10% hari tanam; dan (3) minimal 70% kelompok tani peserta menilai "
        "buletin jadwal H+7 mudah dipahami serta membantu efisiensi pengaturan pompa atau tenaga pengairan. Apabila "
        "salah satu kriteria belum tercapai sebelum perluasan tahap berikutnya, tindak lanjut perbaikan disesuaikan "
        "dengan akar permasalahannya: kegagalan kriteria (1) atau (2) ditangani melalui koreksi bias kuantil berbasis "
        "data stasiun BMKG/penakar hujan lokal serta penyetelan parameter TAW/Kc setempat, sedangkan kegagalan "
        "kriteria (3) ditangani melalui perbaikan cara penyampaian informasi, format visual buletin WhatsApp dan "
        "papan jadwal desa, serta pendampingan komunikasi oleh penyuluh bersama pengurus P3A.",
        first_line_indent=1.0
    )

    # ==============================================================
    # KESIMPULAN
    # ==============================================================
    add_section_heading(doc, "KESIMPULAN")

    add_rich_paragraph(
        doc,
        "Penelitian ini mengembangkan dan menguji AGRI-CP, sebuah kerangka AI tanpa sensor lapangan yang memadukan "
        "estimasi proksi neraca air zona akar FAO-56, LightGBM spasial-invarian, {{i}}Delayed Adaptive Conformal "
        "Inference{{/i}} (ACI-CQR), dan protokol selektif 3-zona Mondrian sebagai instrumen berbiaya rendah untuk "
        "membantu pengelolaan risiko stres air bagi petani gurem Indonesia. Evaluasi pada arsip aktual ERA5-Land "
        "(2015-2025) lintas delapan sentra lumbung padi (lima wilayah latih dan tiga wilayah uji baru) dengan jeda "
        "penyangga 7 hari tanpa kebocoran batas serta {{i}}Moving Block Bootstrap{{/i}} 14 hari menghasilkan empat "
        "kesimpulan empiris utama. Pertama, integrasi fitur proksi fisika FAO-56 menghasilkan MAE terbaik "
        + f_id(rm["AGRI-CP (LightGBM)"]["MAE"]) + " mm (R2 " + f_id(rm["AGRI-CP (LightGBM)"]["R2"], 3) + ") dan "
        "memangkas galat " + f_id(reg_mae_red_pct, 1) + "% dibanding fitur cuaca mentah ("
        + f_id(ab["reg_raw_weather"]["MAE"]) + " mm), dengan ketahanan tinggi lintas lima skenario sensitivitas "
        "tekstur tanah dan fase tumbuh padi yang dilatih ulang identik (NMAE " + f_id(min(sn_nmaes), 1) + "-"
        + f_id(max(sn_nmaes), 1) + "% TAW; cakupan ACI " + f_id(min(sn_covs), 1) + "-" + f_id(max(sn_covs), 1)
        + "%). Kedua, meskipun Static CQR lebih sempit pada tahun normal (MPIW "
        + f_id(cr["Static CQR (Split)"]["mpiw_mm"]) + " vs " + f_id(cr["AGRI-CP (Delayed ACI-CQR)"]["mpiw_mm"])
        + " mm), Delayed ACI-CQR menunjukkan ketangguhan lebih baik terhadap guncangan iklim dan perpindahan wilayah: "
        "mengangkat cakupan jendela terburuk 90 hari saat transisi La Nina ke El Nino 2023 dari "
        + f_id(st["Static CQR"]["worst_90d_coverage"]*100, 1) + "% menjadi "
        + f_id(st["Delayed ACI-CQR"]["worst_90d_coverage"]*100, 1) + "% serta dengan bobot LightGBM tetap beku "
        "menstabilkan cakupan tiga wilayah baru (Ngawi, Karawang, Lampung Tengah) melalui adaptasi skalar daring pada "
        "rentang rapat " + f_id(min(zs_aci_covs), 1) + "-" + f_id(max(zs_aci_covs), 1) + "% (vs "
        + f_id(min(zs_stat_covs), 1) + "-" + f_id(max(zs_stat_covs), 1) + "% pada Static CQR beku). Ketiga, protokol "
        "3-zona Mondrian mencapai cakupan empiris " + f_id(sc["marginal_coverage"]*100) + "% dan memangkas kesalahan "
        "keputusan tegas " + f_id(sc["error_rate_reduction_pct"], 1) + "% (akurasi "
        + f_id(sc["decisive_singleton_accuracy"]*100) + "%) dengan eskalasi PPL hanya "
        + f_id(sc["pct_abstain_verifikasi"]*100, 1) + "%. Keempat, ukuran bundel " + f_id(cb["bundle_size_mb"])
        + " MB, median latensi CPU " + f_id(cb["single_inference_median_ms"]) + " ms pada prosesor Intel Core "
        "i5-13420H tanpa GPU, alur sinkronisasi luring-utama (< 50 KB) lengkap dengan protokol cadangan data tertunda, "
        "dan estimasi rancangan CAPEX pilot Rp 21,5 juta per kecamatan menunjukkan potensi kelayakan integrasi ke "
        "jaringan BPP Kecamatan sebagai bagian dari strategi multifaktorial mengejar daya saing agribisnis nasional "
        "secara inklusif.",
        first_line_indent=1.0
    )

    # ==============================================================
    # UCAPAN TERIMA KASIH & KONTRIBUSI PENULIS (CRediT)
    # ==============================================================
    add_section_heading(doc, "UCAPAN TERIMA KASIH (ACKNOWLEDGMENT)")
    add_rich_paragraph(
        doc,
        "Penulis mengucapkan terima kasih kepada dosen pembimbing akademik yang telah memberikan arahan kritis "
        "terkait tantangan multifaktorial agribisnis nasional, ketajaman metodologi validasi spasial-temporal, serta "
        "kelayakan operasional di lapangan. Apresiasi juga disampaikan kepada penyedia data terbuka Copernicus Climate "
        "Change Service (ERA5-Land), Open-Meteo Historical Archive, Badan Pusat Statistik (BPS), dan World Bank Open "
        "Data. Penelitian ini dilaksanakan secara mandiri tanpa dukungan pendanaan kontrak komersial.",
        first_line_indent=1.0
    )

    add_section_heading(doc, "KONTRIBUSI PENULIS (AUTHOR CONTRIBUTIONS)")
    add_rich_paragraph(
        doc,
        "Konseptualisasi, M.S.; Metodologi, pemodelan proksi FAO-56, dan desain uji sensitivitas, M.S.; Perangkat "
        "lunak, kurasi data ERA5-Land 8 wilayah, validasi zero-shot, dan analisis formal komputasi, M.S.; Visualisasi "
        "grafik ilmiah dan purwarupa antarmuka luring, M.S.; Penulisan draf awal, penyuntingan, dan peninjauan naskah "
        "akhir, M.S.",
        first_line_indent=1.0
    )

    # ==============================================================
    # REFERENSI (APA 7th Edition, Left-aligned, Hanging Indent, 34 Verified OA Entries incl. GitHub Repo!)
    # ==============================================================
    add_section_heading(doc, "REFERENSI")
    for entry in REFS:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        pf = p.paragraph_format
        pf.line_spacing = 1.15
        pf.space_before = Pt(0); pf.space_after = Pt(5)
        pf.left_indent = Cm(1.27); pf.first_line_indent = Cm(-1.27)
        pf.widow_control = True

        set_run_font(p.add_run(entry["author_year"]), size=11)
        set_run_font(p.add_run(entry["title_part"]), size=11, italic=entry.get("title_italic", False))
        if entry.get("journal"):
            if entry.get("title_italic", False):
                set_run_font(p.add_run(entry["journal"] + ". "), size=11)
            else:
                j_txt = entry["journal"]
                if entry.get("vol"):
                    set_run_font(p.add_run(j_txt + ", "), size=11, italic=True)
                    set_run_font(p.add_run(entry["vol"]), size=11, italic=True)
                    rest = (f"({entry['iss']})" if entry.get("iss") else "") + (f", {entry['pages']}" if entry.get("pages") else "") + ". "
                    set_run_font(p.add_run(rest), size=11)
                else:
                    rest = f", {entry['pages']}. " if entry.get("pages") else ". "
                    set_run_font(p.add_run(j_txt), size=11, italic=True)
                    set_run_font(p.add_run(rest), size=11)
        if entry.get("doi"):
            set_run_font(p.add_run(entry["doi"]), size=11)

    doc.save(OUT_DOCX)
    print(f"SAVED {OUT_DOCX}")

    # ==============================================================
    # AUTOMATED FORENSIC GATE AUDIT (10/10 REVIEW CHECKS!)
    # ==============================================================
    body_paragraphs = []
    in_refs = False
    for p in doc.paragraphs:
        if p.text.strip() == "REFERENSI":
            in_refs = True; continue
        if not in_refs:
            body_paragraphs.append(p.text)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                body_paragraphs.append(cell.text)
    full_body = "\n".join(body_paragraphs)

    missing_in_body = []
    for entry in REFS:
        key = entry["key"]
        if key.startswith("bps"):
            yr = "2023" if "2023" in key else "2024"
            found = ("BPS" in full_body or "Badan Pusat Statistik" in full_body) and (yr in full_body)
        elif key == "worldbank2024":
            found = "World Bank" in full_body and "2024" in full_body
        elif key == "salman2026github":
            found = "Salman, 2026" in full_body
        else:
            first_surname = entry["author_year"].split(",")[0].strip().replace("ñ", "n").replace("‐", "-")
            body_norm = full_body.replace("ñ", "n").replace("‐", "-")
            yr_m = re.search(r"\((\d{4})\)", entry["author_year"])
            yr = yr_m.group(1) if yr_m else ""
            found = (first_surname in body_norm) and (yr in body_norm)
        if not found:
            missing_in_body.append((key, entry["author_year"]))

    menjamin_cnt = len(re.findall(r"menjamin|terjamin|terbukti|membuktikan", full_body, re.I))
    placeholders = re.findall(r"\[(?:Nama|Program|Inisial|email|Kota)[^\]]*\]", full_body, re.I)
    brace_leaks = full_body.count("{{") + full_body.count("}}")
    excl_cnt = full_body.count("!")
    raw_alpha_cnt = len(re.findall(r"\balpha\b", full_body))

    print("\n=== AUTOMATED FORENSIC REVISION AUDIT ===")
    print(f"Total References in Daftar Pustaka: {len(REFS)}")
    print(f"Orphan References (NOT cited in body): {len(missing_in_body)}")
    if missing_in_body:
        for m in missing_in_body: print("  ORPHAN:", m)
    print(f"'menjamin/terjamin/terbukti/membuktikan' count (target=0): {menjamin_cnt}")
    print(f"Em-dash count: {full_body.count(chr(8212))}")
    print(f"Stray asterisks (** / *): {full_body.count('**')} / {full_body.count('*')}")
    print(f"Stray markup braces ({{ / }}): {brace_leaks}")
    print(f"Exclamation marks (!): {excl_cnt}")
    print(f"Unreplaced ASCII 'alpha' word: {raw_alpha_cnt}")
    print(f"Remaining placeholders: {len(placeholders)}")
    print(f"Body word count (excl. References): {len(full_body.split())}")
    assert len(missing_in_body) == 0, f"Orphan references found: {missing_in_body}"
    assert menjamin_cnt == 0, f"Found forbidden absolute overclaim ({menjamin_cnt})"
    assert brace_leaks == 0, f"Found markup brace leak ({brace_leaks})"
    assert excl_cnt == 0, f"Found informal exclamation mark ({excl_cnt})"
    assert raw_alpha_cnt == 0, f"Found unreplaced ASCII alpha ({raw_alpha_cnt})"
    assert len(placeholders) == 0, f"Placeholders left: {placeholders}"

if __name__ == "__main__":
    build_manuscript()
