-- Грануляція: cohort_month x months_since_signup. Класична retention-таблиця:
-- для кожної когорти (місяць реєстрації) — скільки з неї гравців ще активні
-- через 0, 1, 2... місяців.
--
-- "Активний" = був хоч якийсь рядок в int_player_daily_activity в цьому місяці
-- (депозит/ставка/сесія/виведення — байдуже що саме, важливо що гравець не зник).

with player_cohort as (
    select
        player_id,
        date_trunc('month', signup_date) as cohort_month
    from {{ ref('stg_players') }}
),

player_activity_months as (
    select distinct
        player_id,
        date_trunc('month', activity_date) as activity_month
    from {{ ref('int_player_daily_activity') }}
),

cohort_size as (
    select
        cohort_month,
        count(distinct player_id) as cohort_players
    from player_cohort
    group by 1
),

retention as (
    select
        c.cohort_month,
        date_diff('month', c.cohort_month, a.activity_month) as months_since_signup,
        count(distinct a.player_id) as active_players
    from player_cohort c
    join player_activity_months a using (player_id)
    group by 1, 2
)

select
    r.cohort_month,
    r.months_since_signup,
    r.active_players,
    s.cohort_players,
    round(r.active_players::decimal / s.cohort_players, 4) as retention_rate
from retention r
join cohort_size s using (cohort_month)
order by 1, 2
