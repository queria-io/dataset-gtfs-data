-- 乗降地点グループ、構成地点、予約ルールの参照は同じフィードの中で解決する
select t.organization_id, t.feed_id, t.trip_id as record_id, cast(t.stop_sequence as varchar) as record_detail
from {{ ref('stop_times') }} t
left join {{ ref('location_groups') }} g using (organization_id, feed_id, location_group_id)
left join {{ ref('booking_rules') }} p
    on p.organization_id = t.organization_id and p.feed_id = t.feed_id
    and p.booking_rule_id = t.pickup_booking_rule_id
left join {{ ref('booking_rules') }} d
    on d.organization_id = t.organization_id and d.feed_id = t.feed_id
    and d.booking_rule_id = t.drop_off_booking_rule_id
where (t.location_group_id is not null and g.location_group_id is null)
   or (t.pickup_booking_rule_id is not null and p.booking_rule_id is null)
   or (t.drop_off_booking_rule_id is not null and d.booking_rule_id is null)

union all

select m.organization_id, m.feed_id, m.location_group_id, m.stop_id
from {{ ref('location_group_stops') }} m
left join {{ ref('location_groups') }} g using (organization_id, feed_id, location_group_id)
left join {{ ref('stops') }} s using (organization_id, feed_id, stop_id)
where g.location_group_id is null or s.stop_id is null
