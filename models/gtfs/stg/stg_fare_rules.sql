{# 同じ行を 2 回以上書いたフィードがあるので 1 行にまとめる #}
select distinct * from {{ ref('raw_fare_rules') }}
