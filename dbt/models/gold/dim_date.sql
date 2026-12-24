{{ config(databricks_tags={'classification': 'public'}) }}

with days as (

    select explode(sequence(
        date '{{ var("calendar_start") }}', date '{{ var("calendar_end") }}', interval 1 day
    )) as date_day

)

select
    date_day,
    year(date_day) as year,
    quarter(date_day) as quarter,
    month(date_day) as month,
    element_at(
        array(
            'janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août',
            'septembre', 'octobre', 'novembre', 'décembre'
        ),
        month(date_day)
    ) as month_name,
    weekday(date_day) + 1 as day_of_week,
    element_at(
        array('lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche'),
        weekday(date_day) + 1
    ) as day_name,
    weekday(date_day) >= 5 as is_weekend
from days
