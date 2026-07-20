-- Питання: які канали залучення не просто дешево тягнуть реєстрації, а дають
-- гравців, що реально лишаються (активні через 1+ місяць після реєстрації)?

with player_channel as (
    select
        l.player_id,
        c.channel_name,
        c.channel_type,
        c.quality,
        l.days_active
    from {{ ref('fct_player_ltv') }} l
    left join {{ ref('stg_acquisition_channels') }} c using (channel_id)
)

select
    channel_name,
    channel_type,
    quality,
    count(*) as registered_players,
    sum(case when days_active > 0 then 1 else 0 end) as depositing_players,
    round(100.0 * sum(case when days_active > 0 then 1 else 0 end) / count(*), 1) as pct_ever_active,
    sum(case when days_active >= 5 then 1 else 0 end) as retained_players_5plus_days,
    round(100.0 * sum(case when days_active >= 5 then 1 else 0 end) / count(*), 1) as pct_retained_5plus_days
from player_channel
group by 1, 2, 3
order by pct_retained_5plus_days desc
