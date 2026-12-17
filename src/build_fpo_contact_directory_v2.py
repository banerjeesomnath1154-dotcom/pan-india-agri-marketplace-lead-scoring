"""
Branch 1 (feature/pdf-fpo-extraction) - Clean, Deduplicate, Enrich & Sanitize FPO Directory
Supports TWO input modes:
  1. Direct CSV mode (Recommended if you already have it):
     data/raw/multi_region_fpo_cooperative_directory-v2.csv
  2. PDF Staging mode (from extract_sfac_pdfs.py):
     data/staging/staging_css_10000_fpos.csv + staging_fpos_2_and_3_year.csv

Privacy & PII Protection:
- Private outputs (with phone numbers, emails, CEO/Director names, and addresses)
  are saved ONLY to data/processed/ (which is ignored by .gitignore).
- Public GitHub-safe output (with all PII, phone numbers, emails, addresses, and
  CEO/Director/Chairman names stripped) is saved to data/public/fpo_directory_sanitized.csv.
"""

from pathlib import Path
import re
import sqlite3
import numpy as np
import pandas as pd

RAW_V2_CSV = Path("data/raw/multi_region_fpo_cooperative_directory-v2.csv")
STAGING_DIR = Path("data/staging")
PROCESSED_DIR = Path("data/processed")
PUBLIC_DIR = Path("data/public")

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
PUBLIC_DIR.mkdir(parents=True, exist_ok=True)

STATE_MAP = {
    "Chattisgarh": "Chhattisgarh",
    "Telanagana": "Telangana",
    "Jammu": "Jammu & Kashmir",
    "Srinagar": "Jammu & Kashmir",
}

REGION_MAP = {
    "West Bengal": "EAST_NE", "Bihar": "EAST_NE", "Odisha": "EAST_NE",
    "Jharkhand": "EAST_NE", "Assam": "EAST_NE", "Tripura": "EAST_NE",
    "Meghalaya": "EAST_NE", "Arunachal Pradesh": "EAST_NE", "Manipur": "EAST_NE",
    "Mizoram": "EAST_NE", "Nagaland": "EAST_NE", "Sikkim": "EAST_NE",
    "Maharashtra": "WEST_CENTRAL", "Gujarat": "WEST_CENTRAL",
    "Madhya Pradesh": "WEST_CENTRAL", "Chhattisgarh": "WEST_CENTRAL", "Goa": "WEST_CENTRAL",
    "Uttar Pradesh": "NORTH_HIMALAYAN", "Rajasthan": "NORTH_HIMALAYAN",
    "Haryana": "NORTH_HIMALAYAN", "Punjab": "NORTH_HIMALAYAN",
    "Uttarakhand": "NORTH_HIMALAYAN", "Himachal Pradesh": "NORTH_HIMALAYAN",
    "Jammu & Kashmir": "NORTH_HIMALAYAN", "Ladakh": "NORTH_HIMALAYAN",
    "Delhi": "NORTH_HIMALAYAN", "Chandigarh": "NORTH_HIMALAYAN",
    "Karnataka": "SOUTH_ISLANDS", "Tamil Nadu": "SOUTH_ISLANDS",
    "Andhra Pradesh": "SOUTH_ISLANDS", "Telangana": "SOUTH_ISLANDS",
    "Kerala": "SOUTH_ISLANDS", "Puducherry": "SOUTH_ISLANDS",
}


def clean_text(val):
    if pd.isna(val):
        return np.nan
    s = re.sub(r"\s+", " ", str(val)).strip()
    if not s or s.lower() in {"nan", "none", "na", "not available"}:
        return np.nan
    return s


def clean_state(val):
    s = clean_text(val)
    if pd.isna(s):
        return np.nan
    return STATE_MAP.get(s, s)


def extract_phones(text) -> str | float:
    if pd.isna(text):
        return np.nan
    matches = re.findall(r"(?:\+?91[\-\s]?|0)?([6-9]\d{9})\b", str(text))
    unique = list(dict.fromkeys(matches))
    return ", ".join(unique) if unique else np.nan


def extract_emails(text) -> str | float:
    if pd.isna(text):
        return np.nan
    matches = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", str(text))
    unique = list(dict.fromkeys(m.lower() for m in matches))
    return ", ".join(unique) if unique else np.nan


def normalize_key(text) -> str:
    if pd.isna(text):
        return ""
    return re.sub(r"\s+", " ", str(text)).strip().lower()


def build_public_sanitized_view(df_enriched: pd.DataFrame, out_path: Path) -> pd.DataFrame:
    """
    Strips all personal names, authority roles/names (CEO, Director, Chairman, President, MD),
    phone numbers, emails, and street-level addresses for safe public GitHub publishing.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)
    public_df = pd.DataFrame({
        "sl_no": df_enriched["sl no"],
        "region_zone": df_enriched["region_zone"],
        "state": df_enriched["state"],
        "district": df_enriched["district"],
        "resource_institution": df_enriched["resource_institution"],
        "fpo_name": df_enriched["fpo_name"],
        "major_crops": df_enriched["major_crops"],
        "has_direct_phone": df_enriched["phone_clean"].notna(),
        "has_direct_email": df_enriched["email_clean"].notna(),
        "has_leadership_poc": df_enriched["contact"].astype(str).str.contains(
            r"\b(?:ceo|chief executive|director|chairman|president|secretary|md)\b",
            case=False,
            regex=True,
            na=False,
        ),
        "is_crop_complete": df_enriched["is_crop_complete"],
    })
    public_df.to_csv(out_path, index=False, na_rep="")
    return public_df


def process_core_directory(core_df: pd.DataFrame, cbbo_csv: Path | None = None) -> pd.DataFrame:
    core_out = PROCESSED_DIR / "multi_region_fpo_cooperative_directory.csv"
    core_df.to_csv(core_out, index=False, na_rep="")

    enriched = core_df.copy()
    enriched["region_zone"] = enriched["state"].map(REGION_MAP).fillna("UNMAPPED")
    enriched["phone_clean"] = enriched["contact"].apply(extract_phones)
    enriched["email_clean"] = enriched["contact"].apply(extract_emails)
    enriched["is_contact_complete"] = enriched["phone_clean"].notna() | enriched["email_clean"].notna()
    enriched["is_crop_complete"] = enriched["major_crops"].notna()

    if cbbo_csv and cbbo_csv.exists():
        df_cbbo = pd.read_csv(cbbo_csv, dtype=str)
        df_cbbo["_ri_key"] = df_cbbo["agency_name"].apply(normalize_key)
        df_cbbo_clean = df_cbbo[["_ri_key", "contact_person", "contact_no", "email_id"]].rename(
            columns={
                "contact_person": "cbbo_contact_person",
                "contact_no": "cbbo_phone",
                "email_id": "cbbo_email",
            }
        ).drop_duplicates(subset=["_ri_key"])

        enriched["_ri_key"] = enriched["resource_institution"].apply(normalize_key)
        enriched = enriched.merge(df_cbbo_clean, on="_ri_key", how="left").drop(columns=["_ri_key"])
        with sqlite3.connect(PROCESSED_DIR / "fpo_directory.db") as conn:
            df_cbbo.drop(columns=["_ri_key"]).to_sql("cbbo_directory", conn, if_exists="replace", index=False)

    # Private local outputs (gitignored)
    enriched.to_csv(PROCESSED_DIR / "fpo_directory_enriched.csv", index=False, na_rep="")
    east_ne = enriched[enriched["region_zone"] == "EAST_NE"].copy()
    east_ne.to_csv(PROCESSED_DIR / "fpo_directory_east_ne.csv", index=False, na_rep="")

    needs_enrichment = enriched[~enriched["is_contact_complete"] | ~enriched["is_crop_complete"]].copy()
    needs_enrichment.to_csv(PROCESSED_DIR / "fpo_needs_enrichment_queue.csv", index=False, na_rep="")

    with sqlite3.connect(PROCESSED_DIR / "fpo_directory.db") as conn:
        enriched.to_sql("fpo_directory", conn, if_exists="replace", index=False)

    # Public GitHub-safe sanitized output (zero PII, zero names/roles, zero phones/emails)
    public_out = PUBLIC_DIR / "fpo_directory_sanitized.csv"
    build_public_sanitized_view(enriched, public_out)

    print(f"Private enriched directory saved: {len(enriched)} rows -> {PROCESSED_DIR / 'fpo_directory_enriched.csv'}")
    print(f"Private East & NE slice saved: {len(east_ne)} rows")
    print(f"Private enrichment queue saved: {len(needs_enrichment)} rows")
    print(f"Public sanitized directory (GitHub-safe) saved: {len(enriched)} rows -> {public_out}")
    return enriched


def load_from_v2_csv(v2_csv: Path) -> pd.DataFrame:
    df = pd.read_csv(v2_csv, dtype=str)
    df.columns = [c.strip().lower() for c in df.columns]
    expected = ["sl no", "state", "district", "resource_institution", "fpo_name", "fpo_address", "contact", "major_crops"]
    for col in expected:
        if col not in df.columns:
            df[col] = np.nan
    df = df[expected].copy()
    df["state"] = df["state"].apply(clean_state)
    for col in ["district", "resource_institution", "fpo_name", "fpo_address", "contact", "major_crops"]:
        df[col] = df[col].apply(clean_text)
    df["sl no"] = range(1, len(df) + 1)
    return df


def build_from_staging(
    css_csv: Path,
    prog_2_3_csv: Path | None = None,
    prog_2_3_xlsx: Path | None = None,
) -> pd.DataFrame:
    df_css = pd.read_csv(css_csv, dtype=str)
    fixes_css = {
        "252": ("Arunachal Pradesh", "Lower Subansiri", "Patanjali Foods Limited", "Honghari Kisan Pragti Producer Company Limited"),
        "253": ("Arunachal Pradesh", "Lower Subansiri", "Patanjali Foods Limited", "Pistana Kisan Vikas Farmer Producer Company Limited"),
        "254": ("Arunachal Pradesh", "Lower Subansiri", "Patanjali Foods Limited", "Ziro Kisan Vikas Producer Company Limited"),
        "255": ("Arunachal Pradesh", "Lower Subansiri", "Patanjali Foods Limited", "Pitapool Farmers Producer Company Limited"),
    }
    if "s_no" in df_css.columns:
        for sno, (st, dist, cbbo, fpo) in fixes_css.items():
            mask = df_css["s_no"].astype(str).str.strip() == sno
            if mask.any():
                df_css.loc[mask, ["state", "district", "cbbo_name", "fpo_name"]] = [st, dist, cbbo, fpo]

    part_css = pd.DataFrame({
        "state": df_css["state"].apply(clean_state),
        "district": df_css["district"].apply(clean_text),
        "resource_institution": df_css.get("cbbo_name", df_css.get("resource_institution")).apply(clean_text),
        "fpo_name": df_css["fpo_name"].apply(clean_text),
        "fpo_address": np.nan,
        "contact": np.nan,
        "major_crops": np.nan,
    })
    parts = [part_css]

    if prog_2_3_xlsx and prog_2_3_xlsx.exists():
        raw_xlsx = pd.read_excel(prog_2_3_xlsx, sheet_name=0)
        headers = raw_xlsx.iloc[0].tolist()
        df_prog = raw_xlsx.iloc[1:].copy()
        df_prog.columns = [str(h).replace("\n", " ").strip() for h in headers]
        parts.append(pd.DataFrame({
            "state": df_prog["State Name"].apply(clean_state),
            "district": df_prog["District"].apply(clean_text),
            "resource_institution": df_prog["Name of Resource Institution"].apply(clean_text),
            "fpo_name": df_prog["FPO Name"].apply(clean_text),
            "fpo_address": df_prog["FPO Address"].apply(clean_text),
            "contact": df_prog["Contact"].apply(clean_text),
            "major_crops": df_prog["Major Crops"].apply(clean_text),
        }))
    elif prog_2_3_csv and prog_2_3_csv.exists():
        df_prog = pd.read_csv(prog_2_3_csv, dtype=str)
        parts.append(pd.DataFrame({
            "state": df_prog["state"].apply(clean_state),
            "district": df_prog["district"].apply(clean_text),
            "resource_institution": df_prog["resource_institution"].apply(clean_text),
            "fpo_name": df_prog["fpo_name"].apply(clean_text),
            "fpo_address": df_prog["fpo_address"].apply(clean_text),
            "contact": df_prog["contact"].apply(clean_text),
            "major_crops": df_prog["major_crops"].apply(clean_text),
        }))

    combined = pd.concat(parts, ignore_index=True)
    cols_for_score = ["state", "district", "resource_institution", "fpo_name", "fpo_address", "contact", "major_crops"]
    combined["_norm_fpo"] = combined["fpo_name"].apply(normalize_key)
    combined["_score"] = combined[cols_for_score].notna().sum(axis=1)

    non_empty = (
        combined[combined["_norm_fpo"] != ""]
        .sort_values(by="_score", ascending=False)
        .drop_duplicates(subset=["_norm_fpo"], keep="first")
    )
    empty = combined[combined["_norm_fpo"] == ""]
    core_df = pd.concat([non_empty, empty], ignore_index=True).drop(columns=["_norm_fpo", "_score"]).reset_index(drop=True)
    core_df.insert(0, "sl no", range(1, len(core_df) + 1))
    return core_df


if __name__ == "__main__":
    cbbo_path = STAGING_DIR / "staging_cbbo_ap.csv"
    if RAW_V2_CSV.exists():
        print(f"Using direct V2 CSV: {RAW_V2_CSV}")
        core_df = load_from_v2_csv(RAW_V2_CSV)
        process_core_directory(core_df, cbbo_path)
    elif (STAGING_DIR / "staging_css_10000_fpos.csv").exists():
        core_df = build_from_staging(
            STAGING_DIR / "staging_css_10000_fpos.csv",
            STAGING_DIR / "staging_fpos_2_and_3_year.csv",
            Path("data/raw/fpo_pdfs/State-wise-list-of-FPOs-registered-under-2-and-3-year-programme.xlsx"),
        )
        process_core_directory(core_df, cbbo_path)
    else:
        print(
            f"Place {RAW_V2_CSV} in data/raw/ OR run extract_sfac_pdfs.py first."
        )
