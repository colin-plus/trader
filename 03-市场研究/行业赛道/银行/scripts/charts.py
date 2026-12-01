# -*- coding: utf-8 -*-
"""生成对比图表（PNG）。"""
import pandas as pd, numpy as np, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
plt.rcParams["font.sans-serif"] = ["Hiragino Sans GB", "Arial Unicode MS", "Songti SC"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 140

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(BASE, "data"); C = os.path.join(BASE, "charts")
os.makedirs(C, exist_ok=True)
C1, C2 = "#1f4e79", "#e67e22"
GRAY = "#888888"

ann = {"成都银行": pd.read_csv(os.path.join(D,"annual_601838.csv")),
       "青岛银行": pd.read_csv(os.path.join(D,"annual_002948.csv"))}
f10 = {"成都银行": pd.read_csv(os.path.join(D,"f10_601838.csv")),
       "青岛银行": pd.read_csv(os.path.join(D,"f10_002948.csv"))}
for k in f10:
    f10[k]["dt"] = pd.to_datetime(f10[k]["REPORT_DATE"])
fc = pd.read_csv(os.path.join(D,"forecast_scenarios.csv"))

def hy(name, y=2026):
    f = f10[name]; r = f[(f.dt.dt.year==y) & (f.dt.dt.month==6)].iloc[0]; return r

def style(ax, title):
    ax.set_title(title, fontsize=11, fontweight="bold", pad=8)
    ax.grid(True, color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ["top","right"]: ax.spines[s].set_visible(False)

# ---------- 图1 规模与增长 ----------
years = list(range(2019, 2026))
fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
for ax, (col, title, unit) in zip(axes, [("总资产","总资产规模","亿元"),("贷款","贷款总额","亿元"),("存款","存款总额","亿元")]):
    x = np.arange(len(years)); w = 0.38
    for i, name in enumerate(["成都银行","青岛银行"]):
        a = ann[name].set_index("年")
        vals = [a.loc[y, col]/1e4 for y in years]   # 万亿
        ax.bar(x + (i-0.5)*w, vals, w, label=name, color=[C1,C2][i], alpha=0.9)
        ax.set_xticks(x); ax.set_xticklabels(years, fontsize=9)
        ax.set_ylabel("万亿元"); style(ax, title)
    ax.legend(fontsize=8, frameon=False)
fig.suptitle("规模：成都 1.40 万亿 vs 青岛 0.81 万亿；但 2025 增速已反转为青岛 18.1% > 成都 11.9%", fontsize=12, fontweight="bold")
plt.tight_layout(rect=[0,0,1,0.93]); plt.savefig(os.path.join(C,"fig1_规模.png"), bbox_inches="tight"); plt.close()

# ---------- 图2 盈利 ----------
fig, axes = plt.subplots(2, 2, figsize=(13, 8))
a = {n: ann[n].set_index("年") for n in ann}
ax = axes[0,0]
x = np.arange(len(years)); w=0.38
for i,name in enumerate(["成都银行","青岛银行"]):
    ax.bar(x+(i-0.5)*w, [a[name].loc[y,"营收"] for y in years], w, label=name, color=[C1,C2][i])
ax.set_xticks(x); ax.set_xticklabels(years, fontsize=9); ax.set_ylabel("亿元"); ax.legend(frameon=False, fontsize=8); style(ax,"营业收入")
ax = axes[0,1]
for i,name in enumerate(["成都银行","青岛银行"]):
    ax.bar(x+(i-0.5)*w, [a[name].loc[y,"净利"] for y in years], w, label=name, color=[C1,C2][i])
ax.set_xticks(x); ax.set_xticklabels(years, fontsize=9); ax.set_ylabel("亿元"); ax.legend(frameon=False, fontsize=8); style(ax,"归母净利润")
ax = axes[1,0]
for i,name in enumerate(["成都银行","青岛银行"]):
    ax.plot(years, [a[name].loc[y,"净利YoY"] for y in years], "-o", color=[C1,C2][i], label=name, lw=2, ms=4)
    ax.plot(years, [a[name].loc[y,"营收YoY"] for y in years], "--s", color=[C1,C2][i], alpha=.55, lw=1.2, ms=3)
ax.axhline(0, color=GRAY, lw=.8); ax.set_xticks(years); ax.set_ylabel("%")
ax.legend(["成都·净利","青岛·净利","成都·营收","青岛·营收"], fontsize=7, ncol=2, frameon=False); style(ax,"增速：实线净利 / 虚线营收")
ax = axes[1,1]
for i,name in enumerate(["成都银行","青岛银行"]):
    ax.plot(years, [a[name].loc[y,"ROEJQ"] for y in years], "-o", color=[C1,C2][i], label=name, lw=2, ms=4)
ax.set_xticks(years); ax.set_ylabel("%"); ax.legend(frameon=False, fontsize=8); style(ax,"加权 ROE")
fig.suptitle("盈利：成都银行 ROE 更高但在下台阶，青岛银行利润增速 3 年翻倍（20%+）", fontsize=12, fontweight="bold")
plt.tight_layout(rect=[0,0,1,0.94]); plt.savefig(os.path.join(C,"fig2_盈利.png"), bbox_inches="tight"); plt.close()

# ---------- 图3 息差与信用成本 ----------
fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
ax = axes[0]
for i,name in enumerate(["成都银行","青岛银行"]):
    v = [a[name].loc[y,"NET_INTEREST_MARGIN"] for y in years]
    ax.plot(years, v, "-o", color=[C1,C2][i], label=name, lw=2, ms=4)
    ax.plot([2026],[hy(name)["NET_INTEREST_MARGIN"]], "o", color=[C1,C2][i], ms=7, mfc="white", mew=2)
ax.set_xticks(years+[2026]); ax.set_xticklabels([str(y) for y in years]+["26H1"], fontsize=8); ax.set_ylabel("%")
ax.legend(frameon=False, fontsize=8); style(ax,"净息差（空心点=2026H1）")
ax = axes[1]
for i,name in enumerate(["成都银行","青岛银行"]):
    ax.plot(years, [a[name].loc[y,"信用成本"] for y in years], "-o", color=[C1,C2][i], label=name, lw=2, ms=4)
ax.set_xticks(years); ax.set_ylabel("%"); ax.legend(frameon=False, fontsize=8); style(ax,"信用成本（减值/平均贷款）")
ax = axes[2]
for i,name in enumerate(["成都银行","青岛银行"]):
    ax.plot(years, [a[name].loc[y,"成本收入比"] for y in years], "-o", color=[C1,C2][i], label=name, lw=2, ms=4)
ax.set_xticks(years); ax.set_ylabel("%"); ax.legend(frameon=False, fontsize=8); style(ax,"成本收入比")
fig.suptitle("息差与效率：成都息差 2026H1 触底回升，青岛仍在下降通道；青岛信用成本 5 年降 70bp 是利润主引擎", fontsize=11.5, fontweight="bold")
plt.tight_layout(rect=[0,0,1,0.92]); plt.savefig(os.path.join(C,"fig3_息差效率.png"), bbox_inches="tight"); plt.close()

# ---------- 图4 资产质量 ----------
fig, axes = plt.subplots(1, 3, figsize=(15, 4.6))
ax = axes[0]
for i,name in enumerate(["成都银行","青岛银行"]):
    ax.plot(years, [a[name].loc[y,"NONPERLOAN"] for y in years], "-o", color=[C1,C2][i], label=name, lw=2, ms=4)
ax.set_xticks(years); ax.set_ylabel("%"); ax.legend(frameon=False, fontsize=8); style(ax,"不良贷款率")
ax = axes[1]
for i,name in enumerate(["成都银行","青岛银行"]):
    ax.plot(years, [a[name].loc[y,"BLDKBBL"] for y in years], "-o", color=[C1,C2][i], label=name, lw=2, ms=4)
ax.set_xticks(years); ax.set_ylabel("%"); ax.legend(frameon=False, fontsize=8); style(ax,"拨备覆盖率")
ax = axes[2]
for i,name in enumerate(["成都银行","青岛银行"]):
    ax.plot(years, [a[name].loc[y,"逾期率"] for y in years], "-o", color=[C1,C2][i], label=name, lw=2, ms=4)
ax.set_xticks(years); ax.set_ylabel("%"); ax.legend(frameon=False, fontsize=8); style(ax,"逾期贷款率")
fig.suptitle("资产质量：成都 0.68% 不良 + 426% 拨备是「天花板级」，青岛从 1.68% 修复到 0.95%、拨备补到 312%", fontsize=11.5, fontweight="bold")
plt.tight_layout(rect=[0,0,1,0.92]); plt.savefig(os.path.join(C,"fig4_资产质量.png"), bbox_inches="tight"); plt.close()

# ---------- 图5 估值 ----------
fig, axes = plt.subplots(2, 2, figsize=(13, 8))
ax = axes[0,0]
for i,(name,code) in enumerate([("成都银行","601838"),("青岛银行","002948")]):
    h = pd.read_csv(os.path.join(D,"price_%s_qfq.csv"%code)); h["日期"]=pd.to_datetime(h["日期"])
    h = h[h.日期>=pd.Timestamp("2024-01-01")]
    ax.plot(h["日期"], h["收盘"]/h["收盘"].iloc[0]*100, color=[C1,C2][i], lw=1.5, label=name)
ax.set_ylabel("2024-01-01=100"); ax.legend(frameon=False, fontsize=8); style(ax,"前复权股价走势（含分红再投）")
ax = axes[0,1]
for i,(name,code) in enumerate([("成都银行","601838"),("青岛银行","002948")]):
    h = pd.read_csv(os.path.join(D,"price_%s_raw.csv"%code)); h["日期"]=pd.to_datetime(h["日期"])
    f = f10[name].copy(); f["dt"]=pd.to_datetime(f["REPORT_DATE"]); f=f.sort_values("dt")
    h = h[h.日期>=pd.Timestamp("2020-01-01")].copy()
    h["bps"] = h["日期"].apply(lambda d: f[f.dt<=d]["BPS"].iloc[-1] if len(f[f.dt<=d]) else np.nan)
    h["pb"] = h["收盘"]/h["bps"]
    ax.plot(h["日期"], h["pb"], color=[C1,C2][i], lw=1.3, label=name)
ax.axhline(1.0, color=GRAY, ls="--", lw=.8)
ax.scatter([pd.Timestamp("2026-10-21")]*2, [18.98/21.76, 5.86/7.51], color=[C1,C2], s=60, zorder=5, edgecolor="white")
ax.annotate("当前 0.87", (pd.Timestamp("2026-10-21"), 18.98/21.76), textcoords="offset points", xytext=(-52,4), fontsize=8, color=C1)
ax.annotate("当前 0.78", (pd.Timestamp("2026-10-21"), 5.86/7.51), textcoords="offset points", xytext=(-52,-12), fontsize=8, color=C2)
ax.set_ylabel("倍"); ax.legend(frameon=False, fontsize=8); style(ax,"PB（MRQ）：当前 0.87 / 0.78，均破净")
ax = axes[1,0]
p = pd.read_csv(os.path.join(D,"peers_clean.csv"))
p = p[~p.SECURITY_NAME_ABBR.isin(["浦发银行"])]
ax.scatter(p["ROE"], p["市净率"], s=42, color="#9bb7d4", edgecolor="#4a6d8c", zorder=2)
OFF = {"成都银行":(8,6),"青岛银行":(8,-12),"杭州银行":(-52,8),"宁波银行":(8,2),"江苏银行":(8,-12),"常熟银行":(8,-12)}
for _, r in p.iterrows():
    nm = r["SECURITY_NAME_ABBR"]
    if nm in OFF:
        c = C1 if nm=="成都银行" else (C2 if nm=="青岛银行" else "#4a6d8c")
        ax.scatter(r["ROE"], r["市净率"], s=110 if nm in ["成都银行","青岛银行"] else 55, color=c, zorder=3)
        ax.annotate(nm, (r["ROE"], r["市净率"]), textcoords="offset points", xytext=OFF[nm], fontsize=9,
                    color=c if nm in ["成都银行","青岛银行"] else "#333")
z = np.polyfit(p["ROE"], p["市净率"], 1); xs = np.linspace(p["ROE"].min(), p["ROE"].max(), 50)
ax.plot(xs, np.polyval(z, xs), "--", color=GRAY, lw=1)
ax.set_xlabel("2025 加权 ROE (%)"); ax.set_ylabel("PB (倍)"); style(ax,"同业：ROE–PB 定价（22 家上市银行）")
ax = axes[1,1]
names = ["成都银行","青岛银行"]; yld = [0.921/18.98*100, 0.180/5.86*100]; pe = [5.83, 4.71]
xx = np.arange(2)
bar = ax.bar(xx-0.2, yld, 0.36, color=[C1,C2], label="股息率(2025分红)")
ax2 = ax.twinx(); ax2.bar(xx+0.2, pe, 0.36, color=[C1,C2], alpha=.45, label="PE(动)")
for i,v in enumerate(yld): ax.text(i-0.2, v+0.08, f"{v:.2f}%", ha="center", fontsize=9)
for i,v in enumerate(pe): ax2.text(i+0.2, v+0.1, f"{v:.2f}x", ha="center", fontsize=9)
ax.set_xticks(xx); ax.set_xticklabels(names); ax.set_ylabel("股息率 %"); ax2.set_ylabel("PE 倍")
style(ax,"估值：成都股息率 4.85% vs 青岛 3.07%")
fig.suptitle("估值：成都 PB 已高于青岛，但股息率、ROE、拨备厚度均占优——市场给「确定性」溢价", fontsize=12, fontweight="bold")
plt.tight_layout(rect=[0,0,1,0.95]); plt.savefig(os.path.join(C,"fig5_估值.png"), bbox_inches="tight"); plt.close()

# ---------- 图6 预测 ----------
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
for i,name in enumerate(["成都银行","青岛银行"]):
    ax = axes[0]
    hist = [a[name].loc[y,"净利"] for y in [2021,2022,2023,2024,2025]]
    b = fc[(fc.银行==name)&(fc.情景=="base")]; bl = fc[(fc.银行==name)&(fc.情景=="bull")]; br = fc[(fc.银行==name)&(fc.情景=="bear")]
    xs = [2021,2022,2023,2024,2025,2026,2027,2028]
    ax.plot(xs[:5], hist, "-o", color=[C1,C2][i], lw=2, ms=4)
    ax.fill_between([2025,2026,2027,2028], [hist[-1]]+list(br["净利"]), [hist[-1]]+list(bl["净利"]), color=[C1,C2][i], alpha=.13)
    ax.plot([2025]+list(b["年"]), [hist[-1]]+list(b["净利"]), "--o", color=[C1,C2][i], lw=1.6, ms=4, mfc="white")
ax.set_xticks(xs); ax.set_xlabel("年"); ax.set_ylabel("亿元"); style(ax,"归母净利润：实线=实际，虚线=基准预测，阴影=乐观~悲观区间")
ax = axes[1]
for i,name in enumerate(["成都银行","青岛银行"]):
    ax.plot(years, [a[name].loc[y,"ROEJQ"] for y in years], "-o", color=[C1,C2][i], lw=2, ms=4, label=name+"实际")
    b = fc[(fc.银行==name)&(fc.情景=="base")]
    ax.plot([2025]+list(b["年"]), [a[name].loc[2025,"ROEJQ"]]+list(b["ROE"]), "--o", color=[C1,C2][i], lw=1.5, ms=4, mfc="white")
ax.set_xticks(years+[2026,2027,2028]); ax.set_xticklabels([str(y) for y in years]+["26E","27E","28E"], fontsize=8)
ax.set_ylabel("%"); ax.legend(frameon=False, fontsize=7, ncol=2); style(ax,"ROE：预测成都 15%→14%，青岛 12.7%→15%")
fig.suptitle("预测（基准情景）：2026–2028 成都净利 +5%/+7%/+7%，青岛 +22%/+14%/+11%，ROE 差距将收敛", fontsize=11.5, fontweight="bold")
plt.tight_layout(rect=[0,0,1,0.93]); plt.savefig(os.path.join(C,"fig6_预测.png"), bbox_inches="tight"); plt.close()
print("charts done")
