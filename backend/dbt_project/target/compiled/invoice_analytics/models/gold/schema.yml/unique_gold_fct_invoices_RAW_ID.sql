
    
    

select
    RAW_ID as unique_field,
    count(*) as n_records

from INVOICE_DB.PUBLIC.gold_fct_invoices
where RAW_ID is not null
group by RAW_ID
having count(*) > 1


