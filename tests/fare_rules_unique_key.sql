-- 1 行が 1 運賃の 1 区間。区間を指定しない運賃は、その列が空
select * from {{ ref('fare_rules') }}
group by all having count(*) > 1
