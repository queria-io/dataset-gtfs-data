{# GTFS の calendar_dates.txt。pipelines/gtfs_data.py が全フィードの行を data/gtfs/calendar_dates.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/calendar_dates.parquet')
