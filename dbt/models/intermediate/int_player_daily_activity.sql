-- Грануляція: player_id x дата. Будівельний блок для marts (LTV, retention, RFM) —
-- тут ще нема бізнес-рішень, тільки агрегація "скільки чого сталось у гравця в цей день".
--
-- Кожне джерело (deposits/withdrawals/bets/sessions) агрегується окремо по дню,
-- бо в один день у гравця може бути 0 депозитів, але 5 ставок, або навпаки —
-- тому просто INNER JOIN тут відкинув би дні. Замість цього беремо union днів
-- з усіх джерел (all_days) і LEFT JOIN-имо агрегати з coalesce(...,0).

with deposits_daily as (
    select
        player_id,
        deposit_date::date as activity_date,
        sum(amount) as deposits_amount
    from {{ ref('stg_deposits') }}
    group by 1, 2
),

withdrawals_daily as (
    select
        player_id,
        withdrawal_date::date as activity_date,
        sum(amount) as withdrawals_amount
    from {{ ref('stg_withdrawals') }}
    group by 1, 2
),

bets_daily as (
    select
        player_id,
        bet_date::date as activity_date,
        count(*) as bets_count,
        sum(stake_amount) as stake_amount,
        sum(payout_amount) as payout_amount
    from {{ ref('stg_bets') }}
    group by 1, 2
),

sessions_daily as (
    select
        player_id,
        session_start::date as activity_date,
        count(*) as session_count,
        sum(date_diff('minute', session_start, session_end)) as session_duration_minutes
    from {{ ref('stg_sessions') }}
    group by 1, 2
),

all_days as (
    select player_id, activity_date from deposits_daily
    union
    select player_id, activity_date from withdrawals_daily
    union
    select player_id, activity_date from bets_daily
    union
    select player_id, activity_date from sessions_daily
)

select
    d.player_id,
    d.activity_date,
    coalesce(dep.deposits_amount, 0) as deposits_amount,
    coalesce(w.withdrawals_amount, 0) as withdrawals_amount,
    coalesce(b.bets_count, 0) as bets_count,
    coalesce(b.stake_amount, 0) as stake_amount,
    coalesce(b.payout_amount, 0) as payout_amount,
    coalesce(b.stake_amount, 0) - coalesce(b.payout_amount, 0) as ggr,
    coalesce(s.session_count, 0) as session_count,
    coalesce(s.session_duration_minutes, 0) as session_duration_minutes
from all_days d
left join deposits_daily dep using (player_id, activity_date)
left join withdrawals_daily w using (player_id, activity_date)
left join bets_daily b using (player_id, activity_date)
left join sessions_daily s using (player_id, activity_date)
