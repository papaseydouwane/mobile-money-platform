-- Chaque photo quotidienne doit correspondre à exactement une version, avec le même état.
-- Détecte à la fois les trous, les chevauchements et les versions erronées.
select
    history.agent_id,
    history.snapshot_date,
    count(versions.agent_key) as matching_versions
from {{ source('silver', 'agents') }} as history
left join {{ ref('dim_agent') }} as versions
    on history.agent_id = versions.agent_id
    and history.snapshot_date >= versions.valid_from
    and history.snapshot_date < versions.valid_to
group by history.agent_id, history.snapshot_date
having count(versions.agent_key) <> 1
    or max(struct(history.region, history.tier, history.status))
        <> max(struct(versions.region, versions.tier, versions.status))
