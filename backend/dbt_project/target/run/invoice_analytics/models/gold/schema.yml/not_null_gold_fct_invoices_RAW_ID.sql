
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select RAW_ID
from INVOICE_DB.PUBLIC.gold_fct_invoices
where RAW_ID is null



  
  
      
    ) dbt_internal_test