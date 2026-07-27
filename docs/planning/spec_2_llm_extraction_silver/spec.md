# Specification: LLM Extraction & Validation (Silver Layer)

## 1. Overview
The Silver Layer extracts structured data from the raw text in the Bronze Layer using OpenAI + Instructor and performs soft validation via Pydantic schemas.

## 2. Invoices Schema (Pydantic Model)
The Pydantic schema enforces data types and constraints:

```python
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
from datetime import datetime

class LineItem(BaseModel):
    description: str
    quantity: int
    price: float

class InvoiceSchema(BaseModel):
    invoice_number: str = Field(description="Unique identifier from invoice header")
    vendor_name: str = Field(description="Normalized name of vendor")
    invoice_date: str = Field(description="Extracted invoice date")
    total_amount: float = Field(description="Total due amount")
    line_items: List[LineItem] = Field(default=[])

    @field_validator("invoice_date")
    @classmethod
    def validate_date_format(cls, v: str) -> str:
        # Standardize date format to YYYY-MM-DD
        for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y"):
            try:
                dt = datetime.strptime(v, fmt)
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                continue
        raise ValueError("Invalid date format")
```

## 3. Data Schema (Silver Table)
The output written to the Silver Table contains the extracted data and validation metadata:

| Field Name | Data Type | Description |
| :--- | :--- | :--- |
| `ingestion_id` | VARCHAR/UUID | References the source Bronze record. |
| `extracted_payload` | OBJECT / JSON | The raw JSON structure returned by the LLM. |
| `is_validated` | BOOLEAN | `TRUE` if validation checks passed, `FALSE` otherwise. |
| `validation_score` | FLOAT | Confidence score (1.0 for pass, < 1.0 for failures). |
| `validation_errors` | ARRAY / JSON | List of errors captured during schema parsing. |
| `processed_at` | TIMESTAMP | UTC processing timestamp. |
