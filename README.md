# GTFS データリポジトリの時刻表

[GTFS データリポジトリ](https://gtfs-data.jp/)に登録された、全国のバス・鉄道・船の時刻表（GTFS-JP）と予約型交通の乗降情報（GTFS-Flex）を、SQL で使えるテーブルにしたデータセットです。いま有効な約 550 フィード（コミュニティバスを中心に、路線バス・路面電車・地方の鉄道・船）を、GTFS のファイルごとに 1 つのテーブルにまとめています。

## 出典と利用条件

- 出典: GTFS データリポジトリに登録された各事業者・自治体の GTFS-JP
- 利用条件はフィードごとに違います。`feeds` の `license`（CC BY 4.0・CC0 1.0・CC BY 2.1 JP）と `license_url` を確かめ、CC BY のフィードを使うときは `organization_name` をクレジットに書いてください
- Queria が加工したもので、事業者が内容を保証するものではありません。時刻表の内容は各事業者・自治体に問い合わせず、このリポジトリの Issue でお知らせください
- 値は変えず、フィードに書かれたままを収録しています。`shapes`・`calendar_dates`・`fare_rules` は、フィードに同じ行が 2 回以上書かれているとき 1 行にまとめています

## テーブル

どのテーブルも、`organization_id` と `feed_id` の組でフィードを表します。ID（`stop_id`・`trip_id` など）はフィードの中でだけ一意なので、結合するときは `organization_id` と `feed_id` も条件に入れてください。

| テーブル | 内容（GTFS のファイル） |
| --- | --- |
| `gtfs.feeds` | フィードの一覧。利用条件・有効期間・取得したファイル（feed_info.txt を含む） |
| `gtfs.agency` | 事業者（agency.txt） |
| `gtfs.stops` | 停留所・駅と標柱・のりば（stops.txt） |
| `gtfs.routes` | 路線（routes.txt） |
| `gtfs.trips` | 便（trips.txt） |
| `gtfs.stop_times` | 便ごとの通過時刻と予約型の便の乗降時間帯（stop_times.txt） |
| `gtfs.location_groups` | 予約型の便の乗降地点グループ（location_groups.txt） |
| `gtfs.location_group_stops` | グループに含まれる乗降地点（location_group_stops.txt） |
| `gtfs.booking_rules` | 予約の期限と案内（booking_rules.txt） |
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

瑞穂町のデマンド交通で、乗車できる時間帯、候補地点数、何分前までに予約が必要かを確認できます。降車の条件を調べる場合は `drop_off_type` と `drop_off_booking_rule_id` を参照してください。

```sql
SELECT st.start_pickup_drop_off_window, st.end_pickup_drop_off_window,
       count(DISTINCT gs.stop_id) AS pickup_stops,
       b.prior_notice_duration_min
FROM gtfs_data.gtfs.stop_times AS st
JOIN gtfs_data.gtfs.location_group_stops AS gs USING (organization_id, feed_id, location_group_id)
LEFT JOIN gtfs_data.gtfs.booking_rules AS b
    ON b.organization_id = st.organization_id AND b.feed_id = st.feed_id
    AND b.booking_rule_id = st.pickup_booking_rule_id
WHERE st.organization_id = 'mizuhotown'
    AND st.feed_id = 'DemandResponsiveTransport'
    AND st.start_pickup_drop_off_window IS NOT NULL
    AND st.pickup_type = 2
GROUP BY ALL;
```

## 注意

- 収録しているのは、いま有効なファイル（`feeds` の `valid_from`〜`valid_to`）だけです。期間が切れたフィードと古い版は、次の更新で消えます
- 同じ停留所・路線が複数のフィードに載っていることがあります（同じ事業者の別の版や、自治体と事業者の両方が登録した場合）。フィードをまたいで数えるときは重なりに気を付けてください
- 首都圏の鉄道や大手のバス事業者の多くは、GTFS データリポジトリには登録されていません
- 時刻は運行日の 0 時からの時刻で、日付をまたぐ便は 24 時を超えます。`arrival_seconds`・`departure_seconds` は同じ時刻を秒で表した列です
- GTFS-JP の仕様にない列と、`agency_jp.txt`・`office_jp.txt`・`routes_jp.txt` などの GTFS-JP 独自のファイルは収録していません

- GTFS-Flex の乗降地点グループと予約条件を収録します。面で指定された乗降エリア（`locations.geojson`）は収録対象外です

## 更新

毎日 5 時 17 分（日本時間）に、GTFS データリポジトリの一覧（[API](https://api.gtfs-data.jp/v2/files)）からいま有効なフィードを取り直し、テーブルを作り直します。ビルドの手順は [CONTRIBUTING.md](CONTRIBUTING.md) にあります。

## 変更履歴

- 2026-12-25: フィードに同じ行が 2 回以上書かれているために重複していた行を除きました。対象は `shapes` の 35,468 行（1 フィード）、`calendar_dates` の 51 行（1 フィード）、`fare_rules` の 2,726 行（2 フィード）です。
- 2026-12-13: GTFS-Flex の乗降地点グループ、構成地点、予約ルールを収録対象に加えました。従来の取り込みで省かれていた乗降時間帯と予約ルールの参照を `stop_times` に保持し、停留所の読み上げ用名称を `stops` に保持します。瑞穂町の配布ファイルで、グループ 1 件、構成地点 125 件、予約ルール 1 件、乗降時間帯を持つ行 2 件を確認しました。

## ライセンス

このリポジトリのコードのライセンスは [MIT](LICENSE.md) です。データには適用されません。データの利用条件は、出典の説明を確認してください。
