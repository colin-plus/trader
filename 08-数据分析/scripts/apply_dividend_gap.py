#!/usr/bin/env python3
"""把 staging 里缺失的除权除息事件补进 market.duckdb.stock_dividend。

背景：stock_dividend 停留在 2026-10-13 抓取时的状态，10-20~10-28 的实施分配事件
缺失（多为 10-14 之后才公告），而 build_breakout_features.py 用该表自建前复权因子，
缺事件会在除权日留下未复权跳空，影响突破 run 的判定。

口径：
- 只补 progress='实施分配' 且 ex_date 非空的事件；
- 去重键 = (code, ex_date)，若库内已有同 code+ex_date 的实施分配行则跳过；
- report_date 仅作主键填充（构建脚本不使用它）：优先 ex_date，其次报告期，再次 ex_date-1；
- plan_date 填东财 notice_date（实施公告日），仅作参考展示。

用法：
  python scripts/apply_dividend_gap.py [--dry-run]
"""
import argparse
import pathlib
import sys

import duckdb

HERE = pathlib.Path(__file__).parent
STAGING = HERE.parent / "data" / "staging" / "dividend_gap.parquet"
MARKET_DB = pathlib.Path.home() / "Github" / "market" / "data" / "market.duckdb"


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

    con = duckdb.connect(args.db, read_only=True)
    existing_ex = {(r[0], r[1]) for r in con.execute(
        "SELECT code, ex_date FROM stock_dividend WHERE progress='实施分配' AND ex_date IS NOT NULL"
    ).fetchall()}
    existing_pk = {(r[0], r[1]) for r in con.execute(
        "SELECT code, report_date FROM stock_dividend"
    ).fetchall()}
    con.close()

    s = duckdb.connect()
    rows = s.execute(
        """
        SELECT code, ex_date, record_date, report_date, notice_date,
               dividend_per_10, bonus_ratio, transfer_ratio
        FROM read_parquet(?)
        WHERE in_pool AND progress = '实施分配' AND ex_date IS NOT NULL
        ORDER BY ex_date, code
        """,
        [sp.as_posix()],
    ).fetchall()
    s.close()

    out, skipped = [], []
    for code, ex_date, record_date, report_date, notice_date, d10, bonus, transfer in rows:
        if (code, ex_date) in existing_ex:
            skipped.append((code, ex_date, "已在库"))
            continue
        pk = None
        for cand in (ex_date, report_date):
            if cand is not None and (code, cand) not in existing_pk:
                pk = cand
                break
        if pk is None:
            # 兜底：ex_date 前一天，保证主键唯一（不参与构建脚本，仅占位）
            cand = ex_date.fromordinal(ex_date.toordinal() - 1)
            if (code, cand) in existing_pk:
                skipped.append((code, ex_date, "主键无空位"))
                continue
            pk = cand
        existing_pk.add((code, pk))
        existing_ex.add((code, ex_date))
        out.append((code, pk, notice_date, ex_date, record_date,
                    d10, bonus, transfer))

    print(f"parquet 内标的池事件 {len(rows)} 条；已在库 {len(skipped)} 条；待补 {len(out)} 条")
    from collections import Counter
    print("待补按日期：", dict(Counter(str(r[3]) for r in out)))
    if skipped:
        print(f"  跳过示例：{skipped[:5]}")

    if args.dry_run:
        print("dry-run：未写库")
        return 0
    if not out:
        print("没有需要补的事件")
        return 0

    con = duckdb.connect(args.db)
    try:
        con.execute("BEGIN TRANSACTION")
        con.executemany(
            "INSERT INTO stock_dividend "
            "(code, report_date, plan_date, ex_date, record_date, "
            " dividend_per_10, bonus_ratio, transfer_ratio, progress) "
            "VALUES (?,?,?,?,?,?,?,?, '实施分配')",
            out,
        )
        con.execute("COMMIT")
        n, mx = con.execute(
            "SELECT COUNT(*), MAX(ex_date) FROM stock_dividend WHERE progress='实施分配'"
        ).fetchone()
    finally:
        con.close()
    print(f"✓ stock_dividend 实施分配共 {n:,} 行，max(ex_date)={mx}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
