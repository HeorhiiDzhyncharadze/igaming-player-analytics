select
    session_id::integer as session_id,
    player_id::integer as player_id,
    start_time::timestamp as session_start,
    end_time::timestamp as session_end,
    device_id::integer as device_id,
    game_id::integer as game_id
from {{ source('igaming', 'sessions') }}
