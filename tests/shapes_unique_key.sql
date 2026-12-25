-- 1 行が 1 経路の 1 点
select organization_id, feed_id, shape_id, shape_pt_sequence from {{ ref('shapes') }}
group by all having count(*) > 1
