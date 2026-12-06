# ビルドと更新

データセットの概要は [README.md](README.md) にあります。ここにはこのリポジトリでデータセットをビルド・更新する手順を書きます。

## ビルド

```bash
git clone https://github.com/queria-io/dataset-shared.git shared  # 更新は git -C shared pull
uv sync
scripts/build.sh   # fdl clone → python main.py → fdl commit
```

毎回、いま有効なフィードの feed.zip（合わせて約 80MB）をまるごと取り直して、表を作り直します。取得は 8 本並べて約 2 分、dbt のビルドは 10 秒ほどです。

- `pipelines/gtfs_data.py` が各フィードの GTFS のファイルを読み、ファイルごとに 1 つの Parquet（値はすべて文字列）に書きます。読むのは GTFS・GTFS-JP の仕様にある列だけです
- 文字コードは UTF-8 で読み、読めなければ Shift_JIS（cp932）で読みます
- 取得に失敗したフィードは飛ばします。全体の 5% を超えて失敗したらビルドを止めます
- 型は dbt の stg で付けます。読めない値（数でない数など）は NULL にします

## PR でのビルド確認

PR を出すと Build ワークフローが、公開せずに取得と `dbt build` だけを流します（`ci/profiles.yml` の手元の DuckDB ファイルに作る）。
