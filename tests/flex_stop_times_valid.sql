-- 時間帯を持つ乗降時点には開始と終了が必要で、定時の到着・出発時刻とは併記できない
select organization_id, feed_id, trip_id, stop_sequence
from {{ ref('stop_times') }}
where (location_group_id is not null
       or start_pickup_drop_off_window is not null
       or end_pickup_drop_off_window is not null)
  and (start_pickup_drop_off_window_seconds is null
       or end_pickup_drop_off_window_seconds is null
       or not regexp_full_match(start_pickup_drop_off_window, '\d{1,2}:[0-5]\d:[0-5]\d')
       or not regexp_full_match(end_pickup_drop_off_window, '\d{1,2}:[0-5]\d:[0-5]\d')
       or start_pickup_drop_off_window_seconds > end_pickup_drop_off_window_seconds
       or arrival_time is not null
       or departure_time is not null
       or (location_group_id is not null and stop_id is not null))
