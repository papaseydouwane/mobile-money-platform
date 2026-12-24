select agent_id
from {{ ref('dim_agent') }}
group by agent_id
having count_if(is_current) <> 1
