"""Build paper.docx from paper.md with academic formatting:
Times New Roman 12pt, 1.5 line spacing, justified body, styled headings,
bordered table, hanging-indent Harvard reference list, A4."""

import re

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

SRC = r"L:\Claude\cryptology-assessment\paper.md"
OUT = r"L:\Claude\cryptology-assessment\paper.docx"

doc = Document()

# Page: A4, 2.5 cm margins
for section in doc.sections:
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    for attr in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(section, attr, Cm(2.5))

# Base style
normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

h1 = doc.styles["Heading 1"]
h1.font.name = "Times New Roman"
h1.font.size = Pt(14)
h1.font.bold = True
h1.paragraph_format.space_before = Pt(18)
h1.paragraph_format.space_after = Pt(8)
for h in (h1,):
    rpr = h.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(a), "Times New Roman")
    color = rpr.find(qn("w:color"))
    if color is None:
        color = OxmlElement("w:color")
        rpr.append(color)
    color.set(qn("w:val"), "000000")

INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")


def add_runs(par, text):
    for tok in INLINE.split(text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            run = par.add_run(tok[2:-2])
            run.bold = True
        elif tok.startswith("*") and tok.endswith("*"):
            run = par.add_run(tok[1:-1])
            run.italic = True
        elif tok.startswith("`") and tok.endswith("`"):
            run = par.add_run(tok[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(11)
        else:
            par.add_run(tok)


def set_cell_border(cell):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "666666")
        borders.append(el)
    tc_pr.append(borders)


text = open(SRC, encoding="utf-8").read()
lines = text.splitlines()

in_references = False
table_buf = []
i = 0


def flush_table(rows):
    rows = [r for r in rows if not re.match(r"^\|[\s:|-]+\|$", r)]
    parsed = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    tbl = doc.add_table(rows=len(parsed), cols=len(parsed[0]))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = True
    for ri, row in enumerate(parsed):
        for ci, cell_text in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.text = ""
            par = cell.paragraphs[0]
            par.alignment = (
                WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.CENTER
            )
            par.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
            par.paragraph_format.space_after = Pt(2)
            run = par.add_run(cell_text)
            run.font.size = Pt(10.5)
            if ri == 0:
                run.bold = True
            set_cell_border(cell)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(0)
    sp.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE


while i < len(lines):
    line = lines[i].rstrip()
    if line.startswith("|"):
        table_buf.append(line)
        i += 1
        continue
    if table_buf:
        flush_table(table_buf)
        table_buf = []

    if not line.strip():
        i += 1
        continue

    if line.startswith("# ") and not line.startswith("##"):
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.space_after = Pt(18)
        run = par.add_run(line[2:])
        run.bold = True
        run.font.size = Pt(16)
    elif line.startswith("## "):
        title = line[3:]
        doc.add_heading(title, level=1)
        if title == "References":
            in_references = True
    elif in_references:
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.LEFT
        par.paragraph_format.left_indent = Cm(1.0)
        par.paragraph_format.first_line_indent = Cm(-1.0)  # hanging indent
        par.paragraph_format.space_after = Pt(10)
        add_runs(par, line)
    elif line.startswith("*Table"):
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.space_after = Pt(12)
        run = par.add_run(line.strip("*"))
        run.italic = True
        run.font.size = Pt(10.5)
    else:
        par = doc.add_paragraph()
        add_runs(par, line)
    i += 1

if table_buf:
    flush_table(table_buf)

# Footer with page number
footer = doc.sections[0].footer
fp = footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fld_begin = OxmlElement("w:fldChar")
fld_begin.set(qn("w:fldCharType"), "begin")
instr = OxmlElement("w:instrText")
instr.set(qn("xml:space"), "preserve")
instr.text = "PAGE"
fld_end = OxmlElement("w:fldChar")
fld_end.set(qn("w:fldCharType"), "end")
run = fp.add_run()
run._r.append(fld_begin)
run._r.append(instr)
run._r.append(fld_end)
run.font.name = "Times New Roman"
run.font.size = Pt(10)

doc.save(OUT)
print("saved", OUT)
