import os
import json
import re
from datetime import datetime, UTC
from pydantic import BaseModel, Field, field_validator, ValidationError
from typing import List, Optional
from dotenv import load_dotenv

# Load environment variables
env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.env"))
load_dotenv(env_path)

USE_SNOWFLAKE = os.environ.get("USE_SNOWFLAKE", "false").lower() == "true"

# --- 1. PYDANTIC SCHEMA DEFINITION ---
class LineItem(BaseModel):
    description: str
    quantity: int = 1
    price: float

class InvoiceSchema(BaseModel):
    invoice_number: str = Field(description="Unique invoice number e.g. INV-1234")
    vendor_name: str = Field(description="Vendor name")
    invoice_date: str = Field(description="Invoice date")
    total_amount: float = Field(description="Total due amount")
    line_items: List[LineItem] = Field(default_factory=list)

    @field_validator("invoice_date")
    @classmethod
    def validate_date(cls, v: str) -> str:
        # Standardize date formats to YYYY-MM-DD
        v = v.strip()
        for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y"):
            try:
                dt = datetime.strptime(v, fmt)
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                continue
        raise ValueError(f"Invalid date format: {v}")

    @field_validator("vendor_name")
    @classmethod
    def validate_vendor(cls, v: str) -> str:
        if not v or v.upper() == "N/A" or "UNKNOWN" in v.upper():
            raise ValueError("Invalid vendor name")
        return v

    @field_validator("total_amount")
    @classmethod
    def validate_total(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Total amount must be greater than 0")
        return v

# --- 2. DB CONNECTION HELPERS ---
def get_snowflake_connection():
    import snowflake.connector
    return snowflake.connector.connect(
        account=os.environ.get("SNOWFLAKE_ACCOUNT"),
        user=os.environ.get("SNOWFLAKE_USER"),
        password=os.environ.get("SNOWFLAKE_PASSWORD"),
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE")
    )

def initialize_silver_table():
    db_name = os.environ.get("SNOWFLAKE_DATABASE", "INVOICE_DB")
    schema_name = os.environ.get("SNOWFLAKE_SCHEMA", "PUBLIC")
    
    if USE_SNOWFLAKE:
        conn = get_snowflake_connection()
        cursor = conn.cursor()
        cursor.execute(f"USE DATABASE {db_name}")
        cursor.execute(f"USE SCHEMA {schema_name}")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS silver_unified_table (
                ingestion_id VARCHAR PRIMARY KEY,
                file_name VARCHAR,
                extracted_payload TEXT,
                is_validated BOOLEAN,
                validation_score FLOAT,
                validation_errors TEXT,
                processed_at TIMESTAMP_NTZ
            )
        """)
        conn.close()
    else:
        import sqlite3
        conn = sqlite3.connect("warehouse.db")
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS silver_unified_table (
                ingestion_id TEXT PRIMARY KEY,
                file_name TEXT,
                extracted_payload TEXT,
                is_validated INTEGER,
                validation_score REAL,
                validation_errors TEXT,
                processed_at TEXT
            )
        """)
        conn.commit()
        conn.close()

# --- 3. EXTRACTION LOGIC (LLM OR HEURISTIC PARSER) ---
def parse_raw_text(text: str) -> dict:
    """Uses OpenAI-compatible LLMs (Grok, Llama/Groq, Perplexity) via Instructor if API key available, or smart parser fallback."""
    llm_key = os.environ.get("LLM_API_KEY", "") or os.environ.get("OPENAI_API_KEY", "")
    llm_base_url = os.environ.get("LLM_BASE_URL", "https://api.groq.com/openai/v1")
    llm_model = os.environ.get("LLM_MODEL", "llama-3.3-70b-versatile")
    
    if llm_key and not llm_key.startswith("your-"):
        try:
            import instructor
            from openai import OpenAI
            client = instructor.from_openai(OpenAI(base_url=llm_base_url, api_key=llm_key))
            resp = client.chat.completions.create(
                model=llm_model,
                response_model=InvoiceSchema,
                messages=[{"role": "user", "content": f"Extract invoice metadata:\n\n{text}"}]
            )
            return resp.model_dump()
        except Exception as e:
            print(f"LLM API call failed ({e}), falling back to regex/heuristic parser...")
            
    # Heuristic / Pattern Extraction Fallback
    data = {}
    
    # Invoice Number
    inv_match = re.search(r"INVOICE:\s*(INV-\d+)", text)
    data["invoice_number"] = inv_match.group(1) if inv_match else "INV-UNKNOWN"
    
    # Vendor Name
    vendor_match = re.search(r"Vendor Name:?\s*\n?\s*([^\n]+)", text) or re.search(r"service rendered by\s*(.*?)\.", text)
    data["vendor_name"] = vendor_match.group(1).strip() if vendor_match else "N/A"
    
    # Date
    date_match = re.search(r"Invoice Date:?\s*\n?\s*([\d\-\/]+)", text) or re.search(r"Date of invoice was\s*(.*?)\.", text) or re.search(r"Date:\s*([\d\-\/]+)", text)
    data["invoice_date"] = date_match.group(1).strip() if date_match else "UNKNOWN_DATE"
    
    # Total Amount
    total_match = re.search(r"Total Amount Due:?\s*\n?\s*\$([\d\.\,]+)", text) or re.search(r"roughly\s*\$([\d\.\,]+)", text)
    if total_match:
        try:
            data["total_amount"] = float(total_match.group(1).replace(",", ""))
        except ValueError:
            data["total_amount"] = -1.0
    else:
        data["total_amount"] = -1.0
        
    data["line_items"] = []
    return data

# --- 4. SILVER LAYER PROCESSING LOOP ---
def process_silver_layer():
    initialize_silver_table()
    
    db_name = os.environ.get("SNOWFLAKE_DATABASE", "INVOICE_DB")
    schema_name = os.environ.get("SNOWFLAKE_SCHEMA", "PUBLIC")
    
    if USE_SNOWFLAKE:
        conn = get_snowflake_connection()
        cursor = conn.cursor()
        cursor.execute(f"USE DATABASE {db_name}")
        cursor.execute(f"USE SCHEMA {schema_name}")
        
        # Get raw records from Bronze
        cursor.execute("SELECT ingestion_id, file_name, raw_text_content FROM bronze_raw_landing")
        bronze_records = cursor.fetchall()
        
        # Get already processed records
        cursor.execute("SELECT ingestion_id FROM silver_unified_table")
        processed_ids = {row[0] for row in cursor.fetchall()}
    else:
        import sqlite3
        conn = sqlite3.connect("warehouse.db")
        cursor = conn.cursor()
        cursor.execute("SELECT ingestion_id, file_name, raw_text_content FROM bronze_raw_landing")
        bronze_records = cursor.fetchall()
        cursor.execute("SELECT ingestion_id FROM silver_unified_table")
        processed_ids = {row[0] for row in cursor.fetchall()}
        
    processed_count = 0
    
    for row in bronze_records:
        ingestion_id, file_name, raw_text = row[0], row[1], row[2]
        
        if ingestion_id in processed_ids:
            continue
            
        # Parse extracted dict
        parsed_dict = parse_raw_text(raw_text)
        
        # Pydantic Soft Validation & Anti-Hallucination Checks
        errors = []
        is_validated = False
        score = 0.0
        
        # Guard against corrupted payload hallucinations
        is_corrupted_payload = any(term in raw_text for term in [
            "Password reset requested", 
            "CORRUPTED_BYTES", 
            "Total: N/A",
            "INVOICE ERROR"
        ])
        
        if is_corrupted_payload:
            errors.append("Corrupted payload or non-invoice document type detected in raw text.")
            
        try:
            validated_obj = InvoiceSchema(**parsed_dict)
            if not is_corrupted_payload:
                is_validated = True
                score = 1.0
            else:
                is_validated = False
                score = 0.25
            payload_str = json.dumps(validated_obj.model_dump())
        except ValidationError as ve:
            is_validated = False
            for err in ve.errors():
                loc = "->".join(str(l) for l in err["loc"])
                errors.append(f"Field '{loc}': {err['msg']}")
            score = round(max(0.0, 1.0 - (len(errors) * 0.25)), 2)
            payload_str = json.dumps(parsed_dict)
        except Exception as ex:
            is_validated = False
            errors.append(str(ex))
            score = 0.0
            payload_str = json.dumps(parsed_dict)
            
        errors_json = json.dumps(errors)
        processed_at = datetime.now(UTC).isoformat()
        
        if USE_SNOWFLAKE:
            cursor.execute("""
                INSERT INTO silver_unified_table (
                    ingestion_id, file_name, extracted_payload, is_validated, validation_score, validation_errors, processed_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (ingestion_id, file_name, payload_str, is_validated, score, errors_json, processed_at))
        else:
            cursor.execute("""
                INSERT INTO silver_unified_table (
                    ingestion_id, file_name, extracted_payload, is_validated, validation_score, validation_errors, processed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (ingestion_id, file_name, payload_str, 1 if is_validated else 0, score, errors_json, processed_at))
            
        processed_count += 1
        status_str = "PASS" if is_validated else f"FAIL ({len(errors)} errors)"
        print(f"Processed Silver Record: {file_name} -> {status_str} [Score: {score}]")
        
    if not USE_SNOWFLAKE:
        conn.commit()
        
    conn.close()
    print(f"\nSuccessfully processed {processed_count} records into Silver Layer.")

if __name__ == "__main__":
    process_silver_layer()
