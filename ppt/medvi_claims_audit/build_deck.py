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


def numbered(slide, x, y, w, h, items, size=14, color=DARK, space_after=4, name=None):
    tb = text(slide, x, y, w, h, items, size=size, color=color, space_after=space_after, name=name)
    for p in tb.text_frame.paragraphs:
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(Inches(0.3)))
        pPr.set("indent", str(-Inches(0.3)))
        etree.SubElement(pPr, qn("a:buFont"), typeface="+mj-lt")
        etree.SubElement(pPr, qn("a:buAutoNum"), type="arabicPeriod")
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
sub = ph(s, 1)
sub.left, sub.top, sub.width, sub.height = Inches(0.394), Inches(3.94), Inches(5.6), Inches(2.3)
tf = sub.text_frame
tf.word_wrap = True
for i, (t_, sz, b_) in enumerate([("Supporting the 2027 Audit", 16, False),
                                  ("Individual Life Claims: Risk and Control Validation over Minor Claims", 24, True),
                                  ("AI assisted receipt verification and audit testing", 14, False)]):
    p_ = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    if i:
        p_.space_before = Pt(10)
    r_ = p_.add_run(); r_.text = t_; r_.font.size = Pt(sz); r_.font.bold = b_
s.notes_slide.notes_text_frame.text = (
    "Medvi was developed specifically to support the upcoming 2027 audit, Individual Life Claims: Risk and Control "
    "Validation over Minor Claims. The audit is the starting point; AI is the solution. Today we cover the audit "
    "background, why AI is needed, the proposed process flows, the phased implementation and planned audit testing.")

# ---------------- 1. Audit Background and Business Need ----------------
s = content_slide(
    "Audit Background and Business Need",
    "The upcoming audit created the business need for Medvi.",
    "The starting point is the audit, not the technology. As part of the upcoming 2027 Individual Life Claims audit, "
    "Risk and Control Validation over Minor Claims, business auditors will sample minor claims according to the audit "
    "methodology and perform receipt verification and other audit tests. Today auditors manually review the corresponding "
    "medical receipts and perform the required checks. This takes significant manual effort and limits the extent of "
    "audit testing. To support this audit, we developed Medvi, which uses AI to extract receipt data so that audit testing "
    "is more efficient and covers more.")


def simple_flow(s, y, items, hi, h=0.75):
    fw, fg = 2.79, 0.4
    for i, t_ in enumerate(items):
        x = L + i * (fw + fg)
        b = box(s, x, y, fw, h, fill=RED if i == hi else WHITE, line=None if i == hi else MID, name=t_)
        box_text(b, t_, size=14, bold=True, color=WHITE if i == hi else DARK)
        if i < len(items) - 1:
            chevron(s, x + fw + 0.13, y + h / 2 - 0.13)


simple_flow(s, 2.1, ["Upcoming Claims Audit", "Manual Receipt Verification",
                     "Limitations of Manual Testing", "Development of Medvi"], hi=3)

secs = [("Audit Background",
         "As part of the upcoming 2027 Individual Life Claims audit, business auditors will sample minor claims "
         "according to the audit methodology and perform receipt verification and other audit tests."),
        ("Current Challenge",
         "Auditors manually review the corresponding medical receipts and perform the required checks. This requires "
         "significant manual effort and limits the extent of audit testing."),
        ("Our Solution",
         "To support this audit, we developed Medvi to leverage AI for receipt data extraction, enabling more "
         "efficient audit testing and wider testing coverage.")]
sy, sh = 3.3, 1.02
for i, (h_, body) in enumerate(secs):
    y = sy + i * sh
    rule(s, L, y, W)
    text(s, L, y + 0.2, 2.9, 0.4, h_, size=16, bold=True, color=RED)
    text(s, L + 3.1, y + 0.2, W - 3.1, 0.7, body, size=15)

# ---------------- 2. Why AI? ----------------
s = content_slide(
    "Why AI?",
    "AI helps us obtain structured data directly from original medical receipts.",
    "Two reasons. First, claims system information may have been entered by customers or other parties during claims "
    "submission and processing. For audit purposes we need information directly from the original medical receipts, to "
    "verify the claims system records independently rather than relying only on existing system data. Second, receipts "
    "come in many formats and layouts. Traditional OCR recognises text but cannot reliably identify the relevant fields "
    "across formats. AI uses the context of the receipt to extract the information into one consistent structure. "
    "Original receipts are not assumed to be authentic and AI output is not assumed to be accurate: the extracted data "
    "supports independent audit verification and remains subject to validation.")

simple_flow(s, 2.1, ["Original medical receipts", "OCR and AI extraction",
                     "Structured receipt data", "Verification against claims system records"], hi=1)

colw = (W - 0.6) / 2
cols = [("1.  Obtain data directly from source documents",
         ["Claims system information may have been entered by customers or other parties during claims submission and processing.",
          "For audit purposes, we need information directly from the original medical receipts to independently verify the "
          "claims system records, rather than relying solely on existing system data."]),
        ("2.  Overcome the limitations of traditional OCR",
         ["Medical receipts come in many different formats and layouts.",
          "Traditional OCR recognises text but cannot reliably identify the relevant fields across formats.",
          "AI understands the context of receipt information and extracts it into a consistent, structured format for audit testing."])]
for k, (h_, items) in enumerate(cols):
    x = L + k * (colw + 0.6)
    rule(s, x, 3.3, colw)
    text(s, x, 3.5, colw, 0.4, h_, size=16, bold=True, color=RED)
    text(s, x, 4.0, colw, 2.0, items, size=14, space_after=8)

text(s, L, 6.05, W, 0.5,
     "Examples: patient name, treatment date, diagnosis and receipt amount. Extracted data supports independent audit "
     "verification and remains subject to validation.", size=13, color=GREY)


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
    "We are taking a controlled, phased approach. Phase 1, synthetic receipts: Medvi has been developed and initially tested "
    "with fictional receipts generated using AI, so no real customer data was involved. Phase 2, limited masked data, is "
    "planned: a limited sample of actual medical receipts with sensitive customer information masked, to validate extraction "
    "accuracy and effectiveness on actual receipt formats before any operational use. It needs data usage and security "
    "approval. Phase 3, actual receipts, is planned: original medical receipts as application inputs to support the 2027 "
    "audit, Individual Life Claims: Risk and Control Validation over Minor Claims, subject to security, privacy and business approval. Original receipts being the input does not mean "
    "unmasked information goes to Azure OpenAI. Receipt images and PDFs are never sent to Azure OpenAI; under the proposed "
    "workflow only approved masked OCR text would be sent.")

prow = [
    ("", "Phase 1 (Synthetic Receipts)", "Phase 2 (Limited Masked Data)", "Phase 3 (Actual Receipts)"),
    ("Status and Target Timeline", "Current, December 2026. Development and initial testing performed",
     "Target completion by end of December 2026, subject to approval",
     "Target completion in January or February 2027, subject to approval"),
    ("Receipts used", "Synthetic receipts generated using AI", "Limited sample of actual medical receipts, with sensitive customer information masked", "Original medical receipts as application inputs"),
    ("Purpose", "Develop Medvi and test its functions", "Validate extraction accuracy and effectiveness on actual receipt formats", "Support the 2027 audit, Individual Life Claims: Risk and Control Validation over Minor Claims"),
    ("Approval requirements", "No real customer data involved", "Data usage and security approval", "Security, privacy and business approval"),
    ("Expected outcome", "Working application", "Solution validated before operational use", "Operational audit support"),
]
PH1_TINT = RGBColor(0xFB, 0xE7, 0xED)
t_shape = s.shapes.add_table(len(prow), 4, Inches(L), Inches(1.95), Inches(W), Inches(0.5 * len(prow)))
t_shape.name = "Phase comparison"
t = t_shape.table
st = t._tbl.tblPr.find(qn("a:tableStyleId"))
if st is not None:
    st.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"
t.first_row = True
t.horz_banding = False
for j, wd in enumerate([1.85, 3.5, 3.5, 3.5]):
    t.columns[j].width = Inches(wd)
for i, r in enumerate(prow):
    t.rows[i].height = Inches(0.5)
    for j, val in enumerate(r):
        c = t.cell(i, j)
        c.margin_left = c.margin_right = Inches(0.12)
        c.margin_top = c.margin_bottom = Inches(0.04)
        c.vertical_anchor = MSO_ANCHOR.MIDDLE
        c.text_frame.text = ""
        run = c.text_frame.paragraphs[0].add_run()
        run.text = val
        run.font.size = Pt(14)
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

note = box(s, L, 6.12, 11.3, 0.5, fill=TINT, line=None, name="Data handling note")
box_text(note, [[("Data protection:  ", {"bold": True, "color": RED}),
                 ("receipt images and PDFs are never sent to Azure OpenAI. Under the proposed workflow, "
                  "only approved masked OCR text would be sent.", {})]],
         size=13, align=PP_ALIGN.LEFT, pad=0.2)

# ---------------- 6. Planned Audit Testing ----------------
s = content_slide(
    "Planned Audit Testing Using Extracted Data",
    "Structured receipt data from Medvi will support different audit tests on two complementary platforms.",
    "These are planned testing activities, subject to data availability, validation and approval. Medvi turns receipts into "
    "structured data. Both platforms will be used, each for different audit tests; they are not alternatives. On AIA "
    "Databricks, data analytics tests use predefined business rules and comparisons with internal claims, customer and policy "
    "records: data integrity, claimant details, policy coverage and duplicate receipt detection. On Azure ML with Azure "
    "OpenAI, AI assisted tests check whether the diagnosis is consistent with the patient's recorded sex, where relevant "
    "information is available, and whether the treatment and prescribed medication are consistent with the diagnosis. "
    "These tests only flag potential inconsistencies for further review, subject to appropriate medical guidance and "
    "validation. The numbered lists end with an ellipsis because these are illustrative examples; further audit tests may "
    "be developed in future. Business auditors review potential exceptions and determine audit conclusions, with medical input where "
    "necessary.")
label(s, 1.95, "PLANNED  ·  SUBJECT TO DATA AVAILABILITY, VALIDATION AND APPROVAL")

ry, rh = 2.32, 0.55
nodes = [("Medical claim receipts", L, 2.15, WHITE, DARK), ("Medvi", 3.04, 2.0, RED, WHITE),
         ("Structured receipt data", 5.44, 2.45, WHITE, DARK)]
for nm, x, w, f, c in nodes:
    b = box(s, x, ry, w, rh, fill=f, line=None if f == RED else MID, name=nm)
    box_text(b, nm, size=14, bold=True, color=c)
line(s, L + 2.15, ry + rh / 2, 3.04, ry + rh / 2, arrow=True)
line(s, 5.04, ry + rh / 2, 5.44, ry + rh / 2, arrow=True)

py0, pH = 3.22, 2.72
pW = (W - 0.35) / 2
plats = [
    ("AIA Databricks: Data Analytics Testing",
     "Predefined rules and comparisons with claims, customer and policy records",
     ["Data integrity: compare receipt details against claims system records",
      "Claimant details: compare patient name against the insured person",
      "Policy coverage: verify whether the treatment date falls within the policy coverage period",
      "Duplicate receipt detection",
      "…"]),
    ("Azure ML and Azure OpenAI: AI Assisted Testing",
     "Flags potential inconsistencies for further review, subject to medical guidance and validation",
     ["Diagnosis and recorded patient sex consistency, where relevant information is available",
      "Diagnosis and treatment consistency",
      "Medication and diagnosis consistency",
      "…"]),
]
centers = []
for k, (h, sub, items) in enumerate(plats):
    x = L + k * (pW + 0.35)
    centers.append(x + pW / 2)
    box(s, x, py0, pW, pH, name=h)
    text(s, x + 0.2, py0 + 0.14, pW - 0.4, 0.3, h, size=14, bold=True, color=RED)
    text(s, x + 0.2, py0 + 0.42, pW - 0.4, 0.4, sub, size=12, color=GREY)
    numbered(s, x + 0.2, py0 + 0.88, pW - 0.4, pH - 0.93, items, size=13, space_after=1)


# branch: structured data -> both platforms
sx = 5.44 + 2.45 / 2
by = ry + rh + 0.15
line(s, sx, ry + rh, sx, by)
line(s, centers[0], by, centers[1], by)
for cx in centers:
    line(s, cx, by, cx, py0, arrow=True)

# merge: both platforms -> common outcome
oy = py0 + pH + 0.18
for cx in centers:
    line(s, cx, py0 + pH, cx, oy, arrow=True)
out = box(s, L, oy, 11.3, 0.62, fill=TINT, line=None, name="Common outcome")
box_text(out, [[("Potential audit exceptions for business auditor review and assessment", {"bold": True})],
               [("Business auditors review potential exceptions and determine audit conclusions, with medical input where necessary.", {"color": GREY, "size": 13})]],
         size=14, align=PP_ALIGN.LEFT, pad=0.25)


# ---------------- Thank you ----------------
s = prs.slides.add_slide(LAY_THANKS)
set_ph_text(s, 11, "Thank you")
set_ph_text(s, 1, "Questions and discussion")
s.notes_slide.notes_text_frame.text = "Open for questions, then the live demonstration if not already shown."

# ---------------- Appendix ----------------
s = content_slide(
    "Appendix: Questions for Discussion",
    "Open questions for discussion. Neither approach has been approved.",
    "Two open questions. First, at which phase are we required to complete the AI Assessment Form: Phase 1 with synthetic "
    "receipts, Phase 2 with limited masked data, or Phase 3 with actual receipts? Second, can we use a local LLM within "
    "the Azure ML environment to mask sensitive information before OCR text is sent to Azure OpenAI, as proposed in "
    "Option B? The potential benefit is a simpler workflow, removing an extra data transfer round trip between Azure "
    "Compute and the Internal Data Platform through SharePoint. Neither approach has been approved.")

qy = 2.1
rule(s, L, qy, W)
text(s, L, qy + 0.2, W, 0.4, "1.  AI Assessment Requirements", size=16, bold=True, color=RED)
text(s, L, qy + 0.65, W, 0.4,
     "At which phase of the Medvi implementation are we required to complete the AI Assessment Form?", size=15)
bullets(s, L + 0.3, qy + 1.1, W - 0.3, 1.0,
        ["Phase 1 (Synthetic Receipts)", "Phase 2 (Limited Masked Data)", "Phase 3 (Actual Receipts)"],
        size=15, space_after=4)

qy2 = 4.35
rule(s, L, qy2, W)
text(s, L, qy2 + 0.2, W, 0.4, "2.  Local LLM for Data Masking", size=16, bold=True, color=RED)
text(s, L, qy2 + 0.65, W, 0.6,
     "Can we use a local LLM within the Azure ML environment to mask sensitive information before sending OCR text "
     "to Azure OpenAI, as proposed in Option B?", size=15)
text(s, L, qy2 + 1.35, W, 0.6,
     [[("Potential benefit:  ", {"bold": True}),
       ("simplify the workflow by eliminating an additional data transfer round trip between Azure Compute and the "
        "Internal Data Platform through SharePoint.", {})]], size=15)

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
