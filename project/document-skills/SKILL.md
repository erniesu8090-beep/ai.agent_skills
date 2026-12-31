---
name: document-skills
description: "Microsoft Office（Word .docx、Excel .xlsx、PowerPoint .pptx）與 PDF（.pdf）全功能文件處理套件，涵蓋文件建立、專業排版、Excel 公式重算（recalc.py）、表格美化、簡報投影片製作、PDF 文字／表格擷取、表單填寫、浮水印與 OCR。當使用者需要建立、讀取、編輯、分析或轉換 Word、Excel、PPT 或 PDF 檔案時使用。"
license: Apache-2.0
---

# Document Skills (Office & PDF Processing Suite)

This skill provides a unified, production-grade toolkit for creating, reading, modifying, and formatting Microsoft Office documents (.docx, .xlsx, .pptx) and PDF files (.pdf).

## Quick Navigation (Sub-Guides)

Depending on the document type you are working with, refer to the corresponding sub-guide in `references/`:

| Document Type | Formats | Primary Sub-Guide | Key Scripts |
|---|---|---|---|
| **Excel & Spreadsheets** | .xlsx, .csv | `references/xlsx.md` | `scripts/recalc.py` |
| **Word Documents** | .docx | `references/docx.md` | `scripts/accept_changes.py`, `scripts/comment.py`, `scripts/merge_runs.py`, `scripts/office/validate.py` |
| **PowerPoint Presentations** | .pptx, .potx | `references/pptx.md` | `scripts/add_slide.py`, `scripts/apply_theme.js`, `scripts/clean.py`, `scripts/slide_text.py`, `scripts/thumbnail.py`, `scripts/office/validate.py` |
| **PDF Documents & Forms** | .pdf | `references/pdf.md`<br>`references/pdf-forms.md`<br>`references/pdf-reference.md` | `scripts/fill_fillable_fields.py`, `scripts/extract_form_field_info.py`, `scripts/convert_pdf_to_images.py` |
| **Engineering Reports & Guides** | .pdf, .docx | `references/engineering-report-style.md` | Typography, SVG/PNG flowcharts, plain-language & anti-jargon rules |
| **NotebookLM Handoff (Compliant)** | .md, .txt, .csv, folder | `references/notebooklm-handoff.md` | `scripts/pack_notebooklm_sources.py` (zero-dep packer, TOC & prompt chips) |

---

## 1. Excel & Tabular Data (.xlsx)
- **Key Capabilities**: Professional financial model formatting, visual hierarchy, clean zebra striping, explicit column width calculation, formula recalculation.
- **Formula Recalculation**: `openpyxl` does not evaluate formula values. When writing formulas (`=SUM(...)`, `=AVERAGE(...)`), run `python scripts/recalc.py <file.xlsx>` to recalculate on a copy, cache evaluated `<v>` values back into XML, and inspect `not_computed` entries for unsupported functions or external links.
- **Details**: See `references/xlsx.md`.

## 2. Word Documents (.docx)
- **Key Capabilities**: Professional corporate report typography, multi-level numbering, table styling with explicit cell widths, headers/footers, tracked changes and comments.
- **Validation & Helpers**: Use `scripts/comment.py` to annotate Word documents, `scripts/accept_changes.py` to review tracked revisions, `scripts/merge_runs.py` to clean fragmented XML text runs, and `scripts/office/validate.py` for XSD/redlining checks (`--auto-repair`).
- **Details**: See `references/docx.md`.

## 3. PowerPoint Presentations (.pptx)
- **Key Capabilities**: Clean slide structure, structured decks with themes/layouts/sections, 16:9 widescreen layout, modern typography, card-based component layouts, contrast and readability rules, speaker notes.
- **Automation Helpers**: Use `scripts/slide_text.py` to extract slide text/tables/charts/notes as Markdown, `scripts/apply_theme.js` to write `THEME` colors/name into `ppt/theme/theme1.xml`, `scripts/add_slide.py` for structured slide duplication, `scripts/clean.py` for XML hygiene, `scripts/thumbnail.py` for visual slide grids, and `scripts/office/validate.py` for OOXML schema/chart/slide checks.
- **Details**: See `references/pptx.md`.

## 4. PDF Extraction & Manipulation (.pdf)
- **Key Capabilities**: Text and tabular data extraction (`pypdf`, `pdfplumber`), merging/splitting, form detection and field filling, visual annotation overlay, watermarking, and OCR.
- **Form Filling**: Check fillable fields with `scripts/check_fillable_fields.py`, inspect coordinates via `scripts/extract_form_structure.py`, and fill fields using `scripts/fill_fillable_fields.py` or `scripts/fill_pdf_form_with_annotations.py`.
- **Details**: See `references/pdf.md`, `references/pdf-forms.md`, and `references/pdf-reference.md`.

## 5. Engineering Reports, Technical Guides & Calculations (.pdf, .docx)
- **Key Capabilities**: Readable engineering report typography (generous margins, 1.5–1.6x line spacing, bulleted segments, caption placement), ANSI/ISO vector SVG or PNG decision/calculation flowcharts, and plain-language Taiwan engineering phrasing (eliminating AI jargon, archaic wording, and programming terms).
- **Details**: Always consult `references/engineering-report-style.md` before producing engineering reports, code/regulation summaries, or calculation books.

## 6. NotebookLM Manual Semi-Auto Handoff (Compliant Source Packing)
- **Key Capabilities**: Zero-dependency source consolidation (`scripts/pack_notebooklm_sources.py`) that cleans BOM/control chars/excess blank lines, skips sensitive files (`.env*`, keys, `cookies.json`), splits large inputs into volumes, and adds a TOC plus 5 suggested prompts for manual upload to NotebookLM.
- **Compliance Boundary**: Strictly manual upload via the official web UI—never use unofficial reverse-engineered APIs or cookie injection.
- **Details**: See `references/notebooklm-handoff.md`.

---

## Shared Dependencies

Ensure the target project environment has the required Python libraries installed:

```bash
# Office suite
pip install openpyxl python-docx python-pptx

# PDF suite
pip install pypdf pdfplumber reportlab pdf2image pytesseract
```
