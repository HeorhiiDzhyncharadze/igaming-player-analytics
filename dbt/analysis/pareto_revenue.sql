-- Питання: яка частка гравців дає яку частку net_revenue? Чи VIP (5% гравців)
-- і на рівні marts дають ~70%+ виручки, як і в сирих депозитах?

with ranked as (
    select
        player_id,
        net_revenue,
        ntile(10) over (order by net_revenue desc) as decile -- 1 = топ-10% гравців за виручкою
    from {{ ref('fct_player_ltv') }}
)

select
    decile,
    count(*) as players,
    sum(net_revenue) as decile_revenue,
    round(100.0 * sum(net_revenue) / sum(sum(net_revenue)) over (), 1) as pct_of_total_revenue,
    round(100.0 * sum(sum(net_revenue)) over (order by decile) / sum(sum(net_revenue)) over (), 1) as cumulative_pct
from ranked
group by decile
order by decile
