{{ config(databricks_tags={'classification': 'personal'}) }}

-- SCD de type 1 : dernier état connu. Nom, téléphone et date de naissance s'arrêtent en silver.
with customers as (

    select
        *,
        -- Âge à la date de la photo, et non du jour : le résultat reste rejouable.
        floor(months_between(snapshot_date, birth_date) / 12) as age
    from {{ source('silver', 'customers') }}

)

select
    customer_id,
    region,
    kyc_level,
    status,
    signup_date,
    case
        when age < 18 then 'moins de 18'
        when age < 25 then '18-24'
        when age < 35 then '25-34'
        when age < 50 then '35-49'
        else '50 et plus'
    end as age_band,
    snapshot_date as state_date
from customers
