import copy, sys
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree

TPL, OUT = sys.argv[1], sys.argv[2]
IMG_A = "/Users/harrysocool/Desktop/playground/ppt/ocr_benchmark/assets_v2/architecture_internal_masking.png"
IMG_B = "/Users/harrysocool/Desktop/playground/ppt/ocr_benchmark/assets_v2/architecture_local_llm_masking.png"

RED = RGBColor(0xD3, 0x11, 0x45)
DARK = RGBColor(0x33, 0x3D, 0x47)
GREY = RGBColor(0x5C, 0x64, 0x6C)
MID = RGBColor(0x85, 0x8B, 0x91)
RULE = RGBColor(0xD6, 0xD8, 0xDA)
TINT = RGBColor(0xF2, 0xF3, 0xF4)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

L = 0.49          # left margin (matches previous AIA deck)
W = 12.35         # content width

prs = Presentation(TPL)
# drop the template's sample slides
sldIdLst = prs.slides._sldIdLst
for sldId in list(sldIdLst):
    prs.part.drop_rel(sldId.rId)
    sldIdLst.remove(sldId)

LAY_TITLE, LAY_CONTENT, LAY_THANKS = prs.slide_layouts[0], prs.slide_layouts[1], prs.slide_layouts[2]
SLDNUM_SRC = [ph for ph in LAY_CONTENT.placeholders if ph.placeholder_format.idx == 4][0]


def ph(slide, idx):
    return [p for p in slide.placeholders if p.placeholder_format.idx == idx][0]


def set_ph_text(slide, idx, text):
    p = ph(slide, idx)
    p.text_frame.text = text
    return p


def add_slide_number(slide):
    sp = copy.deepcopy(SLDNUM_SRC._element)
    slide.shapes._spTree.append(sp)
    txBody = sp.find(qn("p:txBody"))
    for p in txBody.findall(qn("a:p")):
        txBody.remove(p)
    p = etree.SubElement(txBody, qn("a:p"))
    fld = etree.SubElement(p, qn("a:fld"), id="{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}", type="slidenum")
    etree.SubElement(fld, qn("a:rPr"), lang="en-US")
    t = etree.SubElement(fld, qn("a:t"))
    t.text = "‹#›"


def text(slide, x, y, w, h, runs, size=14, color=DARK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, space_after=0, name=None):
    """runs: str, or list of paragraphs; each paragraph a str or list of (text, opts) tuples."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if space_after:
            p.space_after = Pt(space_after)
        segs = para if isinstance(para, list) else [(para, {})]
        for seg, o in segs:
            r = p.add_run()
            r.text = seg
            f = r.font
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.color.rgb = o.get("color", color)
    return tb


def bullets(slide, x, y, w, h, items, size=14, color=DARK, space_after=6, name=None):
    tb = text(slide, x, y, w, h, items, size=size, color=color, space_after=space_after, name=name)
    for p in tb.text_frame.paragraphs:
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.2)))
        pPr.set("indent", str(-Inches(0.2)))
        bu = etree.SubElement(pPr, qn("a:buFont"), typeface="Arial")
        bc = etree.SubElement(pPr, qn("a:buChar"), char="•")
        # buFont must precede buChar; spcAft must precede both
        spc = pPr.find(qn("a:spcAft"))
        if spc is not None:
            pPr.remove(spc)
            pPr.insert(0, spc)
    return tb


def box(slide, x, y, w, h, fill=WHITE, line=MID, line_w=1.0, dash=False, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.04
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
        if dash:
            s.line.dash_style = 4  # MSO_LINE.DASH
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def box_text(s, paras, size=14, color=DARK, bold=False, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, pad=0.12):
    tf = s.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(pad)
    tf.margin_top = tf.margin_bottom = Inches(0.06)
    tf.vertical_anchor = anchor
    paras = paras if isinstance(paras, list) else [paras]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        segs = para if isinstance(para, list) else [(para, {})]
        for seg, o in segs:
            r = p.add_run()
            r.text = seg
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold)
            r.font.color.rgb = o.get("color", color)


def chevron(slide, x, y):
    s = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(x), Inches(y), Inches(0.14), Inches(0.26))
    s.fill.solid(); s.fill.fore_color.rgb = MID
    s.line.fill.background(); s.shadow.inherit = False
    return s


def line(slide, x1, y1, x2, y2, color=MID, width=1.25, arrow=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    if arrow:
        ln = c.line._get_or_add_ln()
        etree.SubElement(ln, qn("a:tailEnd"), type="triangle", w="med", len="med")
    return c


def arrow_right(slide, x, y, w, h=0.3, color=MID):
    s = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = color
    s.line.fill.background(); s.shadow.inherit = False
    return s


def rule(slide, x, y, w):
    return line(slide, x, y, x + w, y, color=RULE, width=0.75)


def label(slide, y, s, x=L, w=W, color=RED):
    return text(slide, x, y, w, 0.3, s, size=13, bold=True, color=color)


def content_slide(title, message, notes):
    s = prs.slides.add_slide(LAY_CONTENT)
    t = set_ph_text(s, 10, title)
    for r in t.text_frame.paragraphs[0].runs:
        r.font.size = Pt(30); r.font.bold = True
    for idx in (15, 16):
        el = ph(s, idx)._element
        el.getparent().remove(el)
    add_slide_number(s)
    text(s, L, 1.42, W, 0.55, message, size=17, color=GREY, name="Key message")
    s.notes_slide.notes_text_frame.text = notes
    return s


# ---------------- Cover ----------------
s = prs.slides.add_slide(LAY_TITLE)
set_ph_text(s, 10, "Medvi: AI Use Case")
set_ph_text(s, 1, "Medical receipt data extraction for the planned 2027 Claims Audit")
s.notes_slide.notes_text_frame.text = (
    "Purpose: explain the business background, why AI is needed, how Medvi works, the phased "
    "implementation approach and how Medvi can support audit testing. A live demonstration follows.")

# ---------------- 1. Background and Business Problem ----------------
s = content_slide(
    "Background and Business Problem",
    "Manual receipt testing takes significant effort, which limits how many receipts auditors can reasonably test.",
    "Today, business auditors sample medical claim receipts according to the audit methodology. For each receipt they review "
    "it, extract the relevant information, compare it with internal claims records and perform a series of audit tests. This "
    "is repetitive manual work, and it limits how many receipts can reasonably be tested. Our objective with Medvi is to "
    "automate receipt data extraction and selected audit tests. As an illustrative target only, subject to validation: where "
    "we test 100 receipts manually today, Medvi assisted testing could cover 1,000, which is 10 times the coverage. These "
    "figures are not an achieved result and not a confirmed audit sample size. The main value is not just saving time: it "
    "lets auditors test significantly more receipts without a proportional increase in manual effort.")

label(s, 1.95, "CURRENT MANUAL PROCESS  ·  FOR EACH SAMPLED RECEIPT")
steps = [("01", "Review the receipt"), ("02", "Extract relevant information"),
         ("03", "Compare with internal claims records"), ("04", "Perform audit tests")]
bw, gap = 2.79, 0.4
for i, (n, t) in enumerate(steps):
    x = L + i * (bw + gap)
    box(s, x, 2.32, bw, 0.95, name=f"Step {n}")
    text(s, x + 0.2, 2.42, bw - 0.4, 0.25, n, size=12, bold=True, color=RED)
    text(s, x + 0.2, 2.68, bw - 0.4, 0.55, t, size=14, bold=True)
    if i < 3:
        chevron(s, x + bw + 0.13, 2.32 + 0.95 / 2 - 0.13)

# illustrative comparison (left)
label(s, 3.58, "ILLUSTRATIVE TARGET  ·  SUBJECT TO VALIDATION", w=6.5)
b1 = box(s, L, 3.95, 2.75, 1.1, name="Current manual testing")
box_text(b1, [[("100 receipts", {"bold": True, "size": 24})], [("Current manual testing", {"size": 13, "color": GREY})]])
arrow_right(s, L + 2.75 + 0.12, 3.95 + 0.55 - 0.15, 0.4)
b2 = box(s, L + 3.4, 3.95, 3.1, 1.1, fill=RED, line=None, name="Potential Medvi assisted testing")
box_text(b2, [[("1,000 receipts", {"bold": True, "size": 24, "color": WHITE})],
              [("Potential Medvi assisted testing", {"size": 13, "color": WHITE})]])
text(s, L, 5.17, 6.5, 0.3, [[("Target: 10x audit testing coverage", {"bold": True, "size": 16, "color": RED})]])
text(s, L, 5.48, 6.5, 0.25, "Illustrative only. Not an achieved result or a confirmed audit sample size.",
     size=12, color=GREY)

# benefits (right)
bx0, bwid = 7.59, L + W - 7.59
label(s, 3.58, "KEY BUSINESS BENEFITS", x=bx0, w=bwid)
for i, t in enumerate(["Wider audit testing coverage",
                       "Reduced repetitive manual effort",
                       "Better ability to identify potential exceptions across a larger population"]):
    y = 3.95 + i * 0.6
    rule(s, bx0, y, bwid)
    text(s, bx0, y + 0.1, bwid, 0.45, t, size=15, bold=True)

val = box(s, L, 5.88, W, 0.5, fill=TINT, line=None, name="Main value")
box_text(val, [[("Main value:  ", {"bold": True, "color": RED}),
                ("auditors can test significantly more receipts without a proportional increase in manual effort.", {})]],
         size=15, align=PP_ALIGN.LEFT, pad=0.25)

# ---------------- 2. Why AI? ----------------
s = content_slide(
    "Why AI?",
    "Receipts come in thousands of formats and layouts. OCR alone cannot reliably find the fields we need.",
    "Medical receipts come from many different clinics and medical institutions, so there are thousands of different formats "
    "and layouts. Traditional OCR can read the text but cannot reliably tell which text is the practitioner, the date or the "
    "amount across all these layouts. Template or rule based extraction would need a template per layout, which means "
    "significant development and maintenance. AI understands the context of the receipt and returns the relevant information "
    "in one consistent structure. Medvi uses both: OCR to recognise the text and AI to extract the fields.")

rows = [
    ("", "Traditional OCR / template based", "Medvi: OCR + AI"),
    ("Reading the text", "Recognises the text on the receipt", "OCR recognises the text on the receipt"),
    ("Finding the relevant fields", "Needs a template or rules for each layout", "AI uses the context of the receipt to identify each field"),
    ("New receipt formats", "New templates or rules must be built", "No layout-specific template required"),
    ("Effort to maintain", "Significant development and maintenance", "Field definitions, not layout templates"),
    ("Output", "Raw text, or fields from known layouts only", "Relevant fields in one consistent, structured format"),
]
tbl_shape = s.shapes.add_table(len(rows), 3, Inches(L), Inches(2.05), Inches(W), Inches(0.4 * len(rows)))
tbl_shape.name = "OCR vs AI comparison"
tbl = tbl_shape.table
tblPr = tbl._tbl.tblPr
style = tblPr.find(qn("a:tableStyleId"))
if style is not None:
    style.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # No Style, Table Grid
tbl.first_row = True
tbl.horz_banding = False
for j, wd in enumerate([2.75, 4.8, 4.8]):
    tbl.columns[j].width = Inches(wd)
for i, r in enumerate(rows):
    tbl.rows[i].height = Inches(0.4)
    for j, val in enumerate(r):
        c = tbl.cell(i, j)
        c.margin_left = c.margin_right = Inches(0.12)
        c.margin_top = c.margin_bottom = Inches(0.04)
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf = c.text_frame
        tf.text = ""
        run = tf.paragraphs[0].add_run()
        run.text = val
        run.font.size = Pt(14)
        if i == 0:
            run.font.bold = True
            run.font.color.rgb = WHITE
            c.fill.solid()
            c.fill.fore_color.rgb = {0: WHITE, 1: GREY, 2: RED}[j]
        else:
            run.font.bold = (j == 0)
            run.font.color.rgb = DARK
            c.fill.solid()
            c.fill.fore_color.rgb = TINT if j == 0 else WHITE
# thin grey cell borders
for i in range(len(rows)):
    for j in range(3):
        tcPr = tbl.cell(i, j)._tc.get_or_add_tcPr()
        for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
            ln = etree.SubElement(tcPr, qn(tag), w="9525")
            sf = etree.SubElement(ln, qn("a:solidFill"))
            etree.SubElement(sf, qn("a:srgbClr"), val="D6D8DA")
        # borders must come before the fill element
        fill = tcPr.find(qn("a:solidFill"))
        if fill is not None:
            tcPr.remove(fill)
            tcPr.append(fill)

label(s, 5.0, "MEDVI COMBINES BOTH")
bx = [("OCR", "Recognises the text on the receipt"),
      ("AI", "Identifies and extracts the relevant fields"),
      ("Structured receipt data", "Consistent fields for audit testing")]
bw3 = 3.45
xs = [L, L + bw3 + 0.995, L + 2 * (bw3 + 0.995)]
for i, (h, d) in enumerate(bx):
    b = box(s, xs[i], 5.38, bw3, 0.85, fill=RED if i == 2 else WHITE, line=None if i == 2 else MID, name=h)
    col = WHITE if i == 2 else DARK
    box_text(b, [[(h, {"bold": True, "size": 16, "color": col})], [(d, {"size": 13, "color": col})]])
for i, sym in enumerate(["+", "="]):
    text(s, xs[i] + bw3, 5.38, 0.995, 0.85, sym, size=28, bold=True, color=MID, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


# ---------------- 3 & 4. Process flows ----------------
def flow_slide(title, message, img, notes):
    s = content_slide(title, message, notes)
    label(s, 2.0, "PROPOSED FLOW FOR REAL RECEIPTS  ·  NOT YET IMPLEMENTED OR APPROVED")
    # Crop the image's own title, subtitle and badge (kept in the file, so the crop can be undone in PowerPoint)
    cl, cr, ct, cb = 0.025, 0.02, 0.235, 0.04
    ar = (4800 * (1 - cl - cr)) / (2700 * (1 - ct - cb))
    h = 4.35
    w = h * ar
    pic = s.shapes.add_picture(img, Inches((13.333 - w) / 2), Inches(2.4), Inches(w), Inches(h))
    pic.crop_left, pic.crop_right, pic.crop_top, pic.crop_bottom = cl, cr, ct, cb
    pic.name = "Medvi process flow"
    pic._element.nvPicPr.cNvPr.set("descr", title + ". " + message)
    return s


flow_slide(
    "Medvi Process Flow: Option A",
    "Receipt images are converted to text, masked on the Internal Data Platform, then AI extracts the fields.",
    IMG_A,
    "Option A, a proposed flow for processing real receipts. It is not implemented or approved. "
    "(1) Approved receipt images are uploaded to SharePoint. (2) Azure Document Intelligence (OCR) converts them to text and "
    "(3) returns the OCR text to SharePoint. (4) The Internal Data Platform masks personal data and (5) uploads the masked text. "
    "(6) Only the masked text is sent to Azure OpenAI, which extracts the audit fields. (7) Structured results return to "
    "SharePoint and (8) the Internal Data Platform links them to the receipts for audit testing.")

flow_slide(
    "Medvi Process Flow: Option B",
    "Alternative: text is masked within Azure Compute before AI extraction, removing one SharePoint round trip.",
    IMG_B,
    "Option B, a proposed alternative. It is not implemented or approved. "
    "(1) Approved receipt images are uploaded to SharePoint. (2) Azure Document Intelligence (OCR) converts them to text. "
    "(3) A local model in Azure Compute masks personal data. (4) Only the masked text is sent to Azure OpenAI, which extracts "
    "the audit fields. (5) Structured results return to SharePoint and (6) the Internal Data Platform links them to the "
    "receipts for audit testing. The choice between Option A and Option B is still to be agreed.")

# ---------------- 5. Phased Implementation ----------------
s = content_slide(
    "Phased Implementation Approach",
    "A controlled approach that starts with synthetic receipts. Real receipts will be used only after approval.",
    "We are taking a controlled, phased approach. Phase 1 is the current phase: Medvi has been developed and initially tested "
    "with fictional receipts generated using AI, so no real customer information was used. Phase 2 is planned: real receipts "
    "with sensitive information masked before use, to validate performance on actual receipt formats. It needs data usage and "
    "security approval. Phase 3 is planned: original, unmasked real receipts as inputs, to support the 2027 Claims Audit, "
    "subject to security, privacy and business approval. Original receipts being the input does not mean unmasked "
    "information goes to Azure OpenAI. Receipt images and PDFs are never sent to Azure OpenAI; under the proposed workflow "
    "only approved masked OCR text is sent.")

prow = [
    ("", "Phase 1  ·  Current", "Phase 2  ·  Planned", "Phase 3  ·  Planned"),
    ("Status", "Development and initial testing performed", "Planned", "Planned"),
    ("Receipts used", "Synthetic receipts generated using AI", "Real receipts, sensitive information masked", "Original, unmasked real receipts"),
    ("Objective", "Develop and test Medvi", "Validate performance on actual receipt formats", "Support the 2027 Claims Audit"),
    ("Key activities", "Application development and functional testing", "Extraction accuracy validation and refinement", "Receipt extraction and audit testing"),
    ("Data protection", "No real customer information", "Sensitive information masked before use", "Approved data handling and masking controls"),
    ("Approval needed", "Synthetic data only", "Data usage and security approval", "Security, privacy and business approval"),
    ("Expected outcome", "Working application", "Validated solution", "Operational audit support"),
]
PH1_TINT = RGBColor(0xFB, 0xE7, 0xED)
t_shape = s.shapes.add_table(len(prow), 4, Inches(L), Inches(1.95), Inches(W), Inches(0.42 * len(prow)))
t_shape.name = "Phase comparison"
t = t_shape.table
st = t._tbl.tblPr.find(qn("a:tableStyleId"))
if st is not None:
    st.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"
t.first_row = True
t.horz_banding = False
for j, wd in enumerate([2.15, 3.4, 3.4, 3.4]):
    t.columns[j].width = Inches(wd)
for i, r in enumerate(prow):
    t.rows[i].height = Inches(0.42)
    for j, val in enumerate(r):
        c = t.cell(i, j)
        c.margin_left = c.margin_right = Inches(0.12)
        c.margin_top = c.margin_bottom = Inches(0.04)
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        c.text_frame.text = ""
        run = c.text_frame.paragraphs[0].add_run()
        run.text = val
        run.font.size = Pt(13)
        c.fill.solid()
        if i == 0:
            run.font.bold = True
            run.font.color.rgb = WHITE
            c.fill.fore_color.rgb = {0: WHITE, 1: RED}.get(j, GREY)
        else:
            run.font.bold = (j == 0) or (i == 1 and j == 1)
            run.font.color.rgb = RED if (i == 1 and j == 1) else DARK
            c.fill.fore_color.rgb = TINT if j == 0 else (PH1_TINT if j == 1 else WHITE)
for i in range(len(prow)):
    for j in range(4):
        tcPr = t.cell(i, j)._tc.get_or_add_tcPr()
        for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
            ln = etree.SubElement(tcPr, qn(tag), w="9525")
            sf = etree.SubElement(ln, qn("a:solidFill"))
            etree.SubElement(sf, qn("a:srgbClr"), val="D6D8DA")
        fill = tcPr.find(qn("a:solidFill"))
        if fill is not None:
            tcPr.remove(fill)
            tcPr.append(fill)

note = box(s, L, 5.95, 11.3, 0.5, fill=TINT, line=None, name="Data handling note")
box_text(note, [[("Phase 3 note:  ", {"bold": True, "color": RED}),
                 ("original receipts are inputs only. Receipt images and PDFs are never sent to Azure OpenAI; "
                  "only approved masked OCR text would be sent.", {})]],
         size=13, align=PP_ALIGN.LEFT, pad=0.2)

# ---------------- 6. Planned Audit Testing ----------------
s = content_slide(
    "Planned Audit Testing Using Extracted Data",
    "Structured receipt data from Medvi will support audit testing on both platforms, depending on the nature of each test.",
    "These are planned testing activities, subject to data availability, validation and approval. Medvi turns receipts into "
    "structured data. We plan to use both platforms together, choosing the platform by the nature of each test. On AIA "
    "Databricks, data analytics tests use predefined business rules and comparisons with internal claims, customer and policy "
    "records, for example data integrity, claimant details, policy coverage and duplicate receipts. Other checklist tests "
    "such as claim payment recalculation and authority checking could follow. On Azure ML with Azure OpenAI, AI assisted "
    "tests cover checks that need contextual understanding of medical information. AI only flags potential exceptions; it "
    "does not make medical or audit conclusions. All potential exceptions go to business auditors, who review them and draw "
    "the audit conclusions.")
label(s, 1.95, "PLANNED  ·  SUBJECT TO DATA AVAILABILITY, VALIDATION AND APPROVAL")

ry, rh = 2.38, 0.62
nodes = [("Medical claim receipts", L, 2.15, WHITE, DARK), ("Medvi", 3.04, 2.0, RED, WHITE),
         ("Structured receipt data", 5.44, 2.45, WHITE, DARK)]
for nm, x, w, f, c in nodes:
    b = box(s, x, ry, w, rh, fill=f, line=None if f == RED else MID, name=nm)
    box_text(b, nm, size=14, bold=True, color=c)
line(s, L + 2.15, ry + rh / 2, 3.04, ry + rh / 2, arrow=True)
line(s, 5.04, ry + rh / 2, 5.44, ry + rh / 2, arrow=True)
text(s, 8.39, ry, L + W - 8.39, rh, "Both platforms will be used together. Each test runs on the platform that suits it.",
     size=13, color=GREY, anchor=MSO_ANCHOR.MIDDLE)

py0, pH = 3.42, 2.15
pW = (W - 0.35) / 2
plats = [
    ("AIA Databricks: Data Analytics Testing",
     "Predefined rules and comparisons with internal claims, customer and policy records",
     ["Data integrity: receipt details vs claims system records",
      "Claimant details: patient name vs insured person",
      "Policy coverage: treatment date within the coverage period",
      "Duplicates: repeated receipt numbers or matching details"]),
    ("Azure ML and Azure OpenAI: AI Assisted Testing",
     "Checks that need contextual understanding of medical information",
     ["Is the treatment consistent with the diagnosis?",
      "Is the prescribed medication consistent with the diagnosis?",
      "Inconsistent diagnoses for the same person in a short period",
      "Unusual medical descriptions or medical necessity concerns"]),
]
centers = []
for k, (h, sub, items) in enumerate(plats):
    x = L + k * (pW + 0.35)
    centers.append(x + pW / 2)
    box(s, x, py0, pW, pH, name=h)
    text(s, x + 0.2, py0 + 0.14, pW - 0.4, 0.3, h, size=14, bold=True, color=RED)
    text(s, x + 0.2, py0 + 0.45, pW - 0.4, 0.4, sub, size=12, color=GREY)
    bullets(s, x + 0.2, py0 + 0.98, pW - 0.4, pH - 1.03, items, size=13, space_after=3)

# branch: structured data -> both platforms
sx = 5.44 + 2.45 / 2
by = ry + rh + 0.2
line(s, sx, ry + rh, sx, by)
line(s, centers[0], by, centers[1], by)
for cx in centers:
    line(s, cx, by, cx, py0, arrow=True)

# merge: both platforms -> common outcome
oy = py0 + pH + 0.3
for cx in centers:
    line(s, cx, py0 + pH, cx, oy, arrow=True)
out = box(s, L, oy, 11.3, 0.62, fill=TINT, line=None, name="Common outcome")
box_text(out, [[("Potential audit exceptions for business auditor review and assessment", {"bold": True})],
               [("AI flags items for review only. Business auditors draw the medical and audit conclusions.", {"color": GREY, "size": 13})]],
         size=14, align=PP_ALIGN.LEFT, pad=0.25)


# ---------------- Thank you ----------------
s = prs.slides.add_slide(LAY_THANKS)
set_ph_text(s, 11, "Thank you")
set_ph_text(s, 1, "Questions and discussion")
s.notes_slide.notes_text_frame.text = "Open for questions, then the live demonstration if not already shown."

# cover and thank-you layouts draw their own footer; stop the master's hidden duplicate footer drawing underneath
for lay in (LAY_TITLE, LAY_THANKS):
    lay._element.set("showMasterSp", "0")
for sl in prs.slides:
    for st in sl.shapes._spTree.iter(qn("p:style")):
        pass
    for st in list(sl.shapes._spTree.iter(qn("p:style"))):
        st.getparent().remove(st)
prs.save(OUT)
print("saved", OUT)
