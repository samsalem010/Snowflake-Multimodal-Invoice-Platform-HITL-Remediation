# Specification: dbt Transformations (Gold Layer)

## 1. Overview
The Gold Layer transforms the Silver unified table into structured downstream views and tables optimized for Business Intelligence (BI) and Data Quality observability.

## 2. Transformations & Split Logic
Using dbt modeling:
* **Gold Core Analytics Table:** Captures only valid invoices for financial reports.
  ```sql
  SELECT 
      ingestion_id,
      extracted_payload:invoice_number::VARCHAR as invoice_number,
      extracted_payload:vendor_name::VARCHAR as vendor_name,
      extracted_payload:invoice_date::DATE as invoice_date,
      extracted_payload:total_amount::FLOAT as total_amount,
      processed_at
  FROM {{ ref('silver_unified_table') }}
  WHERE is_validated = TRUE
  ```
* **Gold Data Quality Table:** Captures invalid invoices and lists validation errors for monitoring and recovery.
  ```sql
  SELECT 
      ingestion_id,
      extracted_payload,
      validation_score,
      validation_errors,
      processed_at
  FROM {{ ref('silver_unified_table') }}
  WHERE is_validated = FALSE
  ```
