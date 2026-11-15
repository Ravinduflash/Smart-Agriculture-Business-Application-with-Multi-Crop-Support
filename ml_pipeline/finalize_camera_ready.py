# -*- coding: utf-8 -*-
"""Final in-place touches to the author-edited camera-ready file.

The user now edits 'Cam Ready Paper SLAAI ICAI 2026.docx' in Word, so it is
no longer rebuilt by make_camera_ready.py; this script edits it directly:
  1. fixes the 'da-night' typo left by the dash-to-hyphen replacement;
  2. restores the full-resolution Fig. 4 screenshot (Word down-sampled it to
     220 ppi on save) and turns off automatic picture compression;
  3. adds the IEEE copyright notice ("All other papers" category) at the
     bottom of the first page, as a first-page-only footer.

Usage: python finalize_camera_ready.py "<path to docx>"
"""
import sys
from io import BytesIO
from pathlib import Path

import docx
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PIL import Image

HERE = Path(__file__).resolve().parent
FIG4 = HERE / "figures" / "cr" / "fig4_ml_hub.jpg"
FIG4_CROP_BOTTOM = 488                         # same crop as make_camera_ready.py
NOTICE = "979-8-3195-4119-2/26/$31.00 ©2026 IEEE"
SETTINGS_AFTER = ["forceUpgrade", "captions", "readModeInkLockDown",
                  "smartTagType", "schemaLibrary", "shapeDefaults",
                  "doNotEmbedSmartTags", "decimalSymbol", "listSeparator"]

path = Path(sys.argv[1])
d = docx.Document(str(path))

# 1. typo from the dash replacement ('da-night' may span several runs) --------
hits = [p for p in d.paragraphs if "da-night" in p.text]
if hits:                                      # already fixed on a re-run
    assert len(hits) == 1 and hits[0].text.count("da-night") == 1, "expected one 'da-night'"
    p = hits[0]
    pos = p.text.index("da-night") + 2        # insert 'y' after 'da'
    offset = 0
    for r in p.runs:
        if offset < pos <= offset + len(r.text):
            k = pos - offset
            r.text = r.text[:k] + "y" + r.text[k:]
            break
        offset += len(r.text)
    assert "day-night" in p.text and "da-night" not in p.text

# 2. full-resolution Fig. 4, and stop Word re-compressing pictures ------------
cap = next(p for p in d.paragraphs if p.text.startswith("Fig. 4."))
blip = cap._element.getprevious().xpath(".//a:blip")[0]
assert not cap._element.getprevious().xpath(".//a:srcRect[@l or @t or @r or @b]"), \
    "Fig. 4 was cropped in Word; leaving the picture as it is"
im = Image.open(FIG4)
im = im.crop((0, 0, im.width, FIG4_CROP_BOTTOM))
buf = BytesIO()
im.save(buf, format="PNG")
d.part.related_parts[blip.get(qn("r:embed"))]._blob = buf.getvalue()

settings = d.settings.element
if settings.find(qn("w:doNotAutoCompressPictures")) is None:
    el = settings.makeelement(qn("w:doNotAutoCompressPictures"), {})
    w_ns = qn("w:x").split("}")[0] + "}"
    later = {qn(f"w:{t}") for t in SETTINGS_AFTER}
    # schema order: before the elements listed above and any w14/w15 extras
    nxt = next((c for c in settings if isinstance(c.tag, str)
                and (c.tag in later or not c.tag.startswith(w_ns))), None)
    if nxt is not None:
        nxt.addprevious(el)
    else:
        settings.append(el)

# 3. IEEE copyright notice on page 1 only --------------------------------------
# Page 1 holds three sections (title block, author rule, two-column body).
# All get "different first page"; the first-page footer is defined once on
# section 1 and inherited by the others, so page 1 shows it whichever
# section Word takes the footer from, and pages 2+ (default footer) stay blank.
for i, s in enumerate(d.sections):
    s.different_first_page_header_footer = True
    if i == 0:
        f = s.first_page_footer
        f.is_linked_to_previous = False
        p = f.paragraphs[0]
        for r in list(p.runs):
            r._element.getparent().remove(r._element)
        run = p.add_run(NOTICE)
        run.font.name = "Times New Roman"
        run.font.size = Pt(8)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        # page 1 takes the footer margins of the title section (0.5 in); indent
        # so the notice lines up with the left text column of the body
        p.paragraph_format.left_indent = d.sections[-1].left_margin - s.left_margin
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)

d.save(str(path))
print(f"updated {path}")
