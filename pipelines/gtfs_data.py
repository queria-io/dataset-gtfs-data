"""GTFS データリポジトリ（gtfs-data.jp）の GTFS-JP を取得し、ファイルごとの Parquet にする。

- 一覧: https://api.gtfs-data.jp/v2/files（いま有効なフィードの最新のファイル）
- 各フィードの feed.zip を取得し、GTFS の各ファイル（stops.txt など）を読む

毎回まるごと取り直して表を作り直す。値はすべて文字列のまま書き、型は dbt で付ける。

書き出すもの（data/ の下）:
- feeds.parquet: フィードの一覧と取得したファイルの記録（1 行が 1 フィード）
- gtfs/<ファイル名>.parquet: GTFS の各ファイルの行。先頭に organization_id・feed_id
"""

import csv
import gzip
import io
import json
import logging
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from shared.fetch import fetch, fetch_file

logger = logging.getLogger("pipelines")

FILES_URL = "https://api.gtfs-data.jp/v2/files"
USER_AGENT = "dataset-gtfs-data (+https://github.com/queria-io/dataset-gtfs-data)"
WORKERS = 8

# 取り込む GTFS のファイルと列（GTFS と GTFS-JP の仕様にある列）。ここに無い列は読まない
COLUMNS = {
    "agency": ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang",
               "agency_phone", "agency_fare_url", "agency_email"],
    "stops": ["stop_id", "stop_code", "stop_name", "stop_desc", "stop_lat", "stop_lon", "zone_id",
              "stop_url", "location_type", "parent_station", "stop_timezone",
              "wheelchair_boarding", "platform_code", "tts_stop_name"],
    "routes": ["route_id", "agency_id", "route_short_name", "route_long_name", "route_desc",
               "route_type", "route_url", "route_color", "route_text_color", "route_sort_order",
               "jp_parent_route_id"],
    "trips": ["route_id", "service_id", "trip_id", "trip_headsign", "trip_short_name",
              "direction_id", "block_id", "shape_id", "wheelchair_accessible", "bikes_allowed",
              "jp_trip_desc", "jp_trip_desc_symbol", "jp_office_id", "jp_pattern_id"],
    "stop_times": ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence",
                   "stop_headsign", "pickup_type", "drop_off_type", "shape_dist_traveled",
                   "timepoint", "location_group_id", "start_pickup_drop_off_window",
                   "end_pickup_drop_off_window", "pickup_booking_rule_id",
                   "drop_off_booking_rule_id"],
    "location_groups": ["location_group_id", "location_group_name"],
    "location_group_stops": ["location_group_id", "stop_id"],
    "booking_rules": ["booking_rule_id", "booking_type", "prior_notice_duration_min",
                      "prior_notice_duration_max", "prior_notice_last_day", "prior_notice_last_time",
                      "prior_notice_start_day", "prior_notice_start_time",
                      "message", "phone_number", "info_url", "booking_url"],
    "calendar": ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday",
                 "saturday", "sunday", "start_date", "end_date"],
    "calendar_dates": ["service_id", "date", "exception_type"],
    "transfers": ["from_stop_id", "to_stop_id", "from_route_id", "to_route_id", "from_trip_id",
                  "to_trip_id", "transfer_type", "min_transfer_time"],
    "shapes": ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence",
               "shape_dist_traveled"],
    "fare_attributes": ["fare_id", "price", "currency_type", "payment_method", "transfers",
                        "agency_id", "transfer_duration"],
    "fare_rules": ["fare_id", "route_id", "origin_id", "destination_id", "contains_id"],
    "translations": ["table_name", "field_name", "language", "translation", "record_id",
                     "record_sub_id", "field_value"],
    "feed_info": ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date",
                  "feed_end_date", "feed_version", "feed_contact_email", "feed_contact_url"],
}
KEYS = ["organization_id", "feed_id"]

# 一覧の項目のうち feeds.parquet に残すもの
FEED_KEYS = [
    "organization_id", "organization_name", "organization_web_url", "feed_id", "feed_name",
    "feed_pref_id", "feed_license_id", "feed_license_url", "feed_page_url", "file_uid",
    "file_from_date", "file_to_date", "file_published_at",
]
SOURCE_KEYS = ["url", "sha256", "bytes", "media_type", "retrieved_at", "etag", "last_modified"]


def feeds() -> list[dict]:
    """いま有効なフィードの一覧。"""
    data = fetch(FILES_URL, user_agent=USER_AGENT)
    # Accept-Encoding を送らなくても gzip で返ってくる
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    body = json.loads(data)["body"]
    logger.info("gtfs-data.jp: %d feeds", len(body))
    return body


def _download(feed: dict, folder: Path) -> dict | None:
    path = folder / f"{feed['organization_id']}__{feed['feed_id']}.zip"
    try:
        source = fetch_file(feed["file_url"], path, user_agent=USER_AGENT)
        zipfile.ZipFile(path).close()
    except Exception as error:  # 1 フィードの失敗で全体を止めない。数はあとで確かめる
        logger.warning("%s/%s: %s", feed["organization_id"], feed["feed_id"], error)
        return None
    return {**{k: feed.get(k) for k in FEED_KEYS}, **source, "path": path}


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp932")


def _members(archive: zipfile.ZipFile) -> dict[str, str]:
    """GTFS のファイル名（拡張子なし）から zip の中の名前へ。フォルダの中に置かれていても拾う。同じ名前が複数あれば浅い方を使う。"""
    names = sorted(archive.namelist(), key=lambda name: name.count("/"), reverse=True)
    return {
        Path(name).stem: name
        for name in names
        if name.endswith(".txt") and Path(name).stem in COLUMNS and not name.startswith("__MACOSX/")
    }


def _rows(archive: zipfile.ZipFile, member: str, columns: list[str]) -> dict[str, list]:
    reader = csv.reader(io.StringIO(_decode(archive.read(member))))
    header = [name.strip() for name in next(reader, [])]
    index = {name: header.index(name) for name in columns if name in header}
    values = {name: [] for name in columns}
    for record in reader:
        if not any(cell.strip() for cell in record):
            continue
        for name in columns:
            i = index.get(name)
            cell = record[i].strip() if i is not None and i < len(record) else ""
            values[name].append(cell or None)
    return values


def build(data: Path) -> None:
    folder = data / "feeds"
    folder.mkdir(parents=True, exist_ok=True)
    listed = feeds()
    with ThreadPoolExecutor(WORKERS) as pool:
        fetched = [row for row in pool.map(lambda f: _download(f, folder), listed) if row]
    failed = len(listed) - len(fetched)
    logger.info("gtfs-data.jp: fetched %d feeds, %d failed", len(fetched), failed)
    if failed > len(listed) // 20:
        raise RuntimeError(f"{failed} of {len(listed)} feeds failed")

    out = data / "gtfs"
    out.mkdir(parents=True, exist_ok=True)
    schemas = {
        name: pa.schema([(c, pa.string()) for c in KEYS + columns])
        for name, columns in COLUMNS.items()
    }
    writers = {name: pq.ParquetWriter(out / f"{name}.parquet", schema) for name, schema in schemas.items()}
    read = []
    try:
        for feed in fetched:
            # フィードのファイルを全部読めてから書く。途中で読めなくなったフィードは丸ごと除く
            try:
                with zipfile.ZipFile(feed["path"]) as archive:
                    tables = {name: _rows(archive, member, COLUMNS[name]) for name, member in _members(archive).items()}
            except Exception as error:
                logger.warning("%s/%s: %s", feed["organization_id"], feed["feed_id"], error)
                continue
            for name, values in tables.items():
                count = len(values[COLUMNS[name][0]])
                keys = {k: [feed[k]] * count for k in KEYS}
                writers[name].write_table(pa.table({**keys, **values}, schema=schemas[name]))
            read.append(feed)
    finally:
        for writer in writers.values():
            writer.close()
    unread = len(fetched) - len(read)
    if failed + unread > len(listed) // 20:
        raise RuntimeError(f"{failed + unread} of {len(listed)} feeds failed")
    fetched = read

    rows = [{k: feed[k] for k in FEED_KEYS + SOURCE_KEYS} for feed in fetched]
    feed_schema = pa.schema(
        [(k, pa.int64() if k in ("feed_pref_id", "bytes") else pa.string()) for k in FEED_KEYS + SOURCE_KEYS]
    )
    pq.write_table(pa.Table.from_pylist(rows, schema=feed_schema), data / "feeds.parquet")
