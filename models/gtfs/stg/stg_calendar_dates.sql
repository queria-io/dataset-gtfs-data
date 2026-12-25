{# 同じ行を 2 回以上書いたフィードがあるので 1 行にまとめる #}
select distinct
    organization_id, feed_id, service_id,
    {{ gtfs_date('date') }} as date,
    try_cast(exception_type as integer) as exception_type
from {{ ref('raw_calendar_dates') }}
