# Runbook: LLM Extraction & Validation (Silver Layer)

## 1. Execution Procedure
1. Query the Bronze Table for unprocessed records (`processed_at IS NULL` or not in Silver).
2. For each raw text record:
   * Initialize the Instructor client wrapper with the OpenAI API key.
   * Send the text payload using `client.chat.completions.create` targeting the `InvoiceSchema` Pydantic model.
   * Wrap execution in a `try-except` block to capture Pydantic `ValidationError`.
3. If Pydantic validation passes:
   * Set `is_validated = TRUE`.
   * Set `validation_score = 1.0`.
   * Set `validation_errors = []`.
4. If Pydantic validation fails:
   * Set `is_validated = FALSE`.
   * Calculate a dynamic `validation_score` (e.g., number of valid fields / total fields).
   * Format all validation errors from the exception into a JSON array for `validation_errors`.
5. Write the record to the Silver Table.
