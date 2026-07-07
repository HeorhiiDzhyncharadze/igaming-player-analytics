select
    channel_id::integer as channel_id,
    channel_name::varchar as channel_name,
    lower(channel_type)::varchar as channel_type,
    lower(quality)::varchar as quality
from {{ source('igaming', 'acquisition_channels') }}
