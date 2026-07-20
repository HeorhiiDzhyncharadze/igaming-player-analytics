-- Питання: скільки гравців у кожному RFM-сегменті і яка їхня сумарна виручка
-- (щоб бачити, чи маленький сегмент Champions і справді непропорційно цінний)?

select
    rfm_segment,
    count(*) as players,
    round(100.0 * count(*) / sum(count(*)) over (), 1) as pct_of_players,
    sum(monetary) as segment_revenue,
    round(100.0 * sum(monetary) / sum(sum(monetary)) over (), 1) as pct_of_revenue
from {{ ref('mart_rfm') }}
group by rfm_segment
order by segment_revenue desc
