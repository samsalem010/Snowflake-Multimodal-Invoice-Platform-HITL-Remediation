
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select VENDOR_NAME
from INVOICE_DB.PUBLIC.gold_quality_metrics
where VENDOR_NAME is null



  
  
      
    ) dbt_internal_test