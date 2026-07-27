# Runbook: Executive BI Dashboard & Human-in-the-Loop Remediation (Spec 4)

## 1. Setup & Launch Instructions

### Prerequisites
Ensure required Python packages are installed:
```bash
pip install streamlit pandas plotly pydantic snowflake-connector-python python-dotenv
```

### Launching the Dashboard
To start the dashboard locally:
```bash
streamlit run app.py --server.port 8503
```
Open your browser and navigate to `http://localhost:8503`.

---

## 2. Operating the Human-in-the-Loop Remediation Portal

1. Click on the **"✍️ Human-in-the-Loop Review"** tab.
2. Select a flagged file from the dropdown menu (e.g. `tier3_corrupted_inv_01.pdf`).
3. Inspect the raw text and logged errors on the left panel.
4. Correct the values in the right form panel:
   * **Invoice Number:** e.g., `INV-9001`
   * **Vendor Name:** e.g., `Apex Logistics`
   * **Invoice Date:** Must be formatted as `YYYY-MM-DD` (e.g., `2026-07-21`)
   * **Total Amount:** Must be greater than `$0.00`
5. Click **"Re-Validate & Update Snowflake"**:
   * If errors exist, red alert boxes will display the specific Pydantic schema violations, and the update will be blocked.
   * If all fields pass validation, the database record will update to `is_validated = TRUE` and immediately reflect in the Financial Analytics tab.
