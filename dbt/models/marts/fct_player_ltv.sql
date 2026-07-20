-- Грануляція: 1 рядок на гравця. Зводить усю фінансову й активність-історію
-- гравця в одну LTV-картину: скільки заніс, скільки вивів, скільки грав.
--
-- net_revenue рахуємо явно через уже пораховані total_deposits/total_withdrawals
-- (а не окремим підзапитом), щоб у вихідній таблиці було видно обидві складові,
-- а не тільки різницю.

with player_activity as (
    select
        player_id,
        sum(deposits_amount) as total_deposits,
        sum(withdrawals_amount) as total_withdrawals,
        sum(ggr) as total_ggr,
        count(*) as days_active
    from {{ ref('int_player_daily_activity') }}
    group by 1
),

player_bets as (
    select
        player_id,
        min(bet_date) as first_bet_date,
        max(bet_date) as last_bet_date
    from {{ ref('stg_bets') }}
    group by 1
)

select
    p.player_id,
    r.channel_id,
    date_trunc('month', p.signup_date) as cohort_month,
    coalesce(a.total_deposits, 0) as total_deposits,
    coalesce(a.total_withdrawals, 0) as total_withdrawals,
    coalesce(a.total_deposits, 0) - coalesce(a.total_withdrawals, 0) as net_revenue,
    coalesce(a.total_ggr, 0) as total_ggr,
    b.first_bet_date,
    b.last_bet_date,
    coalesce(a.days_active, 0) as days_active
from {{ ref('stg_players') }} p
left join {{ ref('stg_registrations') }} r using (player_id)
left join player_activity a using (player_id)
left join player_bets b using (player_id)
