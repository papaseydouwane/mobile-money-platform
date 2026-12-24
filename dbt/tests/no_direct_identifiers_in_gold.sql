-- Aucune colonne directement identifiante ne doit atteindre gold.
-- depends_on: {{ ref('agg_daily_region_transaction_type') }}
select table_name, column_name
from {{ target.catalog }}.information_schema.columns
where table_schema = '{{ target.schema }}'
    and column_name in ('first_name', 'last_name', 'phone_number', 'birth_date')
