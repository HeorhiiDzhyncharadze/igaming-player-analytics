-- Питання: чим відрізняється активність гравця в останні 14 днів ПЕРЕД тим, як
-- він зник (last_bet_date), від активності гравця, що лишився активним, за його
-- останні 14 днів? Перевіряємо гіпотезу "перед відтоком активність падає".
--
-- status визначаємо через той самий поріг 14 днів, що в генераторі даних:
-- якщо з last_bet_date до кінця датасету пройшло >14 днів — вважаємо гравця
-- відтеклим (churned), інакше — активним.

with player_status as (
    select
        player_id,
        last_bet_date,
        case
            when date_diff('day', last_bet_date, (select max(bet_date) from {{ ref('stg_bets') }})) > 14
                then 'churned'
            else 'active'
        end as status
    from {{ ref('fct_player_ltv') }}
    where last_bet_date is not null
),

bets_window as (
    select
        ps.player_id,
        ps.status,
        count(b.bet_id) as bets_last_14d,
        coalesce(sum(b.stake_amount), 0) as stake_last_14d
    from player_status ps
    left join {{ ref('stg_bets') }} b
        on b.player_id = ps.player_id
        and b.bet_date::date between ps.last_bet_date::date - interval '13 days' and ps.last_bet_date::date
    group by 1, 2
),

deposits_window as (
    select
        ps.player_id,
        count(d.deposit_id) as deposits_last_14d,
        coalesce(sum(d.amount), 0) as deposit_amount_last_14d
    from player_status ps
    left join {{ ref('stg_deposits') }} d
        on d.player_id = ps.player_id
        and d.deposit_date::date between ps.last_bet_date::date - interval '13 days' and ps.last_bet_date::date
    group by 1
)

select
    bw.status,
    count(*) as players,
    round(avg(bw.bets_last_14d), 1) as avg_bets_last_14d,
    round(avg(bw.stake_last_14d), 2) as avg_stake_last_14d,
    round(avg(dw.deposits_last_14d), 1) as avg_deposits_last_14d,
    round(avg(dw.deposit_amount_last_14d), 2) as avg_deposit_amount_last_14d
from bets_window bw
join deposits_window dw using (player_id)
group by bw.status
