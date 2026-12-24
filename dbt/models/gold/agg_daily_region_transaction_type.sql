{{ config(databricks_tags={'classification': 'internal'}) }}

-- Région du client : transferts et paiements marchands n'ont pas d'agent.
select
    facts.transaction_date,
    customers.region,
    facts.transaction_type,
    count(*) as transaction_count,
    count_if(facts.status = 'success') as success_count,
    count_if(facts.status = 'failed') as failed_count,
    coalesce(sum(facts.amount_xof) filter (where facts.status = 'success'), 0) as amount_xof,
    coalesce(sum(facts.fee_xof) filter (where facts.status = 'success'), 0) as fee_xof
from {{ ref('fact_transaction') }} as facts
left join {{ ref('dim_customer') }} as customers
    on facts.customer_id = customers.customer_id
group by facts.transaction_date, customers.region, facts.transaction_type
