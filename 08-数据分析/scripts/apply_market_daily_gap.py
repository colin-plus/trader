#!/usr/bin/env python3
"""把腾讯源补齐的日线缺口（staging parquet）灌入 market.duckdb.stock_daily。

背景：~/Github/market/data/market.duckdb 是旧系统的一次性迁移快照，新系统尚无
增量日线同步链路；观澜 breakout_feature 依赖其 stock_daily。gap-fetcher 用腾讯
接口把 2026-10-14~10-28 补成 staging parquet，本脚本负责幂等灌库。

口径（与 migrate_legacy / build_breakout_features 一致）：
  价格不复权；volume 股；amount 元。
只写 date > 库内当前 MAX(date) 的行（staging 里额外带的 10-13 行仅用于口径回归）。

用法：
  python scripts/apply_market_daily_gap.py                    # 灌库
  python scripts/apply_market_daily_gap.py --dry-run          # 只看会写什么
  python scripts/apply_market_daily_gap.py --staging <path> --db <path>
"""
import argparse
import pathlib
import sys

import duckdb
import pandas as pd

HERE = pathlib.Path(__file__).parent
STAGING = HERE.parent / "data" / "staging" / "stock_daily_gap.parquet"
MARKET_DB = pathlib.Path.home() / "Github" / "market" / "data" / "market.duckdb"

COLS = ["code", "date", "open", "high", "low", "close", "volume", "amount"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--staging", default=str(STAGING))
    ap.add_argument("--db", default=str(MARKET_DB))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    sp = pathlib.Path(args.staging)
    if not sp.exists():
        print(f"staging 不存在: {sp}", file=sys.stderr)
        return 1
    sph = pathlib.Path(sp)
    scon = duckdb.connect()
    scon.execute(
        f"CREATE VIEW stg AS SELECT {', '.join(COLS)} FROM read_parquet('{sph.as_posix()}')"
    )
    n_stg, n_codes, d0, d1 = scon.execute(
        "SELECT COUNT(*), COUNT(DISTINCT code), MIN(date), MAX(date) FROM stg"
    ).fetchone()
    print(f"staging: {n_stg:,} 行 / {n_codes} 只 / {d0} ~ {d1}")
    dup = scon.execute("SELECT COUNT(*) FROM (SELECT code, date FROM stg GROUP BY 1, 2 HAVING COUNT(*) > 1)").fetchone()[0]
    if dup:
        print(f"  ! staging 有 {dup} 个 (code,date) 重复，将按唯一键去重", file=sys.stderr)

    con = duckdb.connect(args.db, read_only=True)
    max_date = con.execute("SELECT MAX(date) FROM stock_daily").fetchone()[0]
    n_known = con.execute("SELECT COUNT(DISTINCT code) FROM stock_daily").fetchone()[0]
    con.close()
    print(f"库内 stock_daily 现有 max(date) = {max_date}，标的 {n_known} 只")

    scon.execute(f"CREATE TEMP TABLE new_rows AS SELECT DISTINCT * FROM stg WHERE date > DATE '{max_date}'")
    n_new = scon.execute("SELECT COUNT(*) FROM new_rows").fetchone()[0]
    if n_new == 0:
        print("没有需要写入的新交易日（staging 不比库内新）")
        return 0
    print("待写入按日：")
    for d, n in scon.execute("SELECT date, COUNT(*) FROM new_rows GROUP BY 1 ORDER BY 1").fetchall():
        print(f"  {d}: {n} 行")

    if args.dry_run:
        print("dry-run：未写库")
        return 0

    con = duckdb.connect(args.db)
    try:
        con.execute("BEGIN TRANSACTION")
        con.execute(
            "CREATE TEMP TABLE new_rows AS SELECT DISTINCT "
            + ", ".join(COLS)
            + f" FROM read_parquet('{sph.as_posix()}') WHERE date > DATE '{max_date}'"
        )
        con.execute(
            "INSERT INTO stock_daily (code, date, open, high, low, close, volume, amount) "
            "SELECT code, date, open, high, low, close, volume, amount FROM new_rows "
            "ON CONFLICT (code, date) DO UPDATE SET "
            "open=excluded.open, high=excluded.high, low=excluded.low, close=excluded.close, "
            "volume=excluded.volume, amount=excluded.amount"
        )
        con.execute("COMMIT")
        rows = con.execute(
            "SELECT date, COUNT(*) n FROM stock_daily WHERE date > ? GROUP BY 1 ORDER BY 1",
            [max_date]).fetchall()
        total = con.execute("SELECT COUNT(*), MAX(date) FROM stock_daily").fetchone()
    finally:
        con.close()
    print("写入后按日：")
    for d, n in rows:
        print(f"  {d}: {n} 行")
    print(f"✓ stock_daily 共 {total[0]:,} 行，max(date)={total[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
