-- 定時便で出発時刻が読めない停車は 1% 以下。乗降時間帯は flex_stop_times_valid で検査する
select count(*) filter (where departure_seconds is null) as missing, count(*) as total
from {{ ref('stop_times') }}
where start_pickup_drop_off_window is null and end_pickup_drop_off_window is null
having missing > total / 100
