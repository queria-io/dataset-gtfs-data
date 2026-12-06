{# GTFS の translations.txt。pipelines/gtfs_data.py が全フィードの行を data/gtfs/translations.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/translations.parquet')
