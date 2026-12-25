-- 1 行が 1 運行区分の 1 日
select organization_id, feed_id, service_id, date from {{ ref('calendar_dates') }}
group by all having count(*) > 1
