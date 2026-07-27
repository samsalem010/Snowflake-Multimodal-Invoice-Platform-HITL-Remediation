# ⚡ Architecture — Snowflake Multimodal Invoice Platform & HITL Remediation

> **End-to-end intelligent document processing pipeline** combining multimodal AI extraction (Groq/Llama), cryptographic deduplication (SHA-256), Pydantic soft-validation, Human-In-The-Loop remediation, and governed Gold analytics via dbt-snowflake.

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [End-to-End Pipeline Diagram](#2-end-to-end-pipeline-diagram)
3. [Project Directory Structure](#3-project-directory-structure)
4. [Component Deep Dives](#4-component-deep-dives)
   - [4.1 Synthetic Data Generation](#41-synthetic-data-generation)
   - [4.2 Ingestion & SHA-256 Deduplication Guard](#42-ingestion--sha-256-deduplication-guard)
   - [4.3 Groq + Llama Extraction Engine](#43-groq--llama-extraction-engine)
   - [4.4 Pydantic Soft Validation & Silver Layer](#44-pydantic-soft-validation--silver-layer)
   - [4.5 Human-In-The-Loop (HITL) Remediation](#45-human-in-the-loop-hitl-remediation)
   - [4.6 Gold Analytics & dbt-snowflake Governance](#46-gold-analytics--dbt-snowflake-governance)
5. [Snowflake Schema Reference](#5-snowflake-schema-reference)
6. [Technology Stack](#6-technology-stack)
7. [Environment Configuration](#7-environment-configuration)

---

## 1. System Overview

This platform ingests invoices in three formats (`.txt`, `.pdf`, `.jpg`), extracts structured business fields using Groq-hosted Llama LLMs via the Instructor library, validates outputs against a strict Pydantic schema, stores all data in Snowflake's medallion architecture (Bronze → Silver → Gold), and provides a Streamlit-based HITL interface for human data stewards to inspect, transform, and override failed records.

### Key Design Principles

| Principle | Implementation |
|:---|:---|
| **Idempotent Ingestion** | SHA-256 content hashing prevents duplicate file processing across re-runs |
| **LLM Credit Protection** | Duplicate check runs *before* any Groq API call, preserving token quotas |
| **Schema-First Extraction** | Instructor enforces `InvoiceSchema` as a Pydantic `response_model` directly on the LLM completion |
| **Graceful Degradation** | If LLM API is unavailable (rate limit, key missing), regex heuristic parser extracts fields |
| **Soft Validation** | Pydantic `ValidationError` is caught — errors are logged, not thrown — keeping the pipeline running |
| **Human Override** | HITL portal lets humans correct fields and set `IS_MANUAL_OVERRIDE = TRUE`, promoting records to Gold |
| **Governed Analytics** | dbt-snowflake materializes Gold tables with `not_null` and `unique` test assertions |

---

## 2. End-to-End Pipeline Diagram

```mermaid
flowchart TB
    subgraph SOURCES["📥 Data Sources"]
        direction LR
        GEN_TXT["generators/generate_data.py<br/>25 × .txt files"]
        GEN_PDF["generators/generate_pdf_data.py<br/>25 × .pdf files"]
        GEN_IMG["generators/generate_image_data.py<br/>25 × .jpg files"]
        LIVE_UP["Streamlit Live File Upload<br/>Drag & Drop PDF/JPG/TXT"]
    end

    subgraph LANDING["📂 Landing Zones"]
        direction LR
        LZ_TXT["landing_zone/<br/>tier1_clean_*.txt<br/>tier2_edge_*.txt<br/>tier3_corrupted_*.txt"]
        LZ_PDF["landing_zone_pdfs/<br/>tier1_clean_*.pdf<br/>tier2_edge_*.pdf<br/>tier3_corrupted_*.pdf"]
        LZ_IMG["landing_zone_images/<br/>tier1_clean_*.jpg<br/>tier2_edge_*.jpg<br/>tier3_corrupted_*.jpg"]
    end

    subgraph DEDUP["🔐 SHA-256 Deduplication Gate"]
        HASH["compute_file_hash(raw_bytes)<br/>hashlib.sha256().hexdigest()"]
        QUERY["SELECT COUNT(*) FROM<br/>BRONZE_RAW_INVOICES<br/>WHERE FILE_HASH = :hash"]
        DECISION{{"count > 0?"}}
        SKIP["⚠️ SKIP: st.warning()<br/>No LLM call, No INSERT"]
    end

    subgraph EXTRACT["🤖 Groq + Llama Extraction Engine"]
        direction TB
        ROUTER{"File Type<br/>Router"}
        TEXT_LLM["llama-3.3-70b-versatile<br/>Text & PDF → JSON"]
        VIS_LLM["llama-3.2-11b-vision-instruct<br/>Image Base64 → JSON"]
        INSTRUCTOR["Instructor Library<br/>mode=Mode.JSON<br/>response_model=InvoiceSchema"]
        HEURISTIC["Regex Heuristic Fallback<br/>Pattern Matching Parser"]
    end

    subgraph VALIDATE["✅ Pydantic Soft Validation"]
        direction TB
        SCHEMA["InvoiceSchema Validators:<br/>• validate_date (3 formats)<br/>• validate_vendor (non-empty)<br/>• validate_total (> $0.00)"]
        CORRUPT["Corruption Detector<br/>Keyword scan for:<br/>CORRUPTED_BYTES, N/A,<br/>Password reset, INVOICE ERROR"]
        SCORE["Validation Scoring<br/>score = max(0, 1.0 - errors × 0.25)"]
    end

    subgraph SNOWFLAKE["❄️ Snowflake Data Warehouse (INVOICE_DB.PUBLIC)"]
        direction TB
        BRONZE["BRONZE_RAW_INVOICES<br/>RAW_ID | FILE_NAME | FILE_TYPE<br/>RAW_PAYLOAD | FILE_HASH | INGESTED_AT"]
        SILVER["SILVER_PARSED_INVOICES<br/>RAW_ID | INVOICE_NUMBER | VENDOR_NAME<br/>TOTAL_AMOUNT | IS_VALIDATED | VALIDATION_SCORE<br/>IS_MANUAL_OVERRIDE | MODEL_USED | LATENCY_SECONDS"]
        FCT["FCT_INVOICES (View)<br/>WHERE IS_VALIDATED = TRUE<br/>OR IS_MANUAL_OVERRIDE = TRUE"]
        DQ["DATA_QUALITY_MART (View)<br/>WHERE IS_VALIDATED = FALSE<br/>AND IS_MANUAL_OVERRIDE = FALSE"]
    end

    subgraph HITL["🧑‍💻 HITL Remediation (Streamlit Tab 3)"]
        direction TB
        INSPECT["Side-by-Side Inspector<br/>Left: Source Document View<br/>Right: Editable Fields + Errors"]
        IMG_TOOLS["Image Tools<br/>Rotate | Crop | Brightness<br/>Contrast | Re-upload"]
        FORM["Remediation Form<br/>Edit fields → Pydantic re-validate<br/>→ UPDATE SET IS_MANUAL_OVERRIDE=TRUE"]
    end

    subgraph DBT["📐 dbt-snowflake Gold Layer"]
        direction TB
        DBT_FCT["gold_fct_invoices.sql<br/>materialized='table'<br/>Validated + Overridden records"]
        DBT_QM["gold_quality_metrics.sql<br/>materialized='table'<br/>AVG score, VALID/FAILED counts by vendor"]
        DBT_TEST["schema.yml Assertions<br/>• RAW_ID: unique, not_null<br/>• INVOICE_NUMBER: not_null<br/>• VENDOR_NAME: not_null"]
    end

    %% Connections
    GEN_TXT --> LZ_TXT
    GEN_PDF --> LZ_PDF
    GEN_IMG --> LZ_IMG
    LIVE_UP --> LZ_PDF & LZ_IMG & LZ_TXT

    LZ_TXT & LZ_PDF & LZ_IMG --> HASH
    HASH --> QUERY
    QUERY --> DECISION
    DECISION -->|"Yes (Duplicate)"| SKIP
    DECISION -->|"No (New File)"| BRONZE

    BRONZE --> ROUTER
    ROUTER -->|".txt / .pdf"| TEXT_LLM
    ROUTER -->|".jpg / .png"| VIS_LLM
    TEXT_LLM --> INSTRUCTOR
    VIS_LLM --> INSTRUCTOR
    INSTRUCTOR -->|"API Error / 429"| HEURISTIC
    INSTRUCTOR --> SCHEMA
    HEURISTIC --> SCHEMA

    SCHEMA --> CORRUPT
    CORRUPT --> SCORE
    SCORE --> SILVER

    SILVER --> FCT
    SILVER --> DQ

    DQ --> INSPECT
    INSPECT --> IMG_TOOLS
    INSPECT --> FORM
    FORM -->|"IS_MANUAL_OVERRIDE = TRUE"| SILVER

    SILVER --> DBT_FCT
    SILVER --> DBT_QM
    DBT_FCT --> DBT_TEST
    DBT_QM --> DBT_TEST

    style SOURCES fill:#E8F5E9,stroke:#388E3C,color:#1B5E20
    style LANDING fill:#FFF3E0,stroke:#F57C00,color:#E65100
    style DEDUP fill:#FCE4EC,stroke:#C62828,color:#B71C1C
    style EXTRACT fill:#E3F2FD,stroke:#1565C0,color:#0D47A1
    style VALIDATE fill:#F3E5F5,stroke:#7B1FA2,color:#4A148C
    style SNOWFLAKE fill:#E0F7FA,stroke:#00838F,color:#004D40
    style HITL fill:#FFF8E1,stroke:#F9A825,color:#F57F17
    style DBT fill:#EFEBE9,stroke:#5D4037,color:#3E2723
```

---

## 3. Project Directory Structure

```
Data/                              ← Project Root
├── app.py                         ← Streamlit UI (single-file monolith, 1055 lines)
├── .env                           ← Snowflake + Groq API credentials
├── ARCHITECTURE.md                ← This document
│
├── generators/                    ← Synthetic test data generators
│   ├── generate_data.py           ← 25 × .txt raw invoice files (3 quality tiers)
│   ├── generate_pdf_data.py       ← 25 × .pdf invoice files via ReportLab
│   └── generate_image_data.py     ← 25 × .jpg receipt images via Pillow
│
├── landing_zone/                  ← Raw text file landing zone
│   ├── tier1_clean_inv_*.txt      ← 15 clean, structured invoices
│   ├── tier2_edge_inv_*.txt       ← 7 edge-case conversational invoices
│   └── tier3_corrupted_inv_*.txt  ← 3 corrupted / non-invoice payloads
│
├── landing_zone_pdfs/             ← PDF file landing zone
│   ├── tier1_clean_inv_*.pdf      ← 15 structured PDF invoices (ReportLab)
│   ├── tier2_edge_inv_*.pdf       ← 7 unstructured paragraph-style PDFs
│   └── tier3_corrupted_inv_*.pdf  ← 3 corrupted PDFs (plain text in .pdf)
│
├── landing_zone_images/           ← Image file landing zone
│   ├── tier1_clean_img_*.jpg      ← 15 clean receipt images (Pillow rendered)
│   ├── tier2_edge_img_*.jpg       ← 7 informal statement images
│   └── tier3_corrupted_img_*.jpg  ← 3 illegible / support ticket images
│
├── pipeline/                      ← Standalone pipeline scripts (CLI-runnable)
│   ├── ingest_bronze.py           ← Bronze ingestion with SHA-256 deduplication
│   ├── extract_silver.py          ← Silver extraction, LLM + Pydantic validation
│   └── build_gold.py              ← Gold view creation (GOLD_CORE_ANALYTICS, GOLD_DATA_QUALITY)
│
├── dbt_project/                   ← dbt-snowflake transformation project
│   ├── dbt_project.yml            ← Project config (name: invoice_analytics)
│   ├── profiles.yml               ← Snowflake connection profile
│   └── models/
│       └── gold/
│           ├── gold_fct_invoices.sql       ← Materialized table: validated invoices
│           ├── gold_quality_metrics.sql    ← Materialized table: vendor quality metrics
│           └── schema.yml                 ← Source definitions + test assertions
│
├── docs/                          ← Documentation assets
└── planning/                      ← Project planning documents
```

---

## 4. Component Deep Dives

### 4.1 Synthetic Data Generation

Three separate generator scripts produce 25 files each across **3 quality tiers**, simulating real-world document quality variance:

| Tier | Count | Description | Generator | Example Filename |
|:---|:---:|:---|:---|:---|
| **Tier 1 — Clean** | 15 | Perfectly structured invoices with all fields clearly labeled | `generate_data.py`, `generate_pdf_data.py`, `generate_image_data.py` | `tier1_clean_inv_01.txt` |
| **Tier 2 — Edge Case** | 7 | Conversational/informal formatting, ambiguous dates (`03/04/2026`), missing field labels | Same generators | `tier2_edge_inv_03.pdf` |
| **Tier 3 — Corrupted** | 3 | Non-invoice documents (support tickets), truncated bodies, `Total: N/A` | Same generators | `tier3_corrupted_img_02.jpg` |

**PDF Generation**: Uses `reportlab.platypus` (`SimpleDocTemplate`, `Table`, `TableStyle`, `Paragraph`) to render visually styled PDFs with headers, line-item tables, and color-coded layouts.

**Image Generation**: Uses `PIL.Image` + `PIL.ImageDraw` to render text onto 700×900 white JPEG canvases, simulating scanned receipt images.

---

### 4.2 Ingestion & SHA-256 Deduplication Guard

**Location**: [`app.py` L73-82](file:///Users/dev/Downloads/Data/app.py#L73-L82) (hash function), [`app.py` L569-584](file:///Users/dev/Downloads/Data/app.py#L569-L584) (duplicate check), [`pipeline/ingest_bronze.py` L17-25](file:///Users/dev/Downloads/Data/pipeline/ingest_bronze.py#L17-L25)

#### Hash Computation

```python
def compute_file_hash(content) -> str:
    if isinstance(content, str):
        content_bytes = content.encode("utf-8")
    elif isinstance(content, bytes):
        content_bytes = content
    else:
        content_bytes = str(content).encode("utf-8")
    return hashlib.sha256(content_bytes).hexdigest()
```

- Accepts `str`, `bytes`, or any serializable type
- Returns a **64-character hex string** (256-bit digest)
- Content-based: identical bytes → identical hash, regardless of filename

#### Pre-Ingestion Decision Gate

```mermaid
flowchart LR
    A["Read File as Raw Bytes"] --> B["SHA-256 Hash"]
    B --> C["SELECT COUNT(*)<br/>WHERE FILE_HASH = :hash"]
    C --> D{{"count > 0?"}}
    D -->|"Yes"| E["st.warning() + continue<br/>Skip LLM + Skip INSERT"]
    D -->|"No"| F["INSERT into BRONZE<br/>with FILE_HASH column"]
    F --> G["Proceed to LLM Extraction"]
```

**Critical Design Decision**: The hash check runs **before** the Groq API call. This means duplicate files consume zero LLM tokens, protecting against the free-tier 100,000 TPD (Tokens Per Day) quota.

---

### 4.3 Groq + Llama Extraction Engine

**Location**: [`app.py` L308-401](file:///Users/dev/Downloads/Data/app.py#L308-L401) (`parse_with_llm_or_heuristic`)

#### Model Routing

| Input Modality | Groq Model | Method |
|:---|:---|:---|
| `.txt` plain text | `llama-3.3-70b-versatile` | Raw text prompt |
| `.pdf` documents | `llama-3.3-70b-versatile` | PyMuPDF (`fitz`) text extraction → text prompt |
| `.jpg` / `.png` images | `llama-3.2-11b-vision-instruct` | Base64 encode → multimodal vision prompt |

#### Instructor Integration

```python
import instructor
from groq import Groq

client = instructor.from_groq(Groq(api_key=llm_key), mode=instructor.Mode.JSON)

resp = client.chat.completions.create(
    model=model,
    response_model=InvoiceSchema,   # Pydantic model enforced at LLM output
    messages=messages
)
return resp.model_dump()
```

The `instructor` library wraps the Groq client and forces the LLM to return structured JSON conforming to the `InvoiceSchema` Pydantic model. This eliminates free-text parsing and reduces hallucination.

#### Heuristic Fallback

When the LLM API is unavailable (HTTP 429 rate limit, missing key, network error), the system falls back to a regex-based pattern matcher:

```python
# Invoice Number
re.search(r"INVOICE:?\s*(INV-[A-Z0-9\-]+)", raw_text, re.IGNORECASE)

# Vendor Name
re.search(r"Vendor Name:?\s*\n?\s*([^\n]+)", raw_text)

# Total Amount
re.search(r"Total Amount Due:?\s*\n?\s*\$([\d\.\,]+)", raw_text)
```

This ensures **zero pipeline crashes** even when external APIs are down.

---

### 4.4 Pydantic Soft Validation & Silver Layer

**Location**: [`app.py` L38-71](file:///Users/dev/Downloads/Data/app.py#L38-L71) (schema), [`app.py` L604-628](file:///Users/dev/Downloads/Data/app.py#L604-L628) (validation loop)

#### InvoiceSchema Definition

```python
class InvoiceSchema(BaseModel):
    invoice_number: str         # Must match INV-* pattern
    vendor_name: str            # Cannot be empty, "N/A", "UNKNOWN", "NONE", "NULL"
    invoice_date: str           # Must parse as YYYY-MM-DD, MM/DD/YYYY, or DD/MM/YYYY
    total_amount: float         # Must be > $0.00
    line_items: List[LineItem]  # Optional structured line items
    notes: Optional[str]       # Optional free-text notes
```

#### Soft Validation Strategy

Unlike traditional pipelines that crash on validation failure, this system **catches** `ValidationError` and records errors without stopping:

```python
try:
    val_obj = InvoiceSchema(**parsed_dict)
    is_validated = True
    score = 1.0
except ValidationError as ve:
    is_validated = False
    for err in ve.errors():
        errors.append(f"Field '{loc}': {err['msg']}")
    score = max(0.0, 1.0 - (len(errors) * 0.25))
```

#### Corruption Detection

Before Pydantic validation, a keyword scan flags documents containing known corruption markers:

```python
is_corrupted = any(term in raw_content for term in [
    "Password reset requested",   # Support ticket, not an invoice
    "CORRUPTED_BYTES",            # Binary corruption markers
    "Total: N/A",                 # Missing financial data
    "INVOICE ERROR",              # Error document type
    "Scan corrupt"                # Image scan failure
]) or "tier3" in fname.lower()
```

Corrupted documents are assigned `IS_VALIDATED = FALSE` and `VALIDATION_SCORE = 0.25` even if Pydantic validation technically passes — preventing bad data from reaching Gold.

---

### 4.5 Human-In-The-Loop (HITL) Remediation

**Location**: [`app.py` L907-1052](file:///Users/dev/Downloads/Data/app.py#L907-L1052) (Tab 3)

#### Side-by-Side Inspector Layout

| Left Column (Source View) | Right Column (Editable Data) |
|:---|:---|
| **Text/PDF**: Raw content rendered in `st.code()` | Validation status badge (✅/❌) |
| **Images**: Full `st.image()` render + transformation tools | Validation score display |
| Source modality label (PDF / Image / Text) | Pydantic error list |
| | Editable form fields (Invoice #, Vendor, Date, Amount) |

#### Image Transformation Tools

For image modality records, operators can enhance scanned receipts before re-extraction:

| Tool | Library | Control |
|:---|:---|:---|
| **Rotate** | `PIL.Image.rotate()` | Slider: -180° to +180° (step 90°) |
| **Brightness** | `PIL.ImageEnhance.Brightness` | Slider: 0.5× to 2.0× |
| **Contrast** | `PIL.ImageEnhance.Contrast` | Slider: 0.5× to 2.0× |
| **Crop** | `streamlit-cropper` (`st_cropper`) | Interactive drag handles |
| **Re-upload** | `st.file_uploader` | Upload replacement image |

#### Manual Override Flow

```mermaid
flowchart LR
    A["Human edits fields<br/>in Remediation Form"] --> B["Pydantic re-validates<br/>InvoiceSchema(**draft)"]
    B -->|"PASS"| C["UPDATE SILVER_PARSED_INVOICES<br/>SET IS_VALIDATED=TRUE<br/>IS_MANUAL_OVERRIDE=TRUE<br/>VALIDATION_SCORE=1.0"]
    B -->|"FAIL"| D["st.error() displays<br/>specific field errors"]
    C --> E["Record promotes<br/>to FCT_INVOICES Gold View"]
```

The override sets `IS_MANUAL_OVERRIDE = TRUE` in Snowflake, which the `FCT_INVOICES` view includes via:
```sql
WHERE IS_VALIDATED = TRUE OR IS_MANUAL_OVERRIDE = TRUE
```

---

### 4.6 Gold Analytics & dbt-snowflake Governance

**Location**: [`dbt_project/`](file:///Users/dev/Downloads/Data/dbt_project)

#### dbt Models

| Model | Type | SQL Logic | Purpose |
|:---|:---|:---|:---|
| [`gold_fct_invoices.sql`](file:///Users/dev/Downloads/Data/dbt_project/models/gold/gold_fct_invoices.sql) | `materialized='table'` | `WHERE IS_VALIDATED = TRUE OR IS_MANUAL_OVERRIDE = TRUE` | Business spend analytics — only trusted records |
| [`gold_quality_metrics.sql`](file:///Users/dev/Downloads/Data/dbt_project/models/gold/gold_quality_metrics.sql) | `materialized='table'` | `GROUP BY VENDOR_NAME` with `AVG(VALIDATION_SCORE)`, `SUM(CASE WHEN ...)` | Observability — vendor quality, pass/fail ratios |

#### dbt Test Assertions ([`schema.yml`](file:///Users/dev/Downloads/Data/dbt_project/models/gold/schema.yml))

| Model | Column | Tests |
|:---|:---|:---|
| `gold_fct_invoices` | `RAW_ID` | `unique`, `not_null` |
| `gold_fct_invoices` | `INVOICE_NUMBER` | `not_null` |
| `gold_quality_metrics` | `VENDOR_NAME` | `not_null` |

#### Streamlit In-App Views (Non-dbt)

In addition to dbt-materialized tables, `app.py` creates two live Snowflake views on startup:

```sql
-- FCT_INVOICES: Trusted records for dashboard KPIs
CREATE OR REPLACE VIEW FCT_INVOICES AS
SELECT RAW_ID, FILE_NAME, INVOICE_NUMBER, VENDOR_NAME, INVOICE_DATE,
       TOTAL_AMOUNT, IS_MANUAL_OVERRIDE, PROCESSED_AT
FROM SILVER_PARSED_INVOICES
WHERE IS_VALIDATED = TRUE OR IS_MANUAL_OVERRIDE = TRUE;

-- DATA_QUALITY_MART: Quarantined records for HITL remediation
CREATE OR REPLACE VIEW DATA_QUALITY_MART AS
SELECT RAW_ID, FILE_NAME, INVOICE_NUMBER, VENDOR_NAME,
       VALIDATION_SCORE, VALIDATION_ERRORS, IS_MANUAL_OVERRIDE, PROCESSED_AT
FROM SILVER_PARSED_INVOICES
WHERE IS_VALIDATED = FALSE AND (IS_MANUAL_OVERRIDE IS NULL OR IS_MANUAL_OVERRIDE = FALSE);
```

---

## 5. Snowflake Schema Reference

### BRONZE_RAW_INVOICES

| Column | Type | Description |
|:---|:---|:---|
| `RAW_ID` | `VARCHAR` (PK) | UUID v4 primary key |
| `FILE_NAME` | `VARCHAR` | Original filename (e.g., `tier1_clean_inv_01.pdf`) |
| `FILE_TYPE` | `VARCHAR` | Modality: `PDF`, `TEXT`, or `IMAGE` |
| `RAW_PAYLOAD` | `VARCHAR` | Raw extracted text or Base64-encoded image string |
| `FILE_HASH` | `VARCHAR(64)` | SHA-256 hex digest for deduplication |
| `INGESTED_AT` | `TIMESTAMP_NTZ` | UTC ingestion timestamp |

### SILVER_PARSED_INVOICES

| Column | Type | Description |
|:---|:---|:---|
| `RAW_ID` | `VARCHAR` (PK) | Foreign key to Bronze |
| `FILE_NAME` | `VARCHAR` | Original filename |
| `INVOICE_NUMBER` | `VARCHAR` | Extracted invoice ID (e.g., `INV-1234`) |
| `VENDOR_NAME` | `VARCHAR` | Extracted vendor name |
| `INVOICE_DATE` | `VARCHAR` | Normalized date (YYYY-MM-DD) |
| `TOTAL_AMOUNT` | `FLOAT` | Extracted monetary value |
| `LINE_ITEMS` | `VARCHAR` | JSON array of line items |
| `NOTES` | `VARCHAR` | Free-text notes |
| `IS_VALIDATED` | `BOOLEAN` | Pydantic validation pass/fail |
| `VALIDATION_SCORE` | `FLOAT` | 0.0–1.0 quality score |
| `VALIDATION_ERRORS` | `VARCHAR` | JSON array of error descriptions |
| `IS_MANUAL_OVERRIDE` | `BOOLEAN` | TRUE if human-corrected via HITL |
| `RAW_LLM_JSON` | `VARCHAR` | Complete LLM response payload |
| `MODEL_USED` | `VARCHAR` | Groq model name used for extraction |
| `LATENCY_SECONDS` | `FLOAT` | LLM API call latency |
| `PROCESSED_AT` | `TIMESTAMP_NTZ` | UTC processing timestamp |

---

## 6. Technology Stack

| Layer | Technology | Role |
|:---|:---|:---|
| **UI Framework** | Streamlit | Interactive dashboard, file upload, HITL forms |
| **Data Warehouse** | Snowflake (`INVOICE_DB.PUBLIC`) | Bronze/Silver tables, Gold views |
| **LLM Provider** | Groq Cloud API | Hosted Llama model inference |
| **Text Model** | `llama-3.3-70b-versatile` | Text & PDF structured extraction |
| **Vision Model** | `llama-3.2-11b-vision-instruct` | Image-to-JSON multimodal extraction |
| **Schema Enforcement** | Instructor (`instructor.Mode.JSON`) | Forces LLM output to match Pydantic model |
| **Validation** | Pydantic v2 | Soft field validation with error capture |
| **PDF Extraction** | PyMuPDF (`fitz`) | Text extraction from PDF documents |
| **PDF Generation** | ReportLab | Synthetic PDF test data with tables & styles |
| **Image Processing** | Pillow (PIL) | Image generation, rotation, brightness, contrast |
| **Image Cropping** | `streamlit-cropper` | Interactive crop region selection |
| **Charting** | Plotly Express | Vendor spend bar charts, validation histograms |
| **Data Transform** | dbt-snowflake | Gold table materialization & test assertions |
| **Hashing** | `hashlib` (SHA-256) | Content-based file deduplication |
| **Fallback DB** | DuckDB | Local development without Snowflake |
| **Config** | `python-dotenv` | `.env` file credential loading |

---

## 7. Environment Configuration

All secrets are loaded from `.env` at the project root via `python-dotenv`:

```env
# Snowflake Connection
SNOWFLAKE_ACCOUNT=<account-identifier>
SNOWFLAKE_USER=<username>
SNOWFLAKE_PASSWORD=<password>
SNOWFLAKE_DATABASE=INVOICE_DB
SNOWFLAKE_SCHEMA=PUBLIC
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
USE_SNOWFLAKE=true

# Groq LLM API
GROQ_API_KEY=gsk_<your-groq-api-key>

# Model Configuration (Optional Overrides)
LLM_MODEL=llama-3.3-70b-versatile
LLM_VISION_MODEL=llama-3.2-11b-vision-instruct
```

### Running the Platform

```bash
# 1. Generate synthetic test data (one-time)
python generators/generate_data.py
python generators/generate_pdf_data.py
python generators/generate_image_data.py

# 2. Launch Streamlit app
streamlit run app.py

# 3. Run dbt transformations (optional)
cd dbt_project && dbt run && dbt test
```
