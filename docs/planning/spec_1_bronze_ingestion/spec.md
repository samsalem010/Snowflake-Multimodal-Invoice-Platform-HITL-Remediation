# Specification: Ingestion / Landing Zone (Bronze Layer)

## 1. Overview
The Bronze Layer is responsible for capturing raw unstructured documents (PDFs, text files, emails) along with metadata about their ingestion. This represents the raw, immutable source-of-truth entry point.

## 2. Inputs
* Document formats: `.pdf` (structured, edge case, and corrupted) and `.txt` files.
* Sources: Local landing directories (`./landing_zone_pdfs/`, `./landing_zone/`).

## 3. Data Schema (Bronze Table)
Every file ingested is saved with the following database schema in the destination warehouse (Snowflake/Databricks):

| Field Name | Data Type | Description |
| :--- | :--- | :--- |
| `ingestion_id` | VARCHAR/UUID | Unique identifier for the ingestion event. |
| `file_name` | VARCHAR | Original name of the document file. |
| `file_size_bytes` | INTEGER | Size of the file in bytes. |
| `file_extension` | VARCHAR | Extracted file extension (e.g., `.pdf`, `.txt`). |
| `raw_text_content` | VARCHAR / TEXT | Extracted textual content of the file. |
| `ingested_at` | TIMESTAMP | UTC timestamp when the record was written to the Bronze Layer. |

## 4. Extraction Mechanics
* **For Text Files (`.txt`):** Direct file read.
* **For PDF Files (`.pdf`):** Processed via text extraction libraries (like `pdfplumber` or `pypdf`) to extract raw string streams. If a file is corrupted (e.g., fails to open), the `raw_text_content` will capture the raw string bytes read from the file directly.
