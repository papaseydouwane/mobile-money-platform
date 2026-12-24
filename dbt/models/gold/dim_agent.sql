{{ config(databricks_tags={'classification': 'personal'}) }}

-- SCD de type 2 : une nouvelle version commence quand région, niveau ou statut change.
with history as (

    select
        agent_id,
        snapshot_date,
        region,
        tier,
        status,
        opened_date,
        struct(region, tier, status) as state,
        lag(struct(region, tier, status)) over (
            partition by agent_id order by snapshot_date
        ) as previous_state
    from {{ source('silver', 'agents') }}

),

versions as (

    -- Garder seulement les jours de changement : un retour à un ancien état compte aussi.
    select
        *,
        lead(snapshot_date) over (partition by agent_id order by snapshot_date) as next_change
    from history
    where previous_state is null or state <> previous_state

)

select
    md5(concat_ws('|', agent_id, cast(snapshot_date as string))) as agent_key,
    agent_id,
    region,
    tier,
    status,
    opened_date,
    snapshot_date as valid_from,
    coalesce(next_change, date '9999-12-31') as valid_to,
    next_change is null as is_current
from versions

union all

-- Lignes techniques : la table de faits n'a ainsi jamais de clé nulle.
select
    technical.agent_key,
    technical.agent_key as agent_id,
    technical.label as region,
    technical.label as tier,
    technical.label as status,
    cast(null as date) as opened_date,
    date '1900-01-01' as valid_from,
    date '9999-12-31' as valid_to,
    true as is_current
from values ('unknown', 'Inconnu'), ('not_applicable', 'Sans objet') as technical (agent_key, label)
