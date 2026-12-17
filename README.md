# Branch 1 (`feature/pdf-fpo-extraction`): Multi-Region FPO Directory & Privacy-Safe Pipeline
This branch isolates the **Multi-Region FPO & Cooperative Directory** ingestion, cleaning, and privacy-sanitization pipeline from the `main` lead-scoring baseline and `feature/financial-datastack`.

## Privacy & Data Governance Design
To protect farmer and FPO leadership privacy on GitHub, this branch separates outputs into two tiers:
- **Private Local Outputs (`data/raw/` & `data/processed/`, ignored by `.gitignore`):** Full contact details, extracted 10-digit phone numbers, emails, street addresses, and leadership/authority names (CEOs, Directors, Chairmen) remain strictly on the analyst's local machine in `fpo_directory_enriched.csv` and `fpo_directory.db`.
- **Public GitHub Dataset (`data/public/fpo_directory_sanitized.csv`):** Strips all personal names, leadership titles/names, phone numbers, emails, and street-level addresses while preserving analytical completeness flags (`has_direct_phone`, `has_direct_email`, `has_leadership_poc`, `is_crop_complete`).

## Branch Folder Layout
```text
pan-india-agri-marketplace-lead-scoring/ (branch: feature/pdf-fpo-extraction)
├── .gitignore                                 # Blocks raw PDFs/CSVs and private PII outputs
├── README.md                                  # Branch 1 documentation
├── data/
│   └── public/
│       └── fpo_directory_sanitized.csv        # Public, PII-free Pan-India FPO directory (4,031 rows)
├── src/
│   ├── extract_sfac_pdfs.py                   # Multi-schema pdfplumber extractor for SFAC/CBBO PDFs
│   └── build_fpo_contact_directory_v2.py      # Standardization, regex contact parsing & PII sanitization
└── sql/
    ├── 01_fpo_directory_queries.sql           # Private local SQLite queries (with phone/email/CBBO POC)
    └── 01_fpo_public_queries.sql              # Public SQLite queries for fpo_directory_sanitized.csv
```

## Public Dataset Schema (`data/public/fpo_directory_sanitized.csv`)
`sl_no`, `region_zone`, `state`, `district`, `resource_institution`, `fpo_name`, `major_crops`, `has_direct_phone`, `has_direct_email`, `has_leadership_poc`, `is_crop_complete`

- **Regional Zones:** Maps all Indian states and UTs into `EAST_NE`, `WEST_CENTRAL`, `NORTH_HIMALAYAN`, and `SOUTH_ISLANDS`.
- **Null Preservation:** Missing `major_crops` values remain empty rather than being imputed.

## How to Run Locally (or in Google Colab)
1. Place `multi_region_fpo_cooperative_directory-v2.csv` in `data/raw/` (or run `python src/extract_sfac_pdfs.py` on raw SFAC PDFs).
2. Run the cleaning and sanitization pipeline:
```bash
pip install pandas numpy
python src/build_fpo_contact_directory_v2.py
```
3. Run public analytical queries against `fpo_directory_sanitized.csv` using SQLite or `sql/01_fpo_public_queries.sql`.

---

## 👤 Author & Contact
* **Author:** Somnath Banerjee
* **Role:** Aspiring Agri-Business Analyst & Sustainable Agri-Suppluchain Specialist
* **LinkedIn:** linkedin.com/in/somnath-banerjee-621720239
* **GitHub:** https://github.com/banerjeesomnath1154-dotcom
* **Gmail:** banerjeesomnath1154@gmail.com
