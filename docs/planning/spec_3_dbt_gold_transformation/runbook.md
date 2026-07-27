# Runbook: dbt Transformations (Gold Layer)

## 1. Local Development Setup
1. Install dbt-core and the database adapter (e.g., `pip install dbt-snowflake`).
2. Configure `profiles.yml` with your database credentials.
3. Test connectivity with `dbt debug`.

## 2. Running Models
1. Compile and execute models using:
   ```bash
   dbt run
   ```
2. Verify structural integrity and schema constraints:
   ```bash
   dbt test
   ```
