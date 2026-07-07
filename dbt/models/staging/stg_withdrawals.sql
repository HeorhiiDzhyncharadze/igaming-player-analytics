select
    withdrawal_id::integer as withdrawal_id,
    player_id::integer as player_id,
    date::timestamp as withdrawal_date,
    amount::decimal(12, 2) as amount,
    currency::varchar as currency
from {{ source('igaming', 'withdrawals') }}
