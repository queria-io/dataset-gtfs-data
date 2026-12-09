{# GTFS の stop_times.txt。pipelines/gtfs_data.py が全フィードの行を data/gtfs/stop_times.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/stop_times.parquet')
