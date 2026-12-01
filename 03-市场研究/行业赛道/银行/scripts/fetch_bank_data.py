# -*- coding: utf-8 -*-
"""抓取成都银行/青岛银行核心银行指标 + 行情 + 同业估值。
数据源：东方财富 F10 / 新浪财报 / 东财行情。仅本地研究使用。"""
import json, os, time, requests, pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data")
os.makedirs(DATA, exist_ok=True)

HEAD = {"User-Agent": "Mozilla/5.0", "Referer": "https://emweb.securities.eastmoney.com/"}
F10 = "https://datacenter.eastmoney.com/securities/api/data/v1/get"

def f10_all(secucode, pagesize=100):
    rows, page = [], 1
    while True:
        url = (F10 + "?reportName=RPT_F10_FINANCE_MAINFINADATA&columns=ALL"
               f"&filter=(SECUCODE%3D%22{secucode}%22)&pageNumber={page}&pageSize={pagesize}"
               "&sortTypes=-1&sortColumns=REPORT_DATE&source=HSF10&client=PC")
        for attempt in range(3):
            try:
                j = requests.get(url, headers=HEAD, timeout=25).json()
                break
            except Exception as e:
                print("retry", secucode, page, e); time.sleep(2)
        res = j.get("result") or {}
        data = res.get("data") or []
        rows += data
        if page >= (res.get("pages") or 1) or not data:
            break
        page += 1
    return pd.DataFrame(rows)

BANKS = {"成都银行": "601838.SH", "青岛银行": "002948.SZ"}
PEERS = {"成都银行":"601838.SH","青岛银行":"002948.SZ","江苏银行":"600919.SH","杭州银行":"600926.SH",
         "宁波银行":"002142.SH","南京银行":"601009.SH","苏州银行":"002966.SZ","长沙银行":"601577.SH",
         "重庆银行":"601963.SH","贵阳银行":"601997.SH","郑州银行":"002936.SZ","西安银行":"600928.SH",
         "厦门银行":"601187.SH","齐鲁银行":"601665.SH","兰州银行":"001227.SZ","北京银行":"601169.SH",
         "上海银行":"600000.SH"}

meta = {}
for name, code in BANKS.items():
    df = f10_all(code)
    df.to_csv(os.path.join(DATA, f"f10_{code[:6]}.csv"), index=False, encoding="utf-8-sig")
    meta[name] = {"secucode": code, "rows": len(df),
                  "latest": str(df["REPORT_DATE_NAME"].iloc[0]) if len(df) else None,
                  "earliest": str(df["REPORT_DATE_NAME"].iloc[-1]) if len(df) else None}
    print(name, meta[name])

# 同业（城商行）最新年报/中报快照
peer_rows = []
for name, code in PEERS.items():
    try:
        df = f10_all(code, pagesize=30)
        annual = df[df["REPORT_DATE"].str.startswith("2025-12-31")]
        latest = df.iloc[0]
        row = annual.iloc[0].to_dict() if len(annual) else {}
        row.update({"latest_report": latest.get("REPORT_DATE_NAME")})
        peer_rows.append(row)
    except Exception as e:
        print("peer err", name, e)
pd.DataFrame(peer_rows).to_csv(os.path.join(DATA, "peers_f10.csv"), index=False, encoding="utf-8-sig")
print("peers saved", len(peer_rows))

# 行情
import akshare as ak
for name, code in BANKS.items():
    sym = code[:6]
    try:
        h = ak.stock_zh_a_hist(symbol=sym, period="daily", start_date="20180101", end_date="20261021", adjust="qfq")
        h.to_csv(os.path.join(DATA, f"price_{sym}_qfq.csv"), index=False, encoding="utf-8-sig")
        print(name, "price rows", len(h), h.tail(1).to_string())
    except Exception as e:
        print("price err", name, e)
    try:
        d = ak.stock_history_dividend_detail(symbol=sym, indicator="分红")
        d.to_csv(os.path.join(DATA, f"div_{sym}.csv"), index=False, encoding="utf-8-sig")
        print(name, "div rows", len(d))
    except Exception as e:
        print("div err", name, e)

# 实时快照（PB/PE/市值）
spot = ak.stock_zh_a_spot_em()
spot.to_csv(os.path.join(DATA, "spot_all.csv"), index=False, encoding="utf-8-sig")
print("spot", spot.shape)
print(spot[spot["代码"].isin([c[:6] for c in BANKS.values()])][["代码","名称","最新价","市盈率-动态","市净率","总市值"]].to_string())
json.dump(meta, open(os.path.join(DATA, "meta.json"), "w"), ensure_ascii=False, indent=1)
