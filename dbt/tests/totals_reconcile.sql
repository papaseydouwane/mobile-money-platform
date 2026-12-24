-- Nombre et montants doivent concorder entre silver, la table de faits et l'agrégat.
with totals as (

    select
        'silver' as layer,
        count(*) as transactions,
        sum(if(status = 'success', amount_xof, 0)) as amount,
        sum(if(status = 'success', fee_xof, 0)) as fees
    from {{ source('silver', 'transactions') }}

    union all

    select
        'fact',
        count(*),
        sum(if(status = 'success', amount_xof, 0)),
        sum(if(status = 'success', fee_xof, 0))
    from {{ ref('fact_transaction') }}

    union all

    select 'aggregate', sum(transaction_count), sum(amount_xof), sum(fee_xof)
    from {{ ref('agg_daily_region_transaction_type') }}

)

select totals.*
from totals
cross join (select * from totals where layer = 'silver') as expected
where totals.transactions <> expected.transactions
    or totals.amount <> expected.amount
    or totals.fees <> expected.fees
