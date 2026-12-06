{# フィードの一覧（api.gtfs-data.jp/v2/files）と取得したファイルの記録。pipelines/gtfs_data.py が data/feeds.parquet に書く #}

select * from read_parquet('data/feeds.parquet')
