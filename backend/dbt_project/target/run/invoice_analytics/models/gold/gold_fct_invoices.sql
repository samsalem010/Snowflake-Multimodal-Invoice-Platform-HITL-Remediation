
  
    

create or replace transient table INVOICE_DB.PUBLIC.gold_fct_invoices
    
    
    
    
    

    as (

SELECT
    RAW_ID,
    FILE_NAME,
    INVOICE_NUMBER,
    VENDOR_NAME,
    INVOICE_DATE,
    TOTAL_AMOUNT,
    IS_MANUAL_OVERRIDE,
    PROCESSED_AT
FROM INVOICE_DB.PUBLIC.SILVER_PARSED_INVOICES
WHERE IS_VALIDATED = TRUE OR IS_MANUAL_OVERRIDE = TRUE
    )
;


  