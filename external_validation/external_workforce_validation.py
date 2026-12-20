# -*- coding: utf-8 -*-
"""External validation of the supply composite against WHO physiotherapist density.

Inputs (downloaded 20 December 2026 from public APIs)
-----------------------------------------------------
hwf21.json                 WHO GHO HWF_0021, physiotherapists (number), all countries/years
GHED_CHEGDP_SHA2011.json   WHO GHO, current health expenditure (% of GDP)
GHED_GGHE-DGDP_SHA2011.json WHO GHO, domestic general government health expenditure (% of GDP)
UHC_INDEX_REPORTED.json    WHO GHO, UHC service coverage index (SDG 3.8.1)
wb_pop.json                World Bank WDI SP.POP.TOTL (population)
wb_gdppc.json              World Bank WDI NY.GDP.PCAP.CD (GDP per capita, current US$)

Outputs
-------
external_pt_cross_2023.csv       85 countries with a 2023 physiotherapist series
external_pt_panel_2010_2023.csv  country-years 2010-2023 (4-series overlap)
table_s9_external_validation.csv      formatted Table S9 (85 rows)
table_s10_rank_intervals.csv          formatted Table S10 (15 countries x 14 specifications)
table_s7_workforce_costing.csv        formatted Table S7 with the expanded WHO series
validation_results.json               all statistics written into the manuscript / ESM
validation_report.md                  human-readable summary
"""
import json
import math
import os

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # deposit root
INPUTS = os.path.join(HERE, "inputs")             # raw WHO GHO / World Bank extracts and GBD tables
DEP_GAP = os.path.join(ROOT, "data", "gap_yearly_15.csv")
GBD_S = os.path.join(INPUTS, "IHME-GBD_2023_DATA-2a9ffd8c-1.csv")
GBD_3 = os.path.join(INPUTS, "IHME-GBD_2023_DATA-570cf9eb-1.csv")


def load_gho(fn):
    out = {}
    for x in json.load(open(os.path.join(INPUTS, fn)))["value"]:
        iso, y, v = x.get("SpatialDim"), x.get("TimeDim"), x.get("NumericValue")
        if x.get("SpatialDimType") != "COUNTRY" or not iso or not y or v is None:
            continue
        out[(iso, int(y))] = float(v)
    return out


def load_wb(fn):
    rows = json.load(open(os.path.join(INPUTS, fn)))[1]
    out, names = {}, {}
    for r in rows:
        if r["value"] is None:
            continue
        iso, y = r["countryiso3code"], int(r["date"])
        out[(iso, y)] = float(r["value"])
        c = r.get("country")
        names[iso] = c.get("value") if isinstance(c, dict) else (c or iso)
    return out, names


def main():
    hw = load_gho("hwf21.json")
    che = load_gho("GHED_CHEGDP_SHA2011.json")
    gg = load_gho("GHED_GGHE-DGDP_SHA2011.json")
    uhc = load_gho("UHC_INDEX_REPORTED.json")
    pop, names = load_wb("wb_pop.json")
    gdppc_raw = json.load(open(os.path.join(INPUTS, "wb_gdppc.json")))["gdppc"]
    gdppc = {(k.split("|")[0], int(k.split("|")[1])): v for k, v in gdppc_raw.items()}

    rows = []
    for (iso, y), v in hw.items():
        key = (iso, y)
        if key in pop and key in che and key in gg and key in uhc and key in gdppc:
            rows.append((iso, y, v / pop[key] * 1e5, che[key], gg[key], uhc[key], gdppc[key], pop[key]))
    df = pd.DataFrame(rows, columns=["iso", "year", "pt", "che", "gg", "uhc", "gdp", "pop"])

    # ---- cross-sections -------------------------------------------------
    def cross(year):
        d = df[df.year == year].copy()
        for c in ["che", "gg", "uhc"]:
            d[c + "_z"] = (d[c] - d[c].mean()) / d[c].std(ddof=1)
        d["S"] = d[["che_z", "gg_z", "uhc_z"]].mean(axis=1)
        d["lg"] = np.log(d.gdp)
        d["name"] = d.iso.map(names)
        return d

    def resid(x, z):
        Z = np.column_stack([np.ones(len(z)), z])
        b = np.linalg.lstsq(Z, x, rcond=None)[0]
        return x - Z @ b

    res = {}
    for y in [2023, 2022, 2020]:
        d = cross(y)
        r, p = stats.pearsonr(d.S, d.pt)
        rs, ps = stats.spearmanr(d.S, d.pt)
        rp, pp = stats.pearsonr(resid(d.S.values, d.lg.values), resid(d.pt.values, d.lg.values))
        rsp, psp = stats.pearsonr(resid(d.S.rank().values, d.lg.rank().values),
                                  resid(d.pt.rank().values, d.lg.rank().values))
        res[str(y)] = dict(n=int(len(d)), pearson=round(float(r), 3), pearson_p=float(p),
                           spearman=round(float(rs), 3), spearman_p=float(ps),
                           partial_r=round(float(rp), 3), partial_r_p=float(pp),
                           partial_rho=round(float(rsp), 3), partial_rho_p=float(psp),
                           pt_median=round(float(d.pt.median()), 1),
                           pt_min=round(float(d.pt.min()), 2), pt_max=round(float(d.pt.max()), 1))

    # ---- panel, demeaned ------------------------------------------------
    dp = df[(df.year >= 2010) & (df.year <= 2023)].copy()
    for c in ["che", "gg", "uhc"]:
        dp[c + "_z"] = (dp[c] - dp[c].mean()) / dp[c].std(ddof=1)
    dp["S"] = dp[["che_z", "gg_z", "uhc_z"]].mean(axis=1)
    dp = dp[dp.groupby("iso")["pt"].transform("count") >= 2].copy()
    dp["S_w"] = dp.S - dp.groupby("iso").S.transform("mean")
    dp["pt_w"] = dp.pt - dp.groupby("iso").pt.transform("mean")
    r, p = stats.pearsonr(dp.S_w, dp.pt_w)
    rs, ps = stats.spearmanr(dp.S_w, dp.pt_w)
    res["panel"] = dict(n_rows=int(len(dp)), n_countries=int(dp.iso.nunique()),
                        pearson=round(float(r), 3), pearson_p=float(p),
                        spearman=round(float(rs), 3), spearman_p=float(ps))

    # ---- Table S9: 2023 cross-section ----------------------------------
    d23 = cross(2023).sort_values("pt", ascending=False).reset_index(drop=True)
    t9 = pd.DataFrame({
        "Country": d23["name"],
        "ISO3": d23["iso"],
        "PT density per 100,000 (2023)": d23.pt.round(1),
        "CHE (% GDP)": d23.che.round(2),
        "GGHE (% GDP)": d23.gg.round(2),
        "UHC index": d23.uhc.round(0).astype(int),
        "S index (z)": d23.S.round(2),
        "GDP per capita (US$)": d23.gdp.round(0).astype(int),
    })
    t9.to_csv(os.path.join(HERE, "table_s9_external_validation.csv"), index=False, encoding="utf-8-sig")
    d23.drop(columns=["name"]).to_csv(os.path.join(HERE, "external_pt_cross_2023.csv"), index=False)
    dp.to_csv(os.path.join(HERE, "external_pt_panel_2010_2023.csv"), index=False)

    # ---- rank intervals (Table S10) ------------------------------------
    t10 = rank_intervals()

    # ---- workforce series and costing (Table S7) -----------------------
    t7 = workforce_costing(num=hw, pop=pop)

    json.dump({"cross_sections": {k: v for k, v in res.items() if k != "panel"},
               "panel": res["panel"]},
              open(os.path.join(HERE, "validation_results.json"), "w"), indent=2)

    with open(os.path.join(HERE, "validation_report.md"), "w", encoding="utf-8") as f:
        f.write("# External validation of the supply composite against physiotherapist density\n\n")
        f.write("Source: WHO GHO HWF_0021 (physiotherapists, number) divided by World Bank "
                "population (SP.POP.TOTL); CHE and GGHE shares and UHC index from WHO GHO.\n")
        f.write("S index is the mean of the three cross-sectionally z-standardised components.\n\n")
        f.write("| Cross-section | n countries | Pearson r | Spearman rho | partial r | partial rho |\n|---|---|---|---|---|---|\n")
        for y in ["2023", "2022", "2020"]:
            v = res[y]
            f.write(f"| {y} | {v['n']} | {v['pearson']:.3f} | {v['spearman']:.3f} | {v['partial_r']:.3f} | {v['partial_rho']:.3f} |\n")
        p = res["panel"]
        f.write(f"\nPanel 2010-2023, within-country demeaned: {p['n_rows']} country-years, "
                f"{p['n_countries']} countries; Pearson {p['pearson']:.3f}; Spearman {p['spearman']:.3f}.\n\n")
        f.write("Partial correlations control log GDP per capita (current US$), residualised Pearson and Spearman.\n")
    print("wrote external validation outputs; n2023 =", res["2023"]["n"])
    print(json.dumps(res, indent=1)[:1500])
    print(t7.to_string(index=False))
    print(t10.to_string(index=False))


def rank_intervals():
    """Rank interval across 14 specifications, by layer (Table S10)."""
    LOC = {"美利坚合众国": "US", "英国": "GB", "日本": "JP", "大韩民国": "KR", "中国": "CN",
           "文莱达鲁萨兰国": "BN", "柬埔寨": "KH", "印度尼西亚": "ID", "老挝人民民主共和国": "LA",
           "马来西亚": "MY", "缅甸": "MM", "菲律宾": "PH", "新加坡": "SG", "泰国": "TH", "越南": "VN"}
    NAME = {"US": "United States", "GB": "United Kingdom", "JP": "Japan", "KR": "Korea",
            "CN": "China", "BN": "Brunei", "KH": "Cambodia", "ID": "Indonesia", "LA": "Laos",
            "MY": "Malaysia", "MM": "Myanmar", "PH": "Philippines", "SG": "Singapore",
            "TH": "Thailand", "VN": "Vietnam"}

    def mm(s):
        return (s - s.min()) / (s.max() - s.min())

    def z(s):
        return (s - s.mean()) / s.std(ddof=0)

    g = pd.read_csv(DEP_GAP)
    s = pd.read_csv(GBD_S)
    s = s[(s.metric_name == "率") & (s.age_name == "全部") & (s.sex_name == "合计")]
    s["country"] = s.location_name.map(LOC)
    sw = s.pivot_table(index=["country", "year"], columns="measure_name", values="val").reset_index()
    sw = sw.rename(columns={"伤残调整生命年": "daly", "伤残损失生命年": "yld", "发病率": "inc"})
    t3 = pd.read_csv(GBD_3)
    t3["country"] = t3.location_name.map(LOC)
    t3["cause"] = t3.cause_name.map({"糖尿病": "DM", "心血管疾病": "CVD", "非传染性疾病": "NCD"})
    cw = t3.pivot_table(index=["country", "year"], columns="cause", values="val").reset_index()
    df = g.merge(sw[["country", "year", "daly", "yld", "inc"]], on=["country", "year"]).merge(
        cw, on=["country", "year"])
    assert len(df) == 210

    df["Dn"] = mm(df["daly"])
    df["gap"] = df["Dn"] - df["S_norm"]

    specs = {}

    def add(n, d):
        specs[n] = (d.groupby("country")["gap"].mean(), d[d.year == 2023].set_index("country")["gap"])

    add("base", df.copy())
    for k in ["DM", "CVD", "NCD"]:
        d2 = df.copy(); d2["gap"] = mm(d2[k]) - d2["S_norm"]; add(k, d2)
    for k in ["yld", "inc"]:
        d2 = df.copy(); d2["gap"] = mm(d2[k]) - d2["S_norm"]; add(k, d2)
    SCHEMES = [("W1", .5, .3, .2), ("W2", .2, .5, .3), ("W3", .2, .2, .6), ("W4", .6, .2, .2),
               ("W5", .2, .6, .2), ("W6", .1, .1, .8), ("W7", 0, .5, .5), ("W8", .5, .5, 0)]
    comp = ["supply_che_pct_gdp", "supply_gghe_pct_gdp", "uhc_index"]
    Z = {c: z(df[c]) for c in comp}
    for wid, wc, wg, wu in SCHEMES:
        Sn = mm(wc * Z[comp[0]] + wg * Z[comp[1]] + wu * Z[comp[2]])
        d2 = df[["country", "year"]].copy(); d2["gap"] = (df["Dn"] - Sn).values; add(wid, d2)

    wkeys = ["base", "W1", "W2", "W3", "W4", "W5", "W6", "W7", "W8"]
    dkeys = ["base", "DM", "CVD", "NCD", "yld", "inc"]
    rows = []
    for c in NAME:
        rA = {n: int(a.rank(ascending=False, method="min")[c]) for n, (m, a) in specs.items()}
        rM = {n: int(m.rank(ascending=False, method="min")[c]) for n, (m, a) in specs.items()}
        rows.append({
            "Country": NAME[c],
            "Anchor rank 2023": rA["base"],
            "Anchor, 9 weight schemes": f"{min(rA[k] for k in wkeys)}-{max(rA[k] for k in wkeys)}",
            "Anchor, 6 cause/metric specs": f"{min(rA[k] for k in dkeys)}-{max(rA[k] for k in dkeys)}",
            "Anchor, 14 specs": f"{min(rA.values())}-{max(rA.values())}",
            "Mean rank": rM["base"],
            "Mean, 14 specs": f"{min(rM.values())}-{max(rM.values())}",
        })
    out = pd.DataFrame(rows).sort_values("Anchor rank 2023").reset_index(drop=True)
    out.to_csv(os.path.join(HERE, "table_s10_rank_intervals.csv"), index=False, encoding="utf-8-sig")
    return out


def workforce_costing(num, pop):
    """Table S7: 2023 physiotherapist density, shortfall to the US benchmark and budget rule.

    Six of the 15 economies report a 2023 value; Japan's latest reported value
    is 2011 (48.2) and is flagged without a 2023 estimate or costing.
    """
    P15 = {"BRN": "Brunei", "KHM": "Cambodia", "CHN": "China", "IDN": "Indonesia", "LAO": "Laos",
           "MYS": "Malaysia", "MMR": "Myanmar", "PHL": "Philippines", "SGP": "Singapore",
           "THA": "Thailand", "VNM": "Vietnam", "JPN": "Japan", "KOR": "Korea",
           "GBR": "United Kingdom", "USA": "United States"}
    gap = pd.read_csv(os.path.join(INPUTS, "08a_main_table.csv"))
    gmap = dict(zip(gap["name"], gap["Gap"]))
    us = num[("USA", 2023)] / pop[("USA", 2023)] * 1e5
    rows = []
    for iso, nm in P15.items():
        g = float(gmap[nm])
        if (iso, 2023) in num and (iso, 2023) in pop:
            dens = num[(iso, 2023)] / pop[(iso, 2023)] * 1e5
            popn = pop[(iso, 2023)]
            need = max(0.0, us - dens) * popn / 1e5
            cost = need * 85000 / 1e9
            if need == 0:
                budget, status = 0.0, "At or above benchmark"
            elif g <= 0:
                budget, status = 0.0, "Negative gap; no allocation"
            else:
                budget, status = cost, "Priority; costable"
            rows.append(dict(Country=nm, dens=round(dens, 1), gap=round(g, 3),
                             need=int(round(need)), budget_bn=round(budget, 2),
                             status=status))
        elif iso == "JPN" and (iso, 2011) in num:
            dens11 = num[(iso, 2011)] / pop[(iso, 2011)] * 1e5
            rows.append(dict(Country=nm, dens=f"{dens11:.1f} (2011)", gap=round(g, 3),
                             need="Not costed", budget_bn="Not costed",
                             status="No 2023 value; latest 2011"))
        else:
            rows.append(dict(Country=nm, dens="Not reported", gap=round(g, 3),
                             need="Not costed", budget_bn="Not costed",
                             status="No 2023 value"))
    t7 = pd.DataFrame(rows).sort_values("gap", ascending=False).reset_index(drop=True)
    t7["gap"] = t7["gap"].map(lambda v: f"{v:+.3f}")
    t7.to_csv(os.path.join(HERE, "table_s7_workforce_costing.csv"), index=False, encoding="utf-8-sig")
    print("US benchmark", round(us, 2))
    return t7


if __name__ == "__main__":
    main()
