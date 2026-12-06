{# GTFS の routes.txt。pipelines/gtfs_data.py が全フィードの行を data/gtfs/routes.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/routes.parquet')
