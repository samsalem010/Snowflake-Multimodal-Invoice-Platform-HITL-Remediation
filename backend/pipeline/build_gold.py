import os
from dotenv import load_dotenv

env_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.env"))
load_dotenv(env_path)

USE_SNOWFLAKE = os.environ.get("USE_SNOWFLAKE", "false").lower() == "true"

def get_snowflake_connection():
    import snowflake.connector
    return snowflake.connector.connect(
        account=os.environ.get("SNOWFLAKE_ACCOUNT"),
        user=os.environ.get("SNOWFLAKE_USER"),
        password=os.environ.get("SNOWFLAKE_PASSWORD"),
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE")
    )

def build_gold_layer():
    db_name = os.environ.get("SNOWFLAKE_DATABASE", "INVOICE_DB")
    schema_name = os.environ.get("SNOWFLAKE_SCHEMA", "PUBLIC")
    
    if USE_SNOWFLAKE:
        print("Connecting to Snowflake to build Gold Layer Views...")
        conn = get_snowflake_connection()
        cursor = conn.cursor()
        cursor.execute(f"USE DATABASE {db_name}")
        cursor.execute(f"USE SCHEMA {schema_name}")
        
        # 1. Gold Core Analytics View (is_validated = TRUE)
        cursor.execute("""
            CREATE OR REPLACE VIEW GOLD_CORE_ANALYTICS AS
            SELECT 
                ingestion_id,
                file_name,
                PARSE_JSON(extracted_payload):invoice_number::STRING AS invoice_number,
                PARSE_JSON(extracted_payload):vendor_name::STRING AS vendor_name,
                PARSE_JSON(extracted_payload):invoice_date::DATE AS invoice_date,
                PARSE_JSON(extracted_payload):total_amount::FLOAT AS total_amount,
                processed_at
            FROM silver_unified_table
            WHERE is_validated = TRUE
        """)
        print("Created View: GOLD_CORE_ANALYTICS")
        
        # 2. Gold Data Quality View (is_validated = FALSE)
        cursor.execute("""
            CREATE OR REPLACE VIEW GOLD_DATA_QUALITY AS
            SELECT 
                ingestion_id,
                file_name,
                extracted_payload,
                validation_score,
                validation_errors,
                processed_at
            FROM silver_unified_table
            WHERE is_validated = FALSE
        """)
        print("Created View: GOLD_DATA_QUALITY")
        
        # Verify row counts
        cursor.execute("SELECT COUNT(*) FROM GOLD_CORE_ANALYTICS")
        clean_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM GOLD_DATA_QUALITY")
        error_count = cursor.fetchone()[0]
        
        conn.close()
        print(f"\nGold Layer Build Summary:")
        print(f"  - GOLD_CORE_ANALYTICS (Passed Validation): {clean_count} records")
        print(f"  - GOLD_DATA_QUALITY (Failed Validation): {error_count} records")
    else:
        import sqlite3
        conn = sqlite3.connect("warehouse.db")
        cursor = conn.cursor()
        cursor.execute("""
            CREATE VIEW IF NOT EXISTS GOLD_CORE_ANALYTICS AS
            SELECT 
                ingestion_id,
                file_name,
                extracted_payload,
                processed_at
            FROM silver_unified_table
            WHERE is_validated = 1
        """)
        cursor.execute("""
            CREATE VIEW IF NOT EXISTS GOLD_DATA_QUALITY AS
            SELECT 
                ingestion_id,
                file_name,
                extracted_payload,
                validation_score,
                validation_errors,
                processed_at
            FROM silver_unified_table
            WHERE is_validated = 0
        """)
        conn.commit()
        conn.close()
        print("Built Gold Views in local SQLite.")

if __name__ == "__main__":
    build_gold_layer()
