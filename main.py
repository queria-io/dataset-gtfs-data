"""GTFS データリポジトリのデータパイプライン。

1. gtfs_data: いま有効なフィードの feed.zip を取得し、GTFS のファイルごとの Parquet にする
2. dbt: dbt ビルド
"""

import logging
from pathlib import Path

from dbt.cli.main import dbtRunner

from pipelines import gtfs_data

# dbt の import がルートロガーにハンドラを付けるので、force で付け直す
logging.basicConfig(level=logging.INFO, format="%(message)s", force=True)
logger = logging.getLogger("pipelines")

DATA = Path("data")


def dbt_build():
    dbt = dbtRunner()
    for command in (["deps"], ["build"]):
        result = dbt.invoke(command)
        if not result.success:
            raise SystemExit(f"dbt {' '.join(command)} failed")


def fetch():
    gtfs_data.build(DATA)


def main():
    fetch()
    logger.info("dbt build")
    dbt_build()


if __name__ == "__main__":
    main()
