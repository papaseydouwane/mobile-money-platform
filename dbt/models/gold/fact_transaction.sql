{{ config(
    materialized='incremental',
    incremental_strategy='merge',
    unique_key='transaction_id',
    databricks_tags={'classification': 'personal'}
) }}

with transactions as (

    select
        *,
        -- Date en UTC, quel que soit le fuseau de la session.
        to_date(to_utc_timestamp(occurred_at, current_timezone())) as transaction_date
    from {{ source('silver', 'transactions') }}
    {% if is_incremental() %}
    -- Date de traitement et non d'opération : un ancien jour chargé après coup est bien repris.
    -- L'égalité relit le dernier lot ; le MERGE évite alors les doublons.
    where _processed_at >= (
        select coalesce(max(silver_processed_at), timestamp '1900-01-01') from {{ this }}
    )
    {% endif %}

)

select
    transactions.transaction_id,
    transactions.transaction_date,
    transactions.occurred_at,
    transactions.transaction_type,
    transactions.status,
    transactions.customer_id,
    transactions.recipient_customer_id,
    transactions.merchant_id,
    -- Un agent renseigné mais sans version donne une clé nulle, que les tests signalent.
    case
        when transactions.is_agent_missing then 'unknown'
        when transactions.agent_id is null then 'not_applicable'
        else agents.agent_key
    end as agent_key,
    transactions.amount_xof,
    transactions.fee_xof,
    transactions._processed_at as silver_processed_at
from transactions
left join {{ ref('dim_agent') }} as agents
    on transactions.agent_id = agents.agent_id
    and transactions.transaction_date >= agents.valid_from
    and transactions.transaction_date < agents.valid_to
