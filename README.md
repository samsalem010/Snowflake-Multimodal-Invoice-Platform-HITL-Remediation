# ⚡ Snowflake Multimodal Invoice Platform & HITL Remediation

A production-grade intelligent document processing pipeline built on **Snowflake**, **Groq (Llama)**, **Streamlit**, and **dbt-snowflake**.

---

## 📁 Repository Organization

```
Data/
├── .env                              # Credentials (Snowflake + Groq)
├── README.md                         # Project overview & quickstart
│
├── frontend/                         # 🖥️ User Interface Layer
│   └── app.py                        # Streamlit Multimodal Platform & HITL Portal
│
├── backend/                          # ⚙️ Data Pipeline & Analytics Engines
│   ├── pipeline/                     # Standalone CLI ETL pipeline
│   │   ├── ingest_bronze.py          # Bronze raw landing + SHA-256 deduplication
│   │   ├── extract_silver.py         # Silver LLM extraction + Pydantic validation
│   │   └── build_gold.py             # Gold view materialization
│   ├── generators/                   # Synthetic data generation scripts
│   │   ├── generate_data.py          # Plain text synthetic invoices (.txt)
│   │   ├── generate_pdf_data.py      # Styled PDF invoices via ReportLab (.pdf)
│   │   └── generate_image_data.py    # Scanned image receipts via Pillow (.jpg)
│   └── dbt_project/                  # dbt-snowflake transformations & assertions
│       ├── dbt_project.yml
│       ├── profiles.yml
│       └── models/gold/              # Gold models (fct_invoices, quality_metrics)
│
├── data/                             # 📂 Landing Zone Storage
│   ├── landing_zone/                 # 25 × .txt synthetic files (Tiers 1–3)
│   ├── landing_zone_pdfs/            # 25 × .pdf synthetic files (Tiers 1–3)
│   └── landing_zone_images/          # 25 × .jpg synthetic files (Tiers 1–3)
│
└── docs/                             # 📄 Architecture & Documentation
    ├── ARCHITECTURE.md               # Complete architectural overview & diagrams
    ├── tier_differentiation.md       # Quality tier specs (.txt)
    ├── pdf_tier_differentiation.md   # Quality tier specs (.pdf)
    ├── image_tier_differentiation.md # Quality tier specs (.jpg)
    └── planning/                     # Spec design documents
```

---

## 🚀 Quickstart Guide

### 1. Launch Streamlit Application
```bash
streamlit run frontend/app.py
```

### 2. Regenerate Synthetic Datasets (Optional)
```bash
python backend/generators/generate_data.py
python backend/generators/generate_pdf_data.py
python backend/generators/generate_image_data.py
```

### 3. Run Pipeline via CLI (Optional)
```bash
python backend/pipeline/ingest_bronze.py
python backend/pipeline/extract_silver.py
python backend/pipeline/build_gold.py
```

### 4. Execute dbt Models & Quality Tests
```bash
cd backend/dbt_project
dbt run
dbt test
```

---

## 📄 Documentation

For full architectural diagrams, component details, Pydantic validation rules, and Draw.io visual maps, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
