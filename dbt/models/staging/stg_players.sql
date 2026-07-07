select
    player_id::integer as player_id,
    signup_date::date as signup_date,
    lower(segment)::varchar as segment,
    country::varchar as country,
    currency::varchar as currency
from {{ source('igaming', 'players') }}
