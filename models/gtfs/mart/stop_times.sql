{# 便ごとの停車地点と時刻、または乗降地点と時間帯（stop_times.txt） #}

select
    t.*,
    f.feed_page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_stop_times') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, trip_id, stop_sequence
