# -*- coding: utf-8 -*-
"""构建对比数据集：按年度汇总两家银行核心指标，计算衍生指标。"""
import pandas as pd, numpy as np, os
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(BASE, "data")
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 90); pd.set_option("display.max_rows", 100)

BANKS = {"成都银行": "601838", "青岛银行": "002948"}

def load(code):
    f = pd.read_csv(os.path.join(D, "f10_%s.csv" % code))
    f["dt"] = pd.to_datetime(f["REPORT_DATE"])
    f = f.sort_values("dt").drop_duplicates("dt").reset_index(drop=True)
    inc = pd.read_csv(os.path.join(D, "income_%s.csv" % code))
    inc["dt"] = pd.to_datetime(inc["报告日"].astype(str).str.replace(r"\.0$", "", regex=True), format="%Y%m%d")
    inc = inc.sort_values("dt").drop_duplicates("dt", keep="last")
    m = f.merge(inc[["dt","营业收入","净利息收入","手续费及佣金净收入","业务及管理费用",
                     "信用减值损失","资产减值损失","投资收益","减:所得税","利润总额"]], on="dt", how="left")
    m["减值"] = m["信用减值损失"].fillna(m["资产减值损失"])
    for c in ["营业收入","净利息收入","手续费及佣金净收入","业务及管理费用","减值","投资收益","减:所得税","利润总额"]:
        m[c] = pd.to_numeric(m[c], errors="coerce")
    m["年"] = m["dt"].dt.year; m["月"] = m["dt"].dt.month
    return m

out = {}
for name, code in BANKS.items():
    m = load(code)
    a = m[(m["月"] == 12) & (m["年"] >= 2017)].copy().reset_index(drop=True)
    a["营收"] = a["TOTALOPERATEREVE"]/1e8
    a["净利"] = a["PARENTNETPROFIT"]/1e8
    a["利息净收入"] = a["净利息收入"]/1e8
    a["手续费净收入"] = a["手续费及佣金净收入"]/1e8
    a["其他非息"] = a["营收"] - a["利息净收入"] - a["手续费净收入"]
    a["业务管理费"] = a["业务及管理费用"]/1e8
    a["减值损失"] = a["减值"]/1e8
    a["总资产"] = a["TOTAL_ASSETS_PK"]/1e8
    a["贷款"] = a["GROSSLOANS"]/1e8
    a["存款"] = a["TOTALDEPOSITS"]/1e8
    a["归母权益"] = a["TOTAL_EQUITY_PK"]/1e8
    a["不良余额"] = a["NON_PERFORMING_LOAN"]/1e8
    a["逾期贷款"] = a["OVERDUE_LOANS"]/1e8
    for c in ["总资产","贷款","存款","营收","净利","归母权益"]:
        a[c+"YoY"] = a[c].pct_change()*100
    a["利息YoY"] = a["利息净收入"].pct_change()*100
    a["成本收入比"] = a["业务管理费"]/a["营收"]*100
    a["信用成本"] = a["减值损失"]/((a["贷款"]+a["贷款"].shift(1))/2)*100
    a["逾期率"] = a["逾期贷款"]/a["贷款"]*100
    a["逾期不良比"] = a["逾期贷款"]/a["不良余额"]
    a["拨贷比"] = a["LOAN_PROVISION_RATIO"]
    a["有效税率"] = a["减:所得税"]/a["利润总额"]*100
    a["EPS"] = a["PARENTNETPROFIT"]/a["TOTAL_SHARE"]
    a["总股本"] = a["TOTAL_SHARE"]/1e8
    a["股息"] = 0.0
    div = pd.read_csv(os.path.join(D, "div_%s.csv" % code))
    div["除权日"] = pd.to_datetime(div["除权除息日"], errors="coerce")
    div = div.dropna(subset=["除权日"])
    for _, r in div.iterrows():
        fy = r["除权日"].year if r["除权日"].month >= 8 else r["除权日"].year - 1
        sel = a["年"] == fy
        a.loc[sel, "股息"] = a.loc[sel, "股息"] + r["派息"]/10
    a["分红率"] = a["股息"]/a["EPS"]*100
    out[name] = a
    a.to_csv(os.path.join(D, "annual_%s.csv" % code), index=False, encoding="utf-8-sig")

for name, a in out.items():
    print("="*25, name)
    cols = ["年","总资产","总资产YoY","贷款","贷款YoY","存款","存款YoY","营收","营收YoY","净利","净利YoY",
            "利息净收入","手续费净收入","其他非息","NET_INTEREST_MARGIN","NET_INTEREST_SPREAD","成本收入比",
            "信用成本","NONPERLOAN","BLDKBBL","拨贷比","逾期率","逾期不良比","ROEJQ","ZZCJLL",
            "NEWCAPITALADER","FIRST_ADEQUACY_RATIO","LTDRR","有效税率","EPS","股息","分红率","BPS","总股本"]
    print(a[cols].round(2).to_string(index=False))

print("\n" + "="*20, "半年度")
for name, code in BANKS.items():
    m = load(code); h = m[m["月"] == 6].set_index("年")
    for y in [2022, 2023, 2024, 2025, 2026]:
        if y in h.index:
            r = h.loc[y]
            print("%s %dH1 营收%.1f 净利%.1f 总资产%.0f 贷款%.0f 存款%.0f NIM%.2f 不良%.2f 拨备%.0f 资本%.2f 核心%.2f 成本收入%.2f ROE%.2f BPS%.2f" % (
                name, y, r["TOTALOPERATEREVE"]/1e8, r["PARENTNETPROFIT"]/1e8, r["TOTAL_ASSETS_PK"]/1e8,
                r["GROSSLOANS"]/1e8, r["TOTALDEPOSITS"]/1e8, r["NET_INTEREST_MARGIN"] or np.nan, r["NONPERLOAN"],
                r["BLDKBBL"], r["NEWCAPITALADER"], r["FIRST_ADEQUACY_RATIO"], r["REVENUE_RATIO"], r["ROEJQ"], r["BPS"]))
