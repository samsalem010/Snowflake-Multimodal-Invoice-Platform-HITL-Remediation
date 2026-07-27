# Specification: Executive BI Dashboard & Human-in-the-Loop Remediation (Spec 4)

## 1. Overview
This specification defines the downstream presentation and remediation layer. It provides executive financial analytics from the Gold Core table, pipeline quality metrics from the Gold Quality view, and a Human-in-the-Loop remediation portal to manually correct and re-validate flagged records.

## 2. Architecture & Components
* **Framework:** Streamlit (`app.py`).
* **Charts:** Plotly Express.
* **Backend Data Sources:**
  * `INVOICE_DB.PUBLIC.GOLD_CORE_ANALYTICS` (where `is_validated = TRUE`).
  * `INVOICE_DB.PUBLIC.GOLD_DATA_QUALITY` (where `is_validated = FALSE`).
  * `INVOICE_DB.PUBLIC.SILVER_UNIFIED_TABLE` (for record update transactions).

---

## 3. Detailed Modules

### Tab 1: Financial Analytics (Gold Core)
* **KPI Metrics:**
  * Total Revenue (`SUM(total_amount)`).
  * Validated Invoice Count (`COUNT(*)`).
  * Average Invoice Value (`AVG(total_amount)`).
* **Visualizations:**
  * Total Revenue per Vendor (Bar Chart).
  * Invoice Size Distribution (Histogram).
* **Data Grid:** Interactive filterable table of clean, validated invoices.

### Tab 2: Data Quality & Observability (Gold Quality)
* **KPI Metrics:** Total Processed Records, Pass Rate (%), Passed Count, Flagged Count.
* **Visualizations:** Validation Pass/Fail Ratio Pie Chart, Validation Score Distribution Histogram.
* **Error Table:** Quarantined records listing document names, validation scores, and JSON error arrays.

### Tab 3: Human-in-the-Loop Review & Remediation Portal
* **Document Selection:** Filter dropdown displaying records with `is_validated = FALSE`.
* **Context Display:** Side-by-side view showing extracted raw file content and logged validation error messages.
* **Interactive Correction Form:** Editable input fields (`invoice_number`, `vendor_name`, `invoice_date`, `total_amount`).
* **Strict Re-Validation Guard (Pydantic):**
  * When a user submits corrections, the draft payload is evaluated against the `InvoiceSchema` Pydantic model.
  * **Validation Failure:** If validation fails (e.g. invalid date format, `total_amount <= 0`, or missing vendor), error messages are displayed, and the update is **discarded / blocked** from entering Snowflake.
  * **Validation Success:** If validation passes (`score = 1.0`), an `INSERT` SQL query creates a **NEW separate record** in `SILVER_UNIFIED_TABLE` (named `remediated_<original_file_name>`) with `is_validated = TRUE` and `validation_score = 1.0`. The **original corrupted record remains untouched** (`is_validated = FALSE`) in `GOLD_DATA_QUALITY` to preserve complete audit history and engineering lineage.
