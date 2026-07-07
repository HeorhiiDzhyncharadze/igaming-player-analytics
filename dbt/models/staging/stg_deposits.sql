select
    deposit_id::integer as deposit_id,
    player_id::integer as player_id,
    date::timestamp as deposit_date,
    amount::decimal(12, 2) as amount,
    currency::varchar as currency,
    method::varchar as payment_method
from {{ source('igaming', 'deposits') }}
