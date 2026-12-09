# GTFS データリポジトリの時刻表

[GTFS データリポジトリ](https://gtfs-data.jp/)に登録された、全国のバス・鉄道・船の時刻表（GTFS-JP）を、SQL で使えるテーブルにしたデータセットです。いま有効な約 550 フィード（コミュニティバスを中心に、路線バス・路面電車・地方の鉄道・船）を、GTFS のファイルごとに 1 つのテーブルにまとめています。

## 出典と利用条件

- 出典: GTFS データリポジトリに登録された各事業者・自治体の GTFS-JP
- 利用条件はフィードごとに違います。`feeds` の `license`（CC BY 4.0・CC0 1.0・CC BY 2.1 JP）と `license_url` を確かめ、CC BY のフィードを使うときは `organization_name` をクレジットに書いてください
- Queria が加工したもので、事業者が内容を保証するものではありません。時刻表の内容は各事業者・自治体に問い合わせず、このリポジトリの Issue でお知らせください
- 値は変えず、フィードに書かれたままを収録しています

## テーブル

どのテーブルも、`organization_id` と `feed_id` の組でフィードを表します。ID（`stop_id`・`trip_id` など）はフィードの中でだけ一意なので、結合するときは `organization_id` と `feed_id` も条件に入れてください。

| テーブル | 内容（GTFS のファイル） |
| --- | --- |
| `gtfs.feeds` | フィードの一覧。利用条件・有効期間・取得したファイル（feed_info.txt を含む） |
| `gtfs.agency` | 事業者（agency.txt） |
| `gtfs.stops` | 停留所・駅と標柱・のりば（stops.txt） |
| `gtfs.routes` | 路線（routes.txt） |
| `gtfs.trips` | 便（trips.txt） |
| `gtfs.stop_times` | 便ごとの通過時刻（stop_times.txt） |
| `gtfs.calendar` | 運行する曜日と期間（calendar.txt） |
| `gtfs.calendar_dates` | 運行日の例外（calendar_dates.txt） |
| `gtfs.transfers` | 乗り継ぎ（transfers.txt） |
| `gtfs.shapes` | 経路の形（shapes.txt） |
| `gtfs.fare_attributes` | 運賃（fare_attributes.txt） |
| `gtfs.fare_rules` | 運賃の区間（fare_rules.txt） |
| `gtfs.translations` | 名前の読み仮名と他言語（translations.txt） |

## 使い方

ある日（2026 年 12 月 7 日、月曜日）に運行する便の、停留所ごとの発車回数:

```sql
WITH services AS (
    SELECT organization_id, feed_id, service_id
    FROM gtfs_data.gtfs.calendar
    WHERE DATE '2026-12-07' BETWEEN start_date AND end_date AND monday
    UNION
    SELECT organization_id, feed_id, service_id
    FROM gtfs_data.gtfs.calendar_dates
    WHERE date = DATE '2026-12-07' AND exception_type = 1
    EXCEPT
    SELECT organization_id, feed_id, service_id
    FROM gtfs_data.gtfs.calendar_dates
    WHERE date = DATE '2026-12-07' AND exception_type = 2
)
SELECT st.stop_id, s.stop_name, count(*) AS departures
FROM gtfs_data.gtfs.stop_times AS st
JOIN gtfs_data.gtfs.trips AS t USING (organization_id, feed_id, trip_id)
JOIN services USING (organization_id, feed_id, service_id)
JOIN gtfs_data.gtfs.stops AS s USING (organization_id, feed_id, stop_id)
WHERE st.organization_id = 'kumamoto-toshibus'
GROUP BY ALL
ORDER BY departures DESC
LIMIT 10;
```

## 注意

- 収録しているのは、いま有効なファイル（`feeds` の `valid_from`〜`valid_to`）だけです。期間が切れたフィードと古い版は、次の更新で消えます
- 同じ停留所・路線が複数のフィードに載っていることがあります（同じ事業者の別の版や、自治体と事業者の両方が登録した場合）。フィードをまたいで数えるときは重なりに気を付けてください
- 首都圏の鉄道や大手のバス事業者の多くは、GTFS データリポジトリには登録されていません
- 時刻は運行日の 0 時からの時刻で、日付をまたぐ便は 24 時を超えます。`arrival_seconds`・`departure_seconds` は同じ時刻を秒で表した列です
- GTFS-JP の仕様にない列と、`agency_jp.txt`・`office_jp.txt`・`routes_jp.txt` などの GTFS-JP 独自のファイルは収録していません

## 更新

毎日 5 時 17 分（日本時間）に、GTFS データリポジトリの一覧（[API](https://api.gtfs-data.jp/v2/files)）からいま有効なフィードを取り直し、テーブルを作り直します。ビルドの手順は [CONTRIBUTING.md](CONTRIBUTING.md) にあります。
