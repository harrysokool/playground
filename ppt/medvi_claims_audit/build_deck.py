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
    "For the planned 2027 Claims Audit, auditors will sample medical claim receipts and perform a series of audit checks.",
    "As part of the planned 2027 Claims Audit, business auditors need to sample medical claim receipts and perform a series "
    "of audit checks. Today each receipt is reviewed by hand, the relevant information is extracted manually and then tested. "
    "This is repetitive, time consuming and needs significant manual effort. We aim to use AI to automate the receipt data "
    "extraction and support the audit testing that follows, so auditors can focus on exceptions and audit analysis.")

label(s, 2.2, "CURRENT PROCESS")
steps = [("01", "Sample medical claim receipts"), ("02", "Manually review each receipt"),
         ("03", "Extract relevant information by hand"), ("04", "Perform audit checks")]
bw, gap = 2.79, 0.4
for i, (n, t) in enumerate(steps):
    x = L + i * (bw + gap)
    box(s, x, 2.6, bw, 1.05, name=f"Step {n}")
    text(s, x + 0.2, 2.74, bw - 0.4, 0.25, n, size=12, bold=True, color=RED)
    text(s, x + 0.2, 3.02, bw - 0.4, 0.55, t, size=14, bold=True)
    if i < 3:
        chevron(s, x + bw + 0.13, 2.6 + 1.05 / 2 - 0.13)

label(s, 3.85, "CHALLENGES")
ch = [("Repetitive", "The same steps are repeated for every sampled receipt."),
      ("Time consuming", "Each receipt is read and its details recorded by hand."),
      ("Significant manual effort", "Effort grows with the number of receipts sampled.")]
cw, cg = 3.85, 0.4
for i, (h, d) in enumerate(ch):
    x = L + i * (cw + cg)
    rule(s, x, 4.22, cw)
    text(s, x, 4.35, cw, 0.8, [[(h, {"bold": True, "size": 16})], [(d, {"size": 14, "color": GREY})]], space_after=4)

aim = box(s, L, 5.45, W, 0.8, fill=TINT, line=None, name="Our aim")
box_text(aim, [[("Our aim:  ", {"bold": True, "color": RED}),
                ("use AI to automate receipt data extraction and support audit testing, reducing manual effort so auditors "
                 "can spend more time reviewing exceptions and performing audit analysis.", {})]],
         size=16, align=PP_ALIGN.LEFT, pad=0.25)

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
    "A step-by-step approach: only Phase 1 has been performed. Real receipts will be used only once approved.",
    "Phase 1 used fictional receipts generated with AI, so the application could be developed and tested without any customer "
    "information. Phase 2 is planned: real receipts with sensitive customer information masked, to measure extraction on "
    "actual formats and refine the application. Phase 3 is planned and subject to security, privacy and business approval: "
    "processing actual claim receipts within the approved AIA environment to support the 2027 Claims Audit.")

phases = [
    ("PHASE 1", "Synthetic Receipts", "Development and initial testing performed", True,
     ["Generate fictional medical receipts using AI",
      "Develop and test receipt extraction and practitioner verification",
      "Validate the application without using actual customer information"]),
    ("PHASE 2", "Masked Real Receipts", "Planned", False,
     ["Use real medical receipts with sensitive customer information masked",
      "Evaluate extraction accuracy across actual receipt formats",
      "Identify limitations and refine the application"]),
    ("PHASE 3", "Real Receipts", "Planned, subject to security, privacy and business approval", False,
     ["Process actual medical claim receipts within the approved AIA environment",
      "Support the planned 2027 Claims Audit",
      "Enable further audit testing and automation"]),
]
pw, pg, py, phh = 3.75, 0.55, 2.2, 3.85
for i, (tag, title, status, done, items) in enumerate(phases):
    x = L + i * (pw + pg)
    box(s, x, py, pw, phh, line=RED if done else MID, line_w=1.75 if done else 1.25, dash=not done, name=f"{tag.title()} box")
    ix, iw = x + 0.25, pw - 0.5
    text(s, ix, py + 0.22, iw, 0.25, tag, size=12, bold=True, color=RED if done else GREY)
    text(s, ix, py + 0.5, iw, 0.35, title, size=18, bold=True)
    pill = box(s, ix, py + 0.95, iw, 0.5, fill=RED if done else TINT, line=None, name=f"{tag.title()} status")
    box_text(pill, [[("Status: ", {"bold": True}), (status, {})]], size=12,
             color=WHITE if done else DARK, align=PP_ALIGN.LEFT, pad=0.12)
    bullets(s, ix, py + 1.65, iw, 2.0, items, size=14, space_after=8)
    if i < 2:
        arrow_right(s, x + pw + 0.1, py + phh / 2 - 0.15, pg - 0.2)

leg = py + phh + 0.25
box(s, L, leg + 0.05, 0.35, 0.2, line=RED, line_w=1.75, name="Legend performed")
text(s, L + 0.45, leg, 2.5, 0.3, "Performed", size=12, color=GREY, anchor=MSO_ANCHOR.MIDDLE)
box(s, L + 1.75, leg + 0.05, 0.35, 0.2, line=MID, line_w=1.25, dash=True, name="Legend planned")
text(s, L + 2.2, leg, 2.5, 0.3, "Planned", size=12, color=GREY, anchor=MSO_ANCHOR.MIDDLE)

# ---------------- 6. Audit Testing Opportunities ----------------
s = content_slide(
    "Audit Testing Opportunities",
    "Medvi converts unstructured medical receipts into structured data, creating a foundation for further audit automation.",
    "Once receipts are in a structured format, there are two potential ways to test them. These are potential downstream "
    "approaches and have not been fully implemented. Approach 1, data analytics testing: transfer the structured data to AIA "
    "Databricks and run predefined business rules, suited to deterministic checks. Approach 2, AI powered testing: use AI on "
    "the structured data for checks that need contextual understanding and are hard to write as fixed rules. In both cases, "
    "potential exceptions go to business auditors for review and assessment.")
label(s, 2.0, "POTENTIAL DOWNSTREAM TESTING APPROACHES  ·  NOT YET FULLY IMPLEMENTED")

top, bot = 2.45, 6.55
apH, apG = 1.85, 0.3
a1y, a2y = top, top + apH + apG
midY = top + (2 * apH + apG) / 2
nodeH = 1.1
ny = midY - nodeH / 2

# left chain
chain = [("Medical claim receipts", L, 1.5, WHITE, DARK), ("Medvi", 2.34, 1.2, RED, WHITE), ("Structured receipt data", 3.89, 1.5, WHITE, DARK)]
for t, x, w, f, c in chain:
    b = box(s, x, ny, w, nodeH, fill=f, line=None if f == RED else MID, name=t)
    box_text(b, t, size=14, bold=True, color=c)
line(s, L + 1.5, midY, 2.34, midY, arrow=True)
line(s, 3.54, midY, 3.89, midY, arrow=True)

apX, apW = 5.79, 4.75
approaches = [
    ("Approach 1: Data Analytics Testing",
     ["Transfer extracted data to AIA Databricks",
      "Perform DA testing using predefined business rules",
      "Identify exceptions for auditor review",
      "Suited to checks using deterministic rules"]),
    ("Approach 2: AI Powered Testing",
     ["Use AI to perform audit checks on extracted data",
      "Support testing that needs contextual understanding",
      "Identify potential exceptions for auditor review",
      "Suited to checks hard to express as fixed rules"]),
]
for (h, items), y in zip(approaches, (a1y, a2y)):
    box(s, apX, y, apW, apH, line=MID, dash=True, name=h)
    text(s, apX + 0.2, y + 0.14, apW - 0.4, 0.3, h, size=14, bold=True, color=RED)
    bullets(s, apX + 0.2, y + 0.48, apW - 0.4, apH - 0.55, items, size=13, space_after=3)

# branch lines: structured data -> approaches
bx1 = 5.39
jx = bx1 + 0.2
line(s, bx1, midY, jx, midY)
line(s, jx, a1y + apH / 2, jx, a2y + apH / 2)
line(s, jx, a1y + apH / 2, apX, a1y + apH / 2, arrow=True)
line(s, jx, a2y + apH / 2, apX, a2y + apH / 2, arrow=True)
# merge lines: approaches -> auditor review
rx = apX + apW
audX = 10.99
mx = rx + 0.2
line(s, rx, a1y + apH / 2, mx, a1y + apH / 2)
line(s, rx, a2y + apH / 2, mx, a2y + apH / 2)
line(s, mx, a1y + apH / 2, mx, a2y + apH / 2)
line(s, mx, midY, audX, midY, arrow=True)
aud = box(s, audX, midY - 0.75, L + W - audX, 1.5, fill=TINT, line=None, name="Auditor review")
box_text(aud, [[("Business auditor", {"bold": True})], [("review and assessment", {"bold": True})]], size=14)

# ---------------- Thank you ----------------
s = prs.slides.add_slide(LAY_THANKS)
set_ph_text(s, 11, "Thank you")
set_ph_text(s, 1, "Questions and discussion")
s.notes_slide.notes_text_frame.text = "Open for questions, then the live demonstration if not already shown."

for sl in prs.slides:
    for st in sl.shapes._spTree.iter(qn("p:style")):
        pass
    for st in list(sl.shapes._spTree.iter(qn("p:style"))):
        st.getparent().remove(st)
prs.save(OUT)
print("saved", OUT)
