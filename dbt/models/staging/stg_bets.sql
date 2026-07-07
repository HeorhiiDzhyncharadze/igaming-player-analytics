select
    bet_id::integer as bet_id,
    player_id::integer as player_id,
    date::timestamp as bet_date,
    game_id::integer as game_id,
    stake::decimal(12, 2) as stake_amount,
    lower(result)::varchar as result,
    payout::decimal(12, 2) as payout_amount
from {{ source('igaming', 'bets') }}
