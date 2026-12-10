"""Build the report as DOCX and PDF from report/report.md.

  python tools/build_docs.py

Needs pypandoc_binary, python-docx and Microsoft Word (for the PDF export
and to fill in the table of contents).
"""

import subprocess
import sys
from pathlib import Path

import pypandoc
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "report" / "report.md"
BUILD = ROOT / "build"
OUT_DOCX = ROOT / "downloads" / "Nordic-Green-Energy-Network-Security-Project.docx"
OUT_PDF = OUT_DOCX.with_suffix(".pdf")

INK = RGBColor(0x1E, 0x1B, 0x4B)
ACCENT = RGBColor(0x37, 0x30, 0xA3)


def make_reference():
    ref = BUILD / "reference.docx"
    data = subprocess.run(
        [pypandoc.get_pandoc_path(), "--print-default-data-file", "reference.docx"],
        capture_output=True, check=True,
    ).stdout
    ref.write_bytes(data)
    doc = Document(ref)
    st = doc.styles
    for name in ("Normal", "Body Text", "First Paragraph", "Compact"):
        if name in [s.name for s in st]:
            f = st[name].font
            f.name = "Calibri"
            f.size = Pt(11)
    for name, size in (("Title", 26), ("Subtitle", 14), ("Heading 1", 18), ("Heading 2", 13.5), ("Heading 3", 12)):
        s = st[name]
        s.font.name = "Calibri"
        s.font.size = Pt(size)
        s.font.color.rgb = INK if name != "Heading 2" else ACCENT
        s.font.bold = name != "Subtitle"
    for name in ("Author", "Date"):
        if name in [s.name for s in st]:
            st[name].font.size = Pt(12)
    if "Source Code" in [s.name for s in st]:
        st["Source Code"].font.size = Pt(8.5)
    for name in ("Verbatim Char",):
        if name in [s.name for s in st]:
            st[name].font.name = "Consolas"
            st[name].font.size = Pt(8.5)
    if "Image Caption" in [s.name for s in st]:
        st["Image Caption"].font.size = Pt(9.5)
        st["Image Caption"].font.italic = True
    for name, fill, edge, ink in (
        ("Source Box", "E7F6EE", "0F766E", RGBColor(0x06, 0x4E, 0x3B)),
        ("University Box", "E8EEFB", "1954A6", RGBColor(0x1E, 0x3A, 0x8A)),
    ):
        box = st.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        box.base_style = st["Normal"]
        box.font.size = Pt(10.5)
        box.font.color.rgb = ink
        box.paragraph_format.space_before = Pt(6)
        box.paragraph_format.space_after = Pt(8)
        pPr = box.element.get_or_add_pPr()
        bdr = OxmlElement("w:pBdr")
        bdr.append(border("left", sz="36", color=edge))
        for side in ("top", "bottom", "right"):
            bdr.append(border(side, sz="4", color=fill))
        pPr.append(bdr)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill)
        pPr.append(shd)
        ind = OxmlElement("w:ind")
        ind.set(qn("w:left"), "180")
        ind.set(qn("w:right"), "180")
        pPr.append(ind)
    sec = doc.sections[0]
    p = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for tag, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if tag:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)
    doc.save(ref)
    return ref


def border(tag, val="single", sz="4", color="CBD5E1"):
    el = OxmlElement(f"w:{tag}")
    el.set(qn("w:val"), val)
    el.set(qn("w:sz"), sz)
    el.set(qn("w:space"), "0")
    el.set(qn("w:color"), color)
    return el


def style_tables(path):
    doc = Document(path)
    for table in doc.tables:
        tblPr = table._tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            borders.append(border(side))
        tblPr.append(borders)
        for row_i, row in enumerate(table.rows):
            for cell in row.cells:
                for para in cell.paragraphs:
                    for r in para.runs:
                        r.font.size = Pt(9.5)
                        if row_i == 0:
                            r.font.bold = True
                if row_i == 0:
                    tcPr = cell._tc.get_or_add_tcPr()
                    shd = OxmlElement("w:shd")
                    shd.set(qn("w:val"), "clear")
                    shd.set(qn("w:color"), "auto")
                    shd.set(qn("w:fill"), "EEF2FF")
                    tcPr.append(shd)
        hdr = table.rows[0]._tr.get_or_add_trPr()
        rep = OxmlElement("w:tblHeader")
        rep.set(qn("w:val"), "true")
        hdr.append(rep)
    doc.save(path)


def word_finish(docx, pdf):
    ps = f"""
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$d = $w.Documents.Open('{docx}')
foreach ($t in $d.TablesOfContents) {{ $t.Update() }}
$d.Fields.Update() | Out-Null
$d.Save()
$d.ExportAsFixedFormat('{pdf}', 17, $false, 0, 0, 0, 0, 0, $true, $true, 1)
$d.Close()
$w.Quit()
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def main():
    BUILD.mkdir(exist_ok=True)
    OUT_DOCX.parent.mkdir(exist_ok=True)
    ref = make_reference()
    pypandoc.convert_file(
        str(SRC), "docx", outputfile=str(OUT_DOCX),
        extra_args=[
            f"--reference-doc={ref}",
            "--toc", "--toc-depth=2",
            "--number-sections",
            f"--resource-path={SRC.parent}",
            "--metadata=toc-title:Contents",
        ],
    )
    style_tables(OUT_DOCX)
    if "--no-pdf" not in sys.argv:
        word_finish(OUT_DOCX, OUT_PDF)
    print("built", OUT_DOCX.name, "and", OUT_PDF.name)


if __name__ == "__main__":
    main()
