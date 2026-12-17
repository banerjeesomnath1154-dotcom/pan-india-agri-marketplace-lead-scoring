"""
Branch 1 (feature/pdf-fpo-extraction) - Step 1: Multi-Schema PDF Extractor
Extracts tabular data from the 4 uploaded government FPO & CBBO PDFs using pdfplumber.

Supported PDFs:
1. State wise list of registered FPOs details under Central Sector Scheme for Formation and Promotion of 10,000 FPOs by SFAC as on 24-02-2025.pdf
2. State-wise-list-of-FPOs-registered-under-2-and-3-year-programme.pdf
3. Statewise-list-of-FPOs-registered-under-3-year-programme.pdf
4. Statewise-List-of-CBBOs-Empanelled-28-03-22-Andhra-Pradesh.pdf
"""

from pathlib import Path
import re
import pdfplumber
import pandas as pd

RAW_PDF_DIR = Path("data/raw/fpo_pdfs")
STAGING_DIR = Path("data/staging")
STAGING_DIR.mkdir(parents=True, exist_ok=True)


def clean_cell(val) -> str:
    if val is None:
        return ""
    return re.sub(r"\s+", " ", str(val)).strip()


def is_header_row(row: list[str], markers: tuple[str, ...]) -> bool:
    joined = " ".join(row).lower()
    return any(m in joined for m in markers)


def extract_pdf_tables(pdf_path: Path, header_markers: tuple[str, ...]) -> list[list[str]]:
    """Extracts all table rows from a PDF, skipping repeated page headers and stitching wrapped rows."""
    stitched_rows: list[list[str]] = []

    with pdfplumber.open(pdf_path) as pdf:
        total_pages = len(pdf.pages)
        print(f"Reading {pdf_path.name} ({total_pages} pages)...")

        for page_idx, page in enumerate(pdf.pages, start=1):
            tables = page.extract_tables() or []
            for table in tables:
                for raw_row in table:
                    row = [clean_cell(c) for c in raw_row]
                    if not any(row):
                        continue
                    if is_header_row(row, header_markers):
                        continue

                    # If first column (S. No.) is empty and we have a previous row, stitch wrapped text
                    first_col = row[0] if row else ""
                    if first_col == "" and stitched_rows:
                        prev = stitched_rows[-1]
                        for i in range(min(len(prev), len(row))):
                            if row[i]:
                                prev[i] = f"{prev[i]} {row[i]}".strip()
                    else:
                        stitched_rows.append(row)

            if page_idx % 20 == 0 or page_idx == total_pages:
                print(f"  Processed {page_idx}/{total_pages} pages")

    return stitched_rows


def extract_css_10k_fpos(pdf_path: Path) -> pd.DataFrame:
    markers = ("s. no", "s.no", "name of cbbo", "date of incorporation", "central sector scheme")
    rows = extract_pdf_tables(pdf_path, markers)
    cols = [
        "s_no", "state", "district", "block", "cbbo_name",
        "fpo_name", "registration_details", "date_of_incorporation"
    ]
    normalized = [r[:len(cols)] + [""] * max(0, len(cols) - len(r)) for r in rows]
    df = pd.DataFrame(normalized, columns=cols)
    df["source_file"] = "css_10000_fpos"
    return df


def extract_programme_fpos(pdf_path: Path, source_tag: str) -> pd.DataFrame:
    markers = ("s. no", "s.no", "name of resource institution", "major crops", "statewise list")
    rows = extract_pdf_tables(pdf_path, markers)
    cols = [
        "s_no", "state", "district", "programme", "resource_institution",
        "fpo_name", "legal_form", "registration_no", "date_of_registration",
        "fpo_address", "contact", "major_crops"
    ]
    normalized = [r[:len(cols)] + [""] * max(0, len(cols) - len(r)) for r in rows]
    df = pd.DataFrame(normalized, columns=cols)
    df["source_file"] = source_tag
    return df


def extract_cbbo_directory(pdf_path: Path) -> pd.DataFrame:
    markers = ("s.n o", "s.no", "name of agency", "correspondence address", "empaneled")
    rows = extract_pdf_tables(pdf_path, markers)
    cols = [
        "s_no", "agency_name", "correspondence_address",
        "contact_person", "contact_no", "email_id"
    ]
    normalized = [r[:len(cols)] + [""] * max(0, len(cols) - len(r)) for r in rows]
    df = pd.DataFrame(normalized, columns=cols)
    return df


def main():
    if not RAW_PDF_DIR.exists():
        print(f"Create {RAW_PDF_DIR} and place your government PDFs there before running.")
        return

    pdf_map = {
        "10,000": ("staging_css_10000_fpos.csv", extract_css_10k_fpos),
        "2-and-3-year": ("staging_fpos_2_and_3_year.csv", lambda p: extract_programme_fpos(p, "2_and_3_year_programme")),
        "under-3-year": ("staging_fpos_3_year.csv", lambda p: extract_programme_fpos(p, "3_year_programme")),
        "cbbo": ("staging_cbbo_ap.csv", extract_cbbo_directory),
    }

    for pdf_file in sorted(RAW_PDF_DIR.glob("*.pdf")):
        fname_lower = pdf_file.name.lower()
        for key, (out_name, parser_fn) in pdf_map.items():
            if key in fname_lower:
                df = parser_fn(pdf_file)
                out_path = STAGING_DIR / out_name
                df.to_csv(out_path, index=False, encoding="utf-8-sig")
                print(f"Saved {len(df)} rows -> {out_path}\n")
                break


if __name__ == "__main__":
    main()
