select
    player_id::integer as player_id,
    date::timestamp as registration_date,
    channel_id::integer as channel_id,
    device_id::integer as device_id
from {{ source('igaming', 'registrations') }}
