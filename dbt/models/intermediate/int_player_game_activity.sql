-- Грануляція: player_id x game_id. Показує, які ігри генерують ставки/виручку
-- по конкретному гравцю — окремий вимір від int_player_daily_activity (той — по часу,
-- цей — по грі). Джерело тільки bets, бо депозити/виведення не прив'язані до гри.

select
    player_id,
    game_id,
    count(*) as bets_count,
    sum(stake_amount) as stake_amount,
    sum(payout_amount) as payout_amount,
    sum(stake_amount) - sum(payout_amount) as ggr
from {{ ref('stg_bets') }}
group by 1, 2
