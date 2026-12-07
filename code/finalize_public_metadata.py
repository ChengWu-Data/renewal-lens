#!/usr/bin/env python3
"""Apply consistent public-author metadata to generated Office and PDF outputs."""
from pathlib import Path
from pptx import Presentation
from docx import Document
import openpyxl
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
AUTHOR = "Thea Wu"

pptx = ROOT / "outputs" / "decision_review" / "Pricing_Gap_Decision_Review.pptx"
pdf = ROOT / "outputs" / "decision_review" / "Pricing_Gap_Decision_Review.pdf"
xlsx = ROOT / "outputs" / "decision_review" / "Subscription_Pricing_Review.xlsx"
docx = ROOT / "outputs" / "asof_2026-11-10" / "Case_Reviews_one_page_each.docx"

prs = Presentation(str(pptx))
prs.core_properties.title = "RenewalLens — Subscription Pricing Review Decision Brief"
prs.core_properties.subject = "Synthetic subscription billing analysis as of 2026-11-10"
prs.core_properties.author = AUTHOR
prs.core_properties.last_modified_by = AUTHOR
prs.core_properties.keywords = "RenewalLens, subscription analytics, pricing review, synthetic data, Python"
prs.core_properties.comments = "Public portfolio version. All data are synthetic."
prs.save(str(pptx))

doc = Document(str(docx))
doc.core_properties.author = AUTHOR
doc.core_properties.last_modified_by = AUTHOR
doc.core_properties.title = "Synthetic Subscription Pricing Case Reviews"
doc.core_properties.subject = "Illustrative account-level review cases using synthetic data"
doc.save(str(docx))

book = openpyxl.load_workbook(xlsx)
book.properties.creator = AUTHOR
book.properties.lastModifiedBy = AUTHOR
book.properties.title = "RenewalLens — Subscription Pricing Review"
book.properties.subject = "Synthetic subscription billing review workbook"
book.save(xlsx)

reader = PdfReader(str(pdf))
writer = PdfWriter()
for page in reader.pages:
    writer.add_page(page)
writer.add_metadata({
    "/Title": "RenewalLens — Subscription Pricing Review Decision Brief",
    "/Author": AUTHOR,
    "/Subject": "Synthetic subscription billing analysis as of 2026-11-10",
    "/Keywords": "RenewalLens, subscription analytics, synthetic data",
})
tmp = pdf.with_suffix(".tmp.pdf")
with tmp.open("wb") as handle:
    writer.write(handle)
tmp.replace(pdf)

print("Public document metadata updated.")
