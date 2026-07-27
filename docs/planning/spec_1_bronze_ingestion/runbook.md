# Runbook: Ingestion / Landing Zone (Bronze Layer)

## 1. Setup & Ingestion Steps
To ingest files from the landing directory into the Bronze Layer table:
1. Scan the local directory `./landing_zone_pdfs/` for newly arrived documents.
2. For each document:
   * Generate a unique UUID for `ingestion_id`.
   * Extract file statistics (name, size in bytes, extension).
   * Read file content:
     * If the file is a text file or invalid PDF (fails PDF signature check), read as a raw string.
     * If the file is a valid PDF, extract all text using a parser library.
3. Establish a connection to the Snowflake/Databricks warehouse.
4. Execute an `INSERT` statement or load query to write to the `bronze_raw_landing` table.

## 2. Troubleshooting & Recovery
* **PDF Parse Failure:** If a PDF cannot be opened by the library, do not crash the pipeline. Store the exception message or raw file stream in `raw_text_content` and set file statistics accordingly.
* **Database Connection Issues:** Check connection parameters in environment variables (`SNOWFLAKE_USER`, `SNOWFLAKE_PASSWORD`, etc.).
