# -*- coding: utf-8 -*-
"""对比分析 + 三情景盈利预测 + 同业估值。输出 forecast.csv / peers_clean.csv。"""
import pandas as pd, numpy as np, os, json
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(BASE, "data")
pd.set_option("display.width", 320); pd.set_option("display.max_columns", 90)

BANKS = {"成都银行": "601838", "青岛银行": "002948"}
PRICE = {"成都银行": 18.98, "青岛银行": 5.86}
SHARES = {"成都银行": 42.384, "青岛银行": 58.2}
DIV25 = {"成都银行": 0.921, "青岛银行": 0.180}

def load(code):
    f = pd.read_csv(os.path.join(D, "f10_%s.csv" % code)); f["dt"] = pd.to_datetime(f["REPORT_DATE"])
    f = f.sort_values("dt").drop_duplicates("dt")
    inc = pd.read_csv(os.path.join(D, "income_%s.csv" % code))
    inc["dt"] = pd.to_datetime(inc["报告日"].astype(str).str.replace(r"\.0$", "", regex=True), format="%Y%m%d")
    inc = inc.sort_values("dt").drop_duplicates("dt", keep="last")
    m = f.merge(inc[["dt","营业收入","净利息收入","手续费及佣金净收入","业务及管理费用","信用减值损失",
                     "资产减值损失","利润总额","减:所得税"]], on="dt", how="left")
    m["减值"] = m["信用减值损失"].fillna(m["资产减值损失"])
    for c in ["营业收入","净利息收入","手续费及佣金净收入","业务及管理费用","减值","利润总额","减:所得税"]:
        m[c] = pd.to_numeric(m[c], errors="coerce")
    m["年"] = m["dt"].dt.year; m["月"] = m["dt"].dt.month
    return m

data = {}
for name, code in BANKS.items():
    m = load(code)
    data[name] = {"hy": m[m["月"] == 6].set_index("年"), "fy": m[m["月"] == 12].set_index("年")}

# ---------------- 三情景假设 ----------------
# g: 总资产增速; nim: 净息差(%); fee0/oth0: 2026E 手续费/其他非息(亿); cir: 成本收入比; imp: 减值损失(亿); tax: 所得税率; payout: 分红率
ASSUME = {
 "成都银行": {
  "bear": dict(g=[0.075,0.055,0.045], nim=[1.63,1.58,1.54], fee0=4.5, fee_g=-0.03, oth0=17.0, oth_g=0.00,
               cir=[0.240,0.245,0.250], imp=[31.0,36.0,41.0], tax=0.150, payout=0.30),
  "base": dict(g=[0.087,0.075,0.070], nim=[1.655,1.63,1.62], fee0=4.7, fee_g=0.05, oth0=19.0, oth_g=0.05,
               cir=[0.235,0.232,0.230], imp=[30.0,31.5,33.0], tax=0.148, payout=0.30),
  "bull": dict(g=[0.095,0.090,0.085], nim=[1.67,1.66,1.65], fee0=5.0, fee_g=0.08, oth0=21.0, oth_g=0.08,
               cir=[0.232,0.225,0.220], imp=[28.0,27.0,26.0], tax=0.148, payout=0.30),
 },
 "青岛银行": {
  "bear": dict(g=[0.125,0.090,0.080], nim=[1.60,1.53,1.48], fee0=17.5, fee_g=0.02, oth0=17.0, oth_g=-0.02,
               cir=[0.308,0.315,0.320], imp=[40.0,44.0,48.0], tax=0.180, payout=0.22),
  "base": dict(g=[0.145,0.115,0.100], nim=[1.63,1.60,1.58], fee0=19.2, fee_g=0.10, oth0=18.8, oth_g=0.02,
               cir=[0.300,0.293,0.289], imp=[38.5,40.5,43.0], tax=0.175, payout=0.22),
  "bull": dict(g=[0.155,0.130,0.115], nim=[1.645,1.63,1.62], fee0=20.0, fee_g=0.15, oth0=20.0, oth_g=0.05,
               cir=[0.294,0.283,0.274], imp=[37.0,37.0,38.0], tax=0.170, payout=0.22),
 },
}
EA = {"成都银行": 0.95, "青岛银行": 0.89}

def project(name, sc):
    a = ASSUME[name][sc]; fy25 = data[name]["fy"].loc[2025]
    assets = fy25["TOTAL_ASSETS_PK"]/1e8; equity = fy25["BPS"]*SHARES[name]
    fee, oth = a["fee0"], a["oth0"]; rows = []
    for i, y in enumerate([2026, 2027, 2028]):
        a_new = assets*(1+a["g"][i]); avg = (assets+a_new)/2
        nii = avg*EA[name]*a["nim"][i]/100
        rev = nii+fee+oth
        opex = rev*a["cir"][i]
        pbt = rev-opex-a["imp"][i]
        np_ = pbt*(1-a["tax"])
        eq_end = equity + np_*(1-a["payout"])
        roe = np_/((equity+eq_end)/2)*100
        dps = np_*a["payout"]/SHARES[name]
        rows.append(dict(年=y, 总资产=round(a_new), 营收=round(rev,1), 营收YoY=round((rev/(rows[-1]["营收"] if rows else fy25["TOTALOPERATEREVE"]/1e8)-1)*100,1),
                         净利=round(np_,1), 净利YoY=round((np_/(rows[-1]["净利"] if rows else fy25["PARENTNETPROFIT"]/1e8)-1)*100,1),
                         ROE=round(roe,1), EPS=round(np_/SHARES[name],2), DPS=round(dps,3),
                         BPS=round(eq_end/SHARES[name],2), 股息率=round(dps/PRICE[name]*100,2), PB=round(PRICE[name]/(eq_end/SHARES[name]),2)))
        assets, equity, fee, oth = a_new, eq_end, fee*(1+a["fee_g"]), oth*(1+a["oth_g"])
    return pd.DataFrame(rows)

allfc = []
for name in BANKS:
    for sc in ["bear","base","bull"]:
        t = project(name, sc); t["银行"] = name; t["情景"] = sc; allfc.append(t)
fc = pd.concat(allfc)
fc.to_csv(os.path.join(D, "forecast_scenarios.csv"), index=False, encoding="utf-8-sig")
for name in BANKS:
    print("="*20, name)
    print(fc[fc.银行 == name].to_string(index=False))

# ---------------- 同业对比 ----------------
peers = pd.concat([pd.read_csv(os.path.join(D,"peers_f10.csv")), pd.read_csv(os.path.join(D,"peers_extra.csv"))],
                  ignore_index=True).drop_duplicates("SECURITY_CODE")
spot = pd.read_csv(os.path.join(D,"spot_all.csv"))
spot["代码"] = spot["代码"].astype(str).str.zfill(6)
peers["code"] = peers["SECURITY_CODE"].astype(str).str.zfill(6)
p = peers.merge(spot[["代码","最新价","市盈率-动态","市净率","总市值"]], left_on="code", right_on="代码", how="left")
p["ROE"] = p["ROEJQ"]; p["不良率"] = p["NONPERLOAN"]; p["拨备覆盖率"] = p["BLDKBBL"]
p["净息差"] = p["NET_INTEREST_MARGIN"]; p["成本收入比"] = p["REVENUE_RATIO"]
p["资本充足率"] = p["NEWCAPITALADER"]; p["营收增速"] = p["TOTALOPERATEREVETZ"]; p["净利增速"] = p["PARENTNETPROFITTZ"]
cols = ["SECURITY_NAME_ABBR","code","ROE","不良率","拨备覆盖率","净息差","成本收入比","资本充足率","营收增速","净利增速","最新价","市净率","市盈率-动态","总市值"]
p[cols].to_csv(os.path.join(D,"peers_clean.csv"), index=False, encoding="utf-8-sig")
print("\n同业（2025年报 + 2026-10-21 行情）")
print(p[cols].sort_values("ROE", ascending=False).round(2).to_string(index=False))
