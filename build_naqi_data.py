"""Naqi Market Intelligence: builds the 18-sheet Excel model Power BI reads + JSON copy for MCP/tools.

All operational figures are realistic synthetic/dummy data modeled after Naqi Water (naqi.sa) products,
13 Saudi administrative regions, and typical Dynamics 365 / after-sales lakehouse dimensions.
Run: python build_naqi_data.py
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import forecast_models as fc  # noqa: E402
import forecast_plus as FP    # noqa: E402

OUT = HERE / "data"
XLSX = OUT / "Naqi_Market_Intelligence_2026.xlsx"
RNG = np.random.default_rng(2026)

SOURCES = {
    "S1": ("Naqi Product Catalog & Public Site (naqi.sa) — product lines & features", "https://www.naqi.sa/"),
    "S2": ("Synthetic Demand Index (monthly 2021-01 to 2026-10) modeled after KSA water seasonality", "https://www.naqi.sa/"),
    "S3": ("Saudi Regional Demographics & Urban Share (GASTAT baseline estimates, 2025/2026)", "https://www.stats.gov.sa/"),
    "S4": ("Synthetic Naqi Business-Line Quarterly Revenue (SAR M, 2021Q3–2026Q2 dummy series)", "https://www.naqi.sa/"),
    "S5": ("After-Sales & Periodic Maintenance SLA Assumptions (6-month filter cycle model)", "https://www.naqi.sa/"),
    "S6": ("Digital Channel & Paid Media Mix (simulated Windsor/CRM attribution model)", "https://www.naqi.sa/"),
    "S7": ("SAMA Fixed Currency Peg (3.75 SAR = 1.00 USD) & Saudi CPI Scenario Assumptions", "https://www.sama.gov.sa/"),
    "S8": ("geoBoundaries SAU ADM1 simplified polygons (CC BY 4.0)", "https://www.geoboundaries.org/"),
}

CATS = {"Water Purifiers": "أجهزة تحلية المياه", "After-Sales & Channels": "قنوات البيع والصيانة"}

# Brand, Arabic, Category, Company, Origin, Color, Shape, Sort
BRANDS = [
    ("Naqi Silver Q", "نقي سيلفر كيو", "Water Purifiers", "Naqi Water Products", "Flagship", "#186F9A", "purifier", 1),
    ("Naqi Black Edition", "نقي بلاك إديشن", "Water Purifiers", "Naqi Water Products", "Premium", "#1E293B", "purifier", 2),
    ("Naqi Digital Plus", "نقي ديجيتال بلاس", "Water Purifiers", "Naqi Water Products", "Smart RO", "#2B93C4", "purifier", 3),
    ("Naqi Self-Fill Dispenser", "برادة نقي ذاتية التعبئة", "Water Purifiers", "Naqi Water Products", "Dispenser", "#E2960E", "dispenser", 4),
    ("Naqi Deiratna", "فلتر مياه ديرتنا", "Water Purifiers", "Naqi Water Products", "Home Value", "#8C7A5B", "purifier", 5),
    ("Naqi App & Web", "تطبيق وموقع نقي", "After-Sales & Channels", "Naqi Digital Commerce", "Direct", "#186F9A", "app", 1),
    ("Periodic Maintenance", "عقود الصيانة الدورية", "After-Sales & Channels", "Naqi Care SLA", "Recurring", "#E2960E", "app", 2),
    ("Telesales & WhatsApp", "المبيعات الهاتفية وواتساب", "After-Sales & Channels", "Naqi CRM Desk", "Inbound", "#168A46", "app", 3),
    ("Snapchat & TikTok Ads", "حملات سناب وتيك توك", "After-Sales & Channels", "Naqi Performance Media", "Paid", "#2B93C4", "app", 4),
    ("Showrooms & B2B", "المعارض ومبيعات الشركات", "After-Sales & Channels", "Naqi Retail & B2B", "Offline", "#526D7A", "app", 5),
]

TREND_ORDER = {
    "purifiers": ["Naqi Silver Q", "Naqi Black Edition", "Naqi Digital Plus", "Naqi Self-Fill Dispenser", "Naqi Deiratna"],
    "channels": ["Naqi App & Web", "Periodic Maintenance", "Telesales & WhatsApp", "Snapchat & TikTok Ads", "Showrooms & B2B"],
}
TREND_CAT = {"purifiers": "Water Purifiers", "channels": "After-Sales & Channels"}

# Quiet executive palette for native Power BI pages (leader ocean blue, rival warm gold, muted blues/slates)
TONE = {
    "Naqi Silver Q": "#186F9A",
    "Naqi Black Edition": "#E2960E",
    "Naqi Digital Plus": "#5EA4C7",
    "Naqi Self-Fill Dispenser": "#9BB6C4",
    "Naqi Deiratna": "#CFDCE4",
    "Naqi App & Web": "#186F9A",
    "Periodic Maintenance": "#E2960E",
    "Telesales & WhatsApp": "#5EA4C7",
    "Snapchat & TikTok Ads": "#9BB6C4",
    "Showrooms & B2B": "#CFDCE4",
}

# Saudi Arabia's 13 administrative regions: code, English, Arabic, macro-region, pop (GASTAT), urban %
GOVS = [
    ("SA-01", "Riyadh", "الرياض", "Central", 8591748, 91.2),
    ("SA-02", "Makkah", "مكة المكرمة", "Western", 8021463, 88.4),
    ("SA-03", "Al Madinah", "المدينة المنورة", "Western", 2389452, 83.1),
    ("SA-04", "Eastern Province", "المنطقة الشرقية", "Eastern", 5125254, 89.0),
    ("SA-05", "Al-Qassim", "القصيم", "Central", 1336179, 78.5),
    ("SA-06", "Hail", "حائل", "Northern", 746406, 74.2),
    ("SA-07", "Tabuk", "تبوك", "Northern", 886036, 80.4),
    ("SA-08", "Northern Borders", "الحدود الشمالية", "Northern", 373577, 77.0),
    ("SA-09", "Jazan", "جازان", "Southern", 1404997, 62.3),
    ("SA-10", "Najran", "نجران", "Southern", 592300, 71.4),
    ("SA-11", "Al Bahah", "الباحة", "Southern", 339174, 60.5),
    ("SA-12", "Al Jawf", "الجوف", "Northern", 595822, 75.1),
    ("SA-14", "Asir", "عسير", "Southern", 2024285, 66.2),
]
REGION_AR = {
    "Central": "المنطقة الوسطى",
    "Western": "المنطقة الغربية",
    "Eastern": "المنطقة الشرقية",
    "Northern": "المنطقة الشمالية",
    "Southern": "المنطقة الجنوبية",
}

# Dummy quarterly revenue in SAR millions, 2021Q3..2026Q2 (20 actual quarters)
# Modeled with Saudi summer peak (Q2/Q3), steady brand growth & recurring SLA expansion
COMPANIES = {
    "Home RO Systems": (
        "أجهزة التحلية المنزلية", "NAQI-RO", "Residential 7-Stage", "أنظمة تحلية منزلية",
        [24.2, 22.8, 25.4, 29.1, 27.6, 25.9, 28.8, 33.4, 31.8, 29.5, 33.2, 38.6, 36.4, 33.8, 37.9, 43.5, 41.2, 38.1, 42.8, 48.9],
    ),
    "Periodic Maintenance": (
        "الصيانة الدورية والفلاتر", "NAQI-MNT", "Recurring Filter SLA", "عقود الصيانة الدورية",
        [10.4, 11.2, 11.9, 12.6, 13.5, 14.3, 15.1, 16.0, 17.2, 18.4, 19.6, 20.9, 22.4, 23.8, 25.1, 26.8, 28.6, 30.2, 32.1, 34.4],
    ),
    "Smart Dispensers": (
        "البرادات الذاتية والمفلترة", "NAQI-DSP", "Self-Fill & Floor Units", "برادات ذاتية التعبئة",
        [6.1, 5.4, 6.8, 8.9, 7.6, 6.5, 8.2, 10.6, 9.4, 8.1, 10.3, 13.1, 11.8, 10.1, 12.6, 15.8, 14.3, 12.2, 15.2, 18.7],
    ),
    "Commercial & Air": (
        "قطاع الأعمال ومنقيات الهواء", "NAQI-B2B", "B2B Water & Air Care", "مشاريع وأجهزة تنقية",
        [4.8, 5.1, 5.3, 5.9, 5.7, 6.0, 6.4, 7.1, 6.9, 7.4, 7.8, 8.6, 8.4, 8.9, 9.5, 10.4, 10.1, 10.8, 11.4, 12.3],
    ),
}

FX = {2021: 3.75, 2022: 3.75, 2023: 3.75, 2024: 3.75, 2025: 3.75, 2026: 3.75, 2027: 3.75}

MONTH_EVENTS = {
    "2023-07": ("purifiers", "Naqi Black Edition launches nationwide", "إطلاق نقي بلاك إديشن في المملكة"),
    "2025-01": ("channels", "Digital 6-month SLA renewal opens", "أتمتة تجديد عقود الصيانة الدورية عبر التطبيق"),
    "2026-03": ("channels", "Self-Fill campaign scales on Snap & TikTok", "توسع حملات البرادات الذاتية على سناب وتيك توك"),
}


def generate_trends():
    """Generate 70 monthly demand indices (2021-01 to 2026-10) and 13-region shares per brand."""
    dates = pd.date_range("2021-01-01", "2026-10-01", freq="MS")
    n = len(dates)
    t = np.arange(n)
    # Saudi summer demand wave peaks June-August
    month_num = dates.month.to_numpy()
    summer = 1.0 + 0.16 * np.sin((month_num - 3) * np.pi / 6)

    # Category 1: Water Purifiers (0-100 index)
    pur_raw = {
        "Naqi Silver Q": (64 + 0.36 * t) * summer + RNG.normal(0, 2.2, n),
        "Naqi Black Edition": np.where(dates >= "2023-07-01", (14 + 0.92 * np.maximum(0, t - 30)) * summer, 2 + 0.08 * t) + RNG.normal(0, 1.8, n),
        "Naqi Digital Plus": (20 + 0.34 * t) * summer + RNG.normal(0, 1.6, n),
        "Naqi Self-Fill Dispenser": (13 + 0.41 * t) * (1.0 + 0.24 * np.sin((month_num - 3) * np.pi / 6)) + RNG.normal(0, 1.5, n),
        "Naqi Deiratna": (15 + 0.11 * t) * (0.98 + 0.08 * np.sin((month_num - 4) * np.pi / 6)) + RNG.normal(0, 1.1, n),
    }
    # Normalize each category to 0..100 max=100 like Google Trends
    p_max = max(float(np.max(v)) for v in pur_raw.values())
    pur_idx = {k: np.clip(np.round(v / p_max * 100), 1, 100).astype(int) for k, v in pur_raw.items()}

    # Category 2: After-Sales & Channels (0-100 index)
    ch_raw = {
        "Naqi App & Web": (32 + 0.88 * t) * (1.0 + 0.11 * np.sin((month_num - 3) * np.pi / 6)) + RNG.normal(0, 2.0, n),
        "Periodic Maintenance": (18 + 0.68 * t) * np.where(dates >= "2025-01-01", 1.18, 1.0) + RNG.normal(0, 1.6, n),
        "Telesales & WhatsApp": (24 + 0.20 * t) * (1.0 + 0.09 * np.sin((month_num - 2) * np.pi / 6)) + RNG.normal(0, 1.5, n),
        "Snapchat & TikTok Ads": (9 + 0.49 * t) * np.where(dates >= "2026-03-01", 1.24, 1.0) + RNG.normal(0, 1.8, n),
        "Showrooms & B2B": (22 + 0.08 * t) * (1.0 + 0.06 * np.cos((month_num - 1) * np.pi / 6)) + RNG.normal(0, 1.1, n),
    }
    c_max = max(float(np.max(v)) for v in ch_raw.values())
    ch_idx = {k: np.clip(np.round(v / c_max * 100), 1, 100).astype(int) for k, v in ch_raw.items()}

    trend_rows = []
    for key, src in (("purifiers", pur_idx), ("channels", ch_idx)):
        for b in TREND_ORDER[key]:
            for dt, val in zip(dates, src[b]):
                trend_rows.append(dict(Month=dt, Brand=b, Category=TREND_CAT[key], Interest=int(val)))
    trend = pd.DataFrame(trend_rows)
    last = trend["Month"].max()
    trend["Last12M"] = trend["Month"] > last - pd.DateOffset(months=12)

    # Regional shares across 13 Saudi regions (sum = 1.00 per region & category)
    pur_geo = {
        "SA-01": [0.36, 0.24, 0.17, 0.14, 0.09],  # Riyadh -> Silver Q leads, strong Black Ed
        "SA-02": [0.27, 0.17, 0.13, 0.34, 0.09],  # Makkah -> Self-Fill Dispenser leads (hospitality/Umrah)
        "SA-03": [0.28, 0.14, 0.14, 0.33, 0.11],  # Al Madinah -> Self-Fill Dispenser leads
        "SA-04": [0.28, 0.34, 0.18, 0.12, 0.08],  # Eastern -> Black Edition leads
        "SA-05": [0.41, 0.15, 0.16, 0.15, 0.13],  # Al-Qassim -> Silver Q strong
        "SA-06": [0.38, 0.14, 0.15, 0.16, 0.17],  # Hail -> Silver Q + Deiratna
        "SA-07": [0.26, 0.31, 0.19, 0.14, 0.10],  # Tabuk -> Black Edition leads (modern/NEOM)
        "SA-08": [0.37, 0.13, 0.14, 0.18, 0.18],  # Northern Borders -> Silver Q
        "SA-09": [0.42, 0.12, 0.14, 0.16, 0.16],  # Jazan -> Silver Q
        "SA-10": [0.40, 0.13, 0.15, 0.15, 0.17],  # Najran -> Silver Q
        "SA-11": [0.39, 0.14, 0.16, 0.13, 0.18],  # Al Bahah -> Silver Q
        "SA-12": [0.37, 0.16, 0.15, 0.15, 0.17],  # Al Jawf -> Silver Q
        "SA-14": [0.38, 0.17, 0.16, 0.15, 0.14],  # Asir -> Silver Q
    }
    ch_geo = {
        "SA-01": [0.38, 0.22, 0.15, 0.16, 0.09],  # Riyadh -> App & Web leads
        "SA-02": [0.34, 0.20, 0.18, 0.18, 0.10],  # Makkah -> App & Web
        "SA-03": [0.32, 0.21, 0.19, 0.16, 0.12],  # Al Madinah -> App & Web
        "SA-04": [0.36, 0.23, 0.15, 0.15, 0.11],  # Eastern -> App & Web
        "SA-05": [0.24, 0.33, 0.17, 0.13, 0.13],  # Al-Qassim -> Periodic Maintenance leads
        "SA-06": [0.31, 0.22, 0.20, 0.15, 0.12],  # Hail -> App & Web
        "SA-07": [0.33, 0.20, 0.17, 0.19, 0.11],  # Tabuk -> App & Web
        "SA-08": [0.21, 0.19, 0.18, 0.12, 0.30],  # Northern Borders -> Showrooms & B2B leads
        "SA-09": [0.30, 0.19, 0.23, 0.16, 0.12],  # Jazan -> App & Web
        "SA-10": [0.29, 0.20, 0.22, 0.15, 0.14],  # Najran -> App & Web
        "SA-11": [0.31, 0.21, 0.21, 0.14, 0.13],  # Al Bahah -> App & Web
        "SA-12": [0.30, 0.22, 0.20, 0.14, 0.14],  # Al Jawf -> App & Web
        "SA-14": [0.25, 0.32, 0.18, 0.14, 0.11],  # Asir -> Periodic Maintenance leads
    }

    geo_rows = []
    for key, gmap in (("purifiers", pur_geo), ("channels", ch_geo)):
        names = TREND_ORDER[key]
        for code, shares in gmap.items():
            for name, sh in zip(names, shares):
                geo_rows.append(dict(GovCode=code, Brand=name, Category=TREND_CAT[key], Share=round(float(sh), 3)))
    return trend, pd.DataFrame(geo_rows)


def centroids():
    g = json.loads((HERE / "raw" / "sau_adm1.geojson").read_text(encoding="utf-8"))
    out = {}
    for f in g["features"]:
        geom = f["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        best, area_best = None, -1
        for poly in polys:
            ring = np.asarray(poly[0], float)
            x, y = ring[:, 0], ring[:, 1]
            a = 0.5 * np.sum(x[:-1] * y[1:] - x[1:] * y[:-1])
            if abs(a) > area_best and abs(a) > 1e-12:
                cx = np.sum((x[:-1] + x[1:]) * (x[:-1] * y[1:] - x[1:] * y[:-1])) / (6 * a)
                cy = np.sum((y[:-1] + y[1:]) * (x[:-1] * y[1:] - x[1:] * y[:-1])) / (6 * a)
                best, area_best = (round(float(cy), 3), round(float(cx), 3)), abs(a)
        out[f["properties"]["shapeISO"]] = best or (24.0, 45.0)
    return out


def share_last12(trend, cat):
    t = trend[(trend.Category == cat) & trend.Last12M].groupby("Brand")["Interest"].mean()
    return (t / t.sum()).to_dict()


def build():
    OUT.mkdir(exist_ok=True)
    trend, geo = generate_trends()
    cent = centroids()

    brand = pd.DataFrame(BRANDS, columns=["Brand", "BrandAR", "Category", "Company", "Origin", "Color", "Shape", "Sort"])
    brand["CategoryAR"] = brand.Category.map(CATS)
    brand["CategorySort"] = brand.Category.map({"Water Purifiers": 1, "After-Sales & Channels": 2})
    brand["Tone"] = brand.Brand.map(TONE)
    sos = {**share_last12(trend, "Water Purifiers"), **share_last12(trend, "After-Sales & Channels")}
    first12 = trend[trend.Month < "2022-01-01"].groupby("Brand")["Interest"].mean()
    last12 = trend[trend.Last12M].groupby("Brand")["Interest"].mean()
    brand["ShareOfSearch12M"] = brand.Brand.map(sos).round(4)
    brand["Interest2021"] = brand.Brand.map(first12).round(2)
    brand["InterestLast12M"] = brand.Brand.map(last12).round(2)

    gov = pd.DataFrame(GOVS, columns=["GovCode", "Governorate", "GovernorateAR", "Region", "Population", "UrbanPct"])
    gov["RegionAR"] = gov.Region.map(REGION_AR)
    gov["UrbanPop"] = (gov.Population * gov.UrbanPct / 100).round(0)
    gov["Lat"] = gov.GovCode.map(lambda c: cent[c][0])
    gov["Lon"] = gov.GovCode.map(lambda c: cent[c][1])

    months = pd.DataFrame({"Month": sorted(trend.Month.unique())})
    months["MonthLabel"] = months.Month.dt.strftime("%b %Y")
    months["Year"] = months.Month.dt.year
    key = months.Month.dt.strftime("%Y-%m")
    for cat, col in (("purifiers", "EventCola"), ("channels", "EventApps")):
        months[col] = key.map(lambda k: MONTH_EVENTS[k][1] if k in MONTH_EVENTS and MONTH_EVENTS[k][0] == cat else "")
        months[col + "AR"] = key.map(lambda k: MONTH_EVENTS[k][2] if k in MONTH_EVENTS and MONTH_EVENTS[k][0] == cat else "")

    # 6-model rolling-origin ensemble for all 4 Naqi business lines
    parts, boards = [], []
    for name, (ar, tick, seg, seg_ar, q) in COMPANIES.items():
        rows, board = fc.run_forecast("2021Q3", q, H=6)
        d = pd.DataFrame(rows)
        d.insert(0, "Company", name)
        parts.append(d)
        b = pd.DataFrame(board)
        b.insert(0, "Company", name)
        boards.append(b)
    jq = pd.concat(parts, ignore_index=True)
    jq["QuarterEnd"] = pd.PeriodIndex(jq.quarter, freq="Q").to_timestamp(how="end").normalize()
    jq["Year"] = jq.QuarterEnd.dt.year
    jq["FX"] = jq.Year.map(lambda y: FX.get(y, 3.75))
    jq["ActualUSD"] = (jq.actual / jq.FX).round(2)
    jq["ForecastUSD"] = (jq.forecast / jq.FX).round(2)
    jq = jq.rename(columns={
        "quarter": "Quarter",
        "actual": "RevenueSAR",
        "forecast": "ForecastSAR",
        "lo80": "Lo80",
        "hi80": "Hi80",
        "backtest": "BacktestSAR",
    })
    model_cols = list(fc.MODELS)
    jq = jq[["Company", "Quarter", "QuarterEnd", "Year", "RevenueSAR", "BacktestSAR", "ForecastSAR", "Lo80", "Hi80",
             "FX", "ActualUSD", "ForecastUSD"] + model_cols]
    lb = pd.concat(boards, ignore_index=True).rename(
        columns={"model": "Model", "mape_select": "MAPE_Select", "mape_holdout": "MAPE_Holdout", "weight": "Weight"}
    )

    # Saudi CPI inflation lens, scenarios, and honest rolling-origin diagnostics
    hist_labs = sorted(jq[jq.RevenueSAR.notna()].Quarter.unique())
    fut_labs = sorted(q for q in jq.Quarter.unique() if q > hist_labs[-1])
    k_ahead = {q: i + 1 for i, q in enumerate(fut_labs)}
    base_rate = FP.SCENARIOS[1][1]
    cpi_q = dict(zip(hist_labs, FP.cpi(hist_labs)))
    cpi_q.update({q: cpi_q[hist_labs[-1]] * (1 + base_rate) ** (k / 4) for q, k in k_ahead.items()})
    jq["CPI"] = jq.Quarter.map(cpi_q).round(2)
    jq["RealSAR"] = (jq.RevenueSAR.fillna(jq.ForecastSAR) / jq.CPI * 100).round(2)
    jq["ForecastLow"] = (jq.ForecastSAR * jq.Quarter.map(lambda q: FP.scenario_factor(k_ahead.get(q, 0), FP.SCENARIOS[0][1]))).round(2)
    jq["ForecastHigh"] = (jq.ForecastSAR * jq.Quarter.map(lambda q: FP.scenario_factor(k_ahead.get(q, 0), FP.SCENARIOS[2][1]))).round(2)

    AN, bt_rows = {}, []
    for name, (_ar, _tick, _seg, _seg_ar, q) in COMPANIES.items():
        a = FP.analyse(fc.quarter_labels("2021Q3", len(q)), q)
        AN[name] = a
        bt_rows += [dict(
            Company=name, Origin=r["origin"], Horizon=r["horizon"], Quarter=r["quarter"],
            Actual=round(r["actual"], 1), Forecast=round(r["nominal"], 1),
            Lo80=round(r["lo80"], 1), Hi80=round(r["hi80"], 1),
            Inside=int(r["inside"]), APE=round(r["ape_nominal"], 4),
        ) for r in a["backtest"]]
    backtest = pd.DataFrame(bt_rows)
    scenario = pd.DataFrame([
        dict(Scenario=n, Ord=i + 1, Inflation=r, FX2027=round(FP.fx_2027(FX[2026], r), 2), Note=note)
        for i, (n, r, note) in enumerate(FP.SCENARIOS)
    ])

    fyr = []
    for (comp, yr), g in jq.groupby(["Company", "Year"]):
        act, fut = g.RevenueSAR.notna().sum(), g.ForecastSAR.notna().sum()
        if act + fut < 4:
            continue
        v = float(g.RevenueSAR.fillna(0).sum() + g.ForecastSAR.fillna(0).sum())
        basis = "Actual" if fut == 0 else ("Forecast" if act == 0 else f"{act} actual + {fut} forecast quarters")
        fyr.append(dict(Company=comp, Year=int(yr), RevenueSAR=round(v, 1), FX=FX.get(int(yr), 3.75), Basis=basis))
    fy = pd.DataFrame(fyr)
    fy["RevenueUSD"] = (fy.RevenueSAR / fy.FX).round(1)
    piv = fy.pivot(index="Year", columns="Company", values="RevenueSAR")
    comb = piv.sum(axis=1)
    x22 = comb[2025] / comb[2022]
    usd_g = (comb[2025] / FX[2025]) / (comb[2022] / FX[2022]) - 1
    grow = (piv.loc[2025] / piv.loc[2022]).sort_values(ascending=False)
    fast, fast_x = grow.index[0], float(grow.iloc[0])
    ens = lb[lb.Model.str.startswith("Ensemble")].set_index("Company")["MAPE_Holdout"]

    s = brand.set_index("Brand")
    pur_nat = geo[geo.Category == "Water Purifiers"].pivot(index="GovCode", columns="Brand", values="Share")
    black_rank = pur_nat["Naqi Black Edition"].sort_values(ascending=False)
    sla_geo = geo[geo.Brand == "Periodic Maintenance"].set_index("GovCode")["Share"].sort_values(ascending=False)
    t_last = trend[trend.Month == trend.Month.max()].set_index("Brand")["Interest"]
    t_first = trend[trend.Month == trend.Month.min()].set_index("Brand")["Interest"]
    sla_ratio_now = t_last["Periodic Maintenance"] / max(1, t_last["Naqi App & Web"])
    sla_ratio_then = t_first["Periodic Maintenance"] / max(1, t_first["Naqi App & Web"])
    gname = gov.set_index("GovCode")
    total_pop_m = round(gov["Population"].sum() / 1e6, 1)
    avg_urban = round((gov["UrbanPop"].sum() / gov["Population"].sum()) * 100, 1)
    gap_pts = round((sos["Naqi Silver Q"] - sos["Naqi Black Edition"]) * 100)

    kpi = [
        ("overview", 1, "pop", "Saudi addressable population", "السكان في مناطق المملكة", total_pop_m, f"{total_pop_m:.1f}M", f"{avg_urban:.0f}% live in urban areas", f"{avg_urban:.0f}% في المناطق الحضرية", "people", "S3"),
        ("overview", 2, "regions", "Active Saudi regions", "مناطق المملكة المغطاة", 13, "13", "Central, Western, Eastern, N/S", "الوسطى والغربية والشرقية والشمال والجنوب", "glass", "S3;S8"),
        ("overview", 3, "gap", "Silver Q lead over Black Ed.", "فارق سيلفر كيو عن بلاك إديشن", abs(gap_pts), f"{abs(gap_pts)} pts", "last 12 months demand share", "متوسط حصة الطلب آخر 12 شهرًا", "target", "S2"),
        ("overview", 4, "sla", "Periodic SLA renewal cycle", "دورة تجديد الصيانة الدورية", 6, "6 mo", "automated app & CRM reminders", "تذكير آلي عبر التطبيق ومركز الاتصال", "bike", "S5"),
        ("overview", 5, "infl", "KSA urban CPI baseline", "معدل التضخم الأساسي (السعودية)", 2.5, "2.5%", "SAR pegged at 3.75 / USD", "الريال مربوط بسعر 3.75 للدولار", "pulse", "S7"),
        ("where", 1, "hubs", "Service hubs & retail points", "مراكز الخدمة ونقاط البيع", 84, "84", "across 13 administrative regions", "موزعة على 13 منطقة إدارية", "store", "S1;S5"),
        ("where", 2, "price", "Filter refill entry plan", "باقة استبدال الفلاتر الدورية", 149, "SAR 149", "every 6 months (dummy benchmark)", "كل 6 أشهر (بيانات محاكاة)", "tag", "S5"),
        ("where", 3, "horeca", "Eastern & Tabuk Black Ed.", "حصة بلاك إديشن في الشرقية وتبوك", round(black_rank.iloc[0] * 100), f"{black_rank.iloc[0] * 100:.0f}%", "highest share in Eastern Province", "أعلى حصة إقليمية في المنطقة الشرقية", "cup", "S2"),
        ("where", 4, "b2b", "Digital & app bookings", "الحجوزات الرقمية والتطبيق", 68, "68%", "share of new installations (sim.)", "من التركيبات الجديدة (محاكاة)", "phone", "S6"),
        ("delivery", 1, "gmv", "2025 total revenue (sim.)", "إيرادات 2025 الإجمالية (محاكاة)", round(comb[2025], 1), f"SAR {comb[2025]:.0f}M", f"${comb[2025] / 3.75:.0f}M at 3.75 peg", f"{comb[2025] / 3.75:.0f} مليون دولار بسعر 3.75", "bag", "S4;S7"),
        ("delivery", 2, "nongcc", "Recurring SLA revenue share", "حصة الصيانة الدورية من الإيرادات", round(piv.loc[2025, "Periodic Maintenance"] / comb[2025] * 100), f"{piv.loc[2025, 'Periodic Maintenance'] / comb[2025] * 100:.0f}%", "up from 20% in 2022", "ارتفعت من 20% في 2022", "pin", "S4;S5"),
        ("delivery", 3, "slaratio", "SLA vs App demand index", "مؤشر الصيانة مقابل التطبيق", round(sla_ratio_now * 100), f"{sla_ratio_now * 100:.0f}%", f"from {sla_ratio_then * 100:.0f}% in Jan 2021", f"مقابل {sla_ratio_then * 100:.0f}% في يناير 2021", "rocket", "S2"),
        ("delivery", 4, "ontime", "SLA on-time visit rate (sim.)", "نسبة الالتزام بمواعيد الصيانة", 91, "91%", "6-month filter commitment target", "مستهدف التزام عقود الـ 6 أشهر", "coins", "S5"),
        ("forecast", 1, "sector25", "4 Naqi lines combined, 2025", "إجمالي القطاعات الأربعة 2025", round(comb[2025]), f"SAR {comb[2025]:.0f}M", "RO, Maintenance, Dispensers, B2B", "التحلية، الصيانة، البرادات، الأعمال", "box", "S4"),
        ("forecast", 2, "x", "Growth in SAR since 2022", "النمو بالريال منذ 2022", round(x22, 2), f"{x22:.1f}x", f"SAR {comb[2022]:.0f}M to {comb[2025]:.0f}M", f"من {comb[2022]:.0f} إلى {comb[2025]:.0f} مليون ريال", "up", "S4"),
        ("forecast", 3, "usd", "Growth in USD since 2022", "النمو بالدولار منذ 2022", round(usd_g * 100, 1), f"{usd_g * 100:+.0f}%", f"${comb[2022] / 3.75:.0f}M to ${comb[2025] / 3.75:.0f}M", f"من {comb[2022] / 3.75:.0f} إلى {comb[2025] / 3.75:.0f} مليون دولار", "dollar", "S4;S7"),
        ("forecast", 4, "fy26", "2026 outlook, all 4 lines", "توقعات 2026 للقطاعات الأربعة", round(comb[2026]), f"SAR {comb[2026]:.0f}M", f"+{(comb[2026] / comb[2025] - 1) * 100:.0f}% vs 2025", f"+{(comb[2026] / comb[2025] - 1) * 100:.0f}% مقارنة بـ 2025", "spark", "S4"),
    ]
    kpi = pd.DataFrame(kpi, columns=["Page", "Ord", "Key", "Label", "LabelAR", "Value", "Display", "Sub", "SubAR", "Icon", "Source"])

    lead_p = pur_nat.idxmax(axis=1)
    sq_n = int((lead_p == "Naqi Silver Q").sum())
    alt_regs = [c for c in lead_p.index if lead_p[c] != "Naqi Silver Q"]
    top3_blk = black_rank.index[:3]
    ins = [
        ("overview", 2, f"Silver Q leads {sq_n} of {len(lead_p)} Saudi regions", f"سيلفر كيو تتصدر {sq_n} من {len(lead_p)} منطقة",
         "Other leaders: " + ", ".join(f"{gname.loc[c, 'Governorate']} ({lead_p[c]})" for c in alt_regs[:4]) + ". Regional demand reflects climate and housing mix.",
         "المناطق الأخرى: " + "، ".join(f"{gname.loc[c, 'GovernorateAR']} ({s.loc[lead_p[c], 'BrandAR']})" for c in alt_regs[:4]) + ".", "S2"),
        ("overview", 1, "Black Edition surged after Jul 2023", "نمو سريع لبلاك إديشن بعد يوليو 2023",
         f"Flagship smart RO demand climbed sharply in urban hubs, reaching {s.loc['Naqi Black Edition', 'ShareOfSearch12M'] * 100:.1f}% of purifier demand over the last 12 months.",
         f"ارتفع الطلب على الأجهزة الذكية في المدن الكبرى ليصل إلى {s.loc['Naqi Black Edition', 'ShareOfSearch12M'] * 100:.1f}% خلال آخر 12 شهرًا.", "S1;S2"),
        ("where", 1, "Black Edition is strongest in Eastern & Tabuk", "بلاك إديشن الأقوى في الشرقية وتبوك",
         ", ".join(f"{gname.loc[c, 'Governorate']} {black_rank[c] * 100:.0f}%" for c in top3_blk) + f" vs {pur_nat['Naqi Black Edition'].median() * 100:.0f}% median region.",
         "، ".join(f"{gname.loc[c, 'GovernorateAR']} {black_rank[c] * 100:.0f}%" for c in top3_blk) + f" مقابل {pur_nat['Naqi Black Edition'].median() * 100:.0f}% للمنطقة المتوسطة.", "S2"),
        ("where", 2, "Self-Fill Dispensers lead Makkah & Madinah", "البرادات الذاتية تتصدر مكة والمدينة",
         f"Hospitality, mosques, and high-traffic family demand put Self-Fill Dispenser at {pur_nat.loc['SA-02', 'Naqi Self-Fill Dispenser'] * 100:.0f}% in Makkah and {pur_nat.loc['SA-03', 'Naqi Self-Fill Dispenser'] * 100:.0f}% in Al Madinah.",
         f"طلب الضيافة والمساجد والعائلات يرفع حصة البرادات الذاتية إلى {pur_nat.loc['SA-02', 'Naqi Self-Fill Dispenser'] * 100:.0f}% في مكة و{pur_nat.loc['SA-03', 'Naqi Self-Fill Dispenser'] * 100:.0f}% في المدينة.", "S2"),
        ("delivery", 1, "Periodic Maintenance leads Al-Qassim & Asir", "الصيانة الدورية تتصدر القصيم وعسير",
         f"Recurring 6-month filter contracts take {sla_geo['SA-05'] * 100:.0f}% of channel demand in Al-Qassim and {sla_geo['SA-14'] * 100:.0f}% in Asir — strong retention markets.",
         f"عقود الفلاتر كل 6 أشهر تستحوذ على {sla_geo['SA-05'] * 100:.0f}% في القصيم و{sla_geo['SA-14'] * 100:.0f}% في عسير.", "S2;S5"),
        ("forecast", 1, f"SAR revenue up {x22:.1f}x ({usd_g * 100:+.0f}% real-pegged)", f"الإيرادات بالريال {x22:.1f} أضعاف منذ 2022",
         f"Combined dummy revenue grew from SAR {comb[2022]:.0f}M (2022) to SAR {comb[2025]:.0f}M (2025). {fast} grew fastest ({fast_x:.1f}x), anchored by recurring renewals.",
         f"نمت الإيرادات التقديرية من {comb[2022]:.0f} مليون ريال في 2022 إلى {comb[2025]:.0f} مليون في 2025. الأسرع نموًا: {COMPANIES[fast][0]} ({fast_x:.1f} أضعاف).", "S4;S7"),
    ]
    ins = pd.DataFrame(ins, columns=["Page", "Ord", "Title", "TitleAR", "Body", "BodyAR", "Source"])

    # Knowledge long table for in-report AI
    kn = []
    for r in trend.itertuples():
        kn.append(("search_trend", r.Brand, s.loc[r.Brand, "BrandAR"], r.Category, r.Month.strftime("%Y-%m"), r.Interest, "index", "S2"))
    for r in geo.itertuples():
        kn.append(("search_geo", r.Brand, s.loc[r.Brand, "BrandAR"], r.GovCode, "2021-2026", r.Share, "share", "S2"))
    for r in gov.itertuples():
        for a in ("Population", "UrbanPct", "UrbanPop"):
            kn.append(("governorate", r.GovCode, f"{r.Governorate}|{r.GovernorateAR}|{r.Region}", a, "", float(getattr(r, a)), a, "S3"))
    for r in jq.itertuples():
        for a in ("RevenueSAR", "ForecastSAR", "Lo80", "Hi80", "BacktestSAR", "ActualUSD", "ForecastUSD"):
            v = getattr(r, a)
            if pd.notna(v):
                kn.append(("rev_q", r.Company, COMPANIES[r.Company][0], a, r.Quarter, float(v), "SAR M" if "USD" not in a else "USD M", "S4;S7"))
    for r in fy.itertuples():
        kn.append(("rev_fy", r.Company, COMPANIES[r.Company][0], "RevenueSAR", str(r.Year), float(r.RevenueSAR), r.Basis, "S4"))
        kn.append(("rev_fy", r.Company, COMPANIES[r.Company][0], "RevenueUSD", str(r.Year), float(r.RevenueUSD), r.Basis, "S4;S7"))
    for r in lb.itertuples():
        kn.append(("model", r.Model, r.Company, "MAPE_Holdout", "", float(r.MAPE_Holdout), "%", "S4"))
    for r in kpi.itertuples():
        kn.append(("kpi", r.Key, r.LabelAR, r.Label, r.Display, float(r.Value), r.Sub, r.Source))
    for r in brand.itertuples():
        kn.append(("brand", r.Brand, r.BrandAR, r.Category, r.Company, float(r.ShareOfSearch12M), r.Color, "S1"))
    kn = pd.DataFrame(kn, columns=["Dataset", "Entity", "EntityAR", "Attr", "Period", "Value", "Unit", "Source"])
    kn.insert(0, "Id", range(1, len(kn) + 1))

    src = pd.DataFrame([dict(Id=k, Title=v[0], URL=v[1]) for k, v in SOURCES.items()])

    # Feed: one JSON row per record for the full-page Portal custom visual
    feed = []

    def add(ds, df):
        for rec in json.loads(df.to_json(orient="records", date_format="iso", force_ascii=False)):
            feed.append({"Dataset": ds, "Seq": len(feed) + 1, "Json": json.dumps(rec, ensure_ascii=False, separators=(",", ":"))})

    add("brand", brand)
    add("gov", gov)
    add("trend", pd.DataFrame([{"b": b, "c": g.Category.iloc[0], "m": g.Month.dt.strftime("%Y-%m").tolist(), "v": g.Interest.tolist()}
                               for b, g in trend.groupby("Brand", sort=False)]))
    add("geo", pd.DataFrame([{"b": b, "c": g.Category.iloc[0], "s": dict(zip(g.GovCode, g.Share.round(3)))}
                             for b, g in geo.groupby("Brand", sort=False)]))
    add("event", pd.DataFrame([{"m": k, "c": "Water Purifiers" if v[0] == "purifiers" else "After-Sales & Channels", "en": v[1], "ar": v[2]}
                               for k, v in MONTH_EVENTS.items()]))
    add("company", pd.DataFrame([dict(Company=k, CompanyAR=v[0], Ticker=v[1], Segment=v[2], SegmentAR=v[3]) for k, v in COMPANIES.items()]))
    add("jq", jq)
    add("jfy", fy)
    add("model", lb)
    add("kpi", kpi)
    add("insight", ins)
    add("kb", kn)
    add("source", src)
    feed = pd.DataFrame(feed)

    # Company summary dimension
    crow = []
    for name, (ar, tick, seg, seg_ar, _q) in COMPANIES.items():
        f = fy[fy.Company == name].set_index("Year")
        m = lb[lb.Company == name]
        single = m[~m.Model.str.startswith("Ensemble")]
        best = single.sort_values("MAPE_Holdout").iloc[0]
        top = single[single.Weight > 0].sort_values("Weight", ascending=False)
        blend = " · ".join(f"{r.Model} {r.Weight * 100:.0f}%" for r in top.itertuples())
        mp = float(ens[name])
        rel, rel_ar = ("High", "عالية") if mp < 6 else ("Medium", "متوسطة") if mp < 10 else ("Low", "منخفضة")
        r25, f26, f27 = f.loc[2025, "RevenueSAR"], f.loc[2026, "RevenueSAR"], f.loc[2027, "RevenueSAR"]
        g26, g27 = f26 / r25 - 1, f27 / f26 - 1
        a, fq = AN[name], jq[jq.Company == name]
        real = fq.groupby("Year").RealSAR.sum()
        rg27 = real[2027] / real[2026] - 1
        lo27, hi27 = fq[fq.Year == 2027].ForecastLow.sum(), fq[fq.Year == 2027].ForecastHigh.sum()
        cin, cn = a["coverage"]
        better = a["mape_real_bt"] < a["mape_nominal_bt"]
        note = (f"Backtest on {cn} quarters from 5 origins: the SAR ensemble missed by {a['mape_nominal_bt']:.1f}% on average, "
                f"the inflation-adjusted method by {a['mape_real_bt']:.1f}%. "
                + ("The inflation-adjusted method was more accurate here. " if better else
                   "The SAR ensemble stays the main forecast; CPI splits nominal vs real growth. ")
                + f"The 80% band held the actual in {cin} of {cn} quarters"
                + (" (well calibrated)." if cin / cn >= 0.7 else ", narrower than target."))
        crow.append(dict(
            Company=name, CompanyAR=ar, Ticker=tick, Segment=seg, SegmentAR=seg_ar,
            Revenue2025=round(r25, 1), Forecast2026=round(f26, 1), Forecast2027=round(f27, 1),
            Growth2026=round(g26, 4), Growth2027=round(g27, 4),
            Revenue2025USD=round(f.loc[2025, "RevenueUSD"], 1), Forecast2027USD=round(f.loc[2027, "RevenueUSD"], 1),
            EnsembleMAPE=round(mp, 2), BestModel=best.Model, BestModelMAPE=round(float(best.MAPE_Holdout), 2),
            Blend=blend, Reliability=rel, ReliabilityAR=rel_ar,
            RealGrowth2027=round(rg27, 6), InflationPart=round(g27 - rg27, 6),
            Forecast2027Low=round(lo27, 1), Forecast2027High=round(hi27, 1),
            MASE=round(a["mase"], 2), CoverageIn=cin, CoverageN=cn, Coverage=f"{cin} of {cn}",
            ErrH1=round(a["by_h"][1], 2), ErrH2=round(a["by_h"][2], 2), ErrH3=round(a["by_h"][3], 2), ErrH4=round(a["by_h"][4], 2),
            BacktestMAPE=round(a["mape_nominal_bt"], 2), RealMethodMAPE=round(a["mape_real_bt"], 2), MethodNote=note,
            InsightEN=(f"{name} is projected to reach SAR {f27:.1f}M in 2027 ({g27 * 100:+.0f}% vs 2026). Blend: {blend}. "
                       f"Held-out 4-quarter error: {mp:.1f}% ({rel.lower()} confidence); best single model {best.Model} ({best.MAPE_Holdout:.1f}%). "
                       f"Real growth ex-CPI is {rg27 * 100:+.0f}%; 1.8%–4.5% cost scenarios span SAR {lo27:.1f}M–{hi27:.1f}M."),
            InsightAR=(f"من المتوقع أن تصل إيرادات {ar} إلى {f27:.1f} مليون ريال في 2027 ({g27 * 100:+.0f}% عن 2026). المزيج: {blend}. "
                       f"متوسط الخطأ على 4 أرباع غير مرئية: {mp:.1f}% (ثقة {rel_ar})، وأدق نموذج منفرد {best.Model} بـ {best.MAPE_Holdout:.1f}%. "
                       f"النمو الحقيقي بعد التضخم {rg27 * 100:+.0f}%، وتتراوح السيناريوهات بين {lo27:.1f} و{hi27:.1f} مليون ريال."),
            Sort=0))
    company = pd.DataFrame(crow).sort_values("Growth2027", ascending=False)
    company["Sort"] = range(1, len(company) + 1)

    # Numbered reading notes
    notes = []

    def note(page, ord_, tone, title, title_ar, body, src="", cat="", comp=""):
        notes.append(dict(Page=page, Category=cat, Company=comp, Ord=ord_, Tone=tone, Title=title, TitleAR=title_ar, Body=body, Source=src))

    for cat in CATS:
        gp = geo[geo.Category == cat].pivot(index="GovCode", columns="Brand", values="Share").fillna(0)
        share = {b: v for b, v in sos.items() if s.loc[b, "Category"] == cat}
        order = sorted(share, key=share.get, reverse=True)
        L, R = order[0], order[1]
        LA = s.loc[L, "BrandAR"]
        led = gp.idxmax(axis=1)
        n_led = int((led == L).sum())
        others = led[led != L]
        margin = gp[L] - gp[R]
        wide, close = margin.idxmax(), margin.abs().idxmin()
        rest = 1 - share[L] - share[R]
        widest = f"Widest lead: {gname.loc[wide, 'Governorate']}, {gp.loc[wide, L] * 100:.0f}% vs {gp.loc[wide, R] * 100:.0f}%."
        note("search", 1, "lead", f"{L} holds {share[L] * 100:.0f}% share", f"{LA} تستحوذ على {share[L] * 100:.0f}%",
             f"Last 12 months: {L} {share[L] * 100:.0f}%, {R} {share[R] * 100:.0f}%, others {rest * 100:.0f}% combined.", "S2", cat=cat)
        if len(others):
            body = "Other leaders: " + "; ".join(f"{b} in {gname.loc[g, 'Governorate']}" for g, b in others.head(3).items()) + ". " + widest
        else:
            body = f"No rival leads any Saudi region. {widest}"
        note("search", 2, "fact", f"Leads {n_led} of {len(led)} Saudi regions", f"تتصدر {n_led} من {len(led)} منطقة", body, "S2", cat=cat)
        note("search", 3, "watch", f"Closest race: {gname.loc[close, 'Governorate']}", f"أقرب منافسة: {gname.loc[close, 'GovernorateAR']}",
             f"{L} {gp.loc[close, L] * 100:.0f}% vs {R} {gp.loc[close, R] * 100:.0f}%. Median regional gap: {margin.median() * 100:.0f} pts.", "S2", cat=cat)
        note("search", 4, "method", "Dummy demand index (naqi.sa)", "بيانات محاكاة مبنية على منتجات نقي",
             "Simulated monthly index (Jan 2021 – Oct 2026) modeling Saudi water seasonality and regional mixes.", "S1;S2", cat=cat)

    chans = TREND_ORDER["channels"]
    ds = {b: sos[b] for b in chans}
    ao = sorted(ds, key=ds.get, reverse=True)
    growth = (last12 / first12).reindex(chans).replace([float("inf")], float("nan")).dropna().sort_values(ascending=False)
    note("delivery", 1, "lead", f"App & Web leads at {ds['Naqi App & Web'] * 100:.0f}%", f"التطبيق والموقع يتصدران بـ {ds['Naqi App & Web'] * 100:.0f}%",
         f"Last 12 months; next is {ao[1]} at {ds[ao[1]] * 100:.0f}%. Direct digital bookings power the growth funnel.", "S2;S6")
    note("delivery", 2, "fact", f"SLA vs App: {sla_ratio_then * 100:.0f}% → {sla_ratio_now * 100:.0f}%",
         f"الصيانة مقابل التطبيق: {sla_ratio_then * 100:.0f}% ← {sla_ratio_now * 100:.0f}%",
         "Periodic Maintenance demand relative to App & Web, rising sharply after the Jan 2025 auto-renewal rollout.", "S2;S5")
    note("delivery", 3, "watch", "Strongest SLA loyalty: Qassim & Asir", "أعلى ولاء للصيانة: القصيم وعسير",
         f"Periodic Maintenance takes {sla_geo['SA-05'] * 100:.0f}% in Al-Qassim and {sla_geo['SA-14'] * 100:.0f}% in Asir.", "S2")
    note("delivery", 4, "fact", f"Fastest grower: {growth.index[0]} {growth.iloc[0]:.1f}x", f"الأسرع نموًا: {s.loc[growth.index[0], 'BrandAR']}",
         f"Average demand, last 12 months vs 2021. {growth.index[1]} {growth.iloc[1]:.1f}x, App & Web {growth['Naqi App & Web']:.1f}x.", "S2")
    note("delivery", 5, "method", "Switch metric above the chart", "غيّر المقياس فوق الرسم",
         "Interest is a 0–100 index; Index 2021=100 tracks momentum; Share % shows channel mix.", "S2")

    for r in crow:
        n = r["Company"]
        g, rg, inf = r["Growth2027"] * 100, r["RealGrowth2027"] * 100, r["InflationPart"] * 100
        note("forecast", 1, "lead", f"SAR {r['Forecast2027']:.1f}M in 2027", f"{r['Forecast2027']:.1f} مليون ريال في 2027",
             f"{g:+.0f}% vs 2026 in SAR. Ensemble: {r['Blend']}.", "S4", comp=n)
        note("forecast", 2, "watch", f"Real ex-CPI: {rg:+.0f}%", f"بعد خصم التضخم: {rg:+.0f}%",
             f"About {inf:.1f} pts is CPI baseline (2.5%). Scenarios (1.8%–4.5%): SAR {r['Forecast2027Low']:.1f}–{r['Forecast2027High']:.1f}M.", "S4;S7", comp=n)
        note("forecast", 3, "fact", f"Missed by {r['EnsembleMAPE']:.1f}% on holdout", f"الخطأ {r['EnsembleMAPE']:.1f}% على أرباع غير مرئية",
             f"{r['Reliability']} confidence. Best single model: {r['BestModel']} ({r['BestModelMAPE']:.1f}%). MASE {r['MASE']:.2f}.", "S4", comp=n)
        note("forecast", 4, "method", f"80% band held {r['CoverageIn']} of {r['CoverageN']}", f"الهامش احتوى الفعلي {r['CoverageIn']} من {r['CoverageN']}",
             "Empirical band built from ensemble residuals by horizon.", "S4", comp=n)
        note("deepdive", 1, "lead", f"Best single model: {r['BestModel']}", f"أدق نموذج: {r['BestModel']}",
             f"{r['BestModelMAPE']:.1f}% holdout error vs {r['EnsembleMAPE']:.1f}% for the top-3 ensemble.", "S4", comp=n)
        note("deepdive", 2, "fact", f"H1 {r['ErrH1']:.1f}% · H4 {r['ErrH4']:.1f}%", "الخطأ حسب الأفق الزمني",
             f"Rolling backtest error (5 origins): {r['ErrH1']:.1f}% · {r['ErrH2']:.1f}% · {r['ErrH3']:.1f}% · {r['ErrH4']:.1f}%.", "S4", comp=n)
        note("deepdive", 3, "watch", "Nominal SAR vs CPI-adjusted", "بالريال أم بعد التضخم؟",
             f"Backtest error: nominal SAR {r['BacktestMAPE']:.1f}%, real-adjusted {r['RealMethodMAPE']:.1f}%.", "S4;S7", comp=n)
        note("deepdive", 4, "method", "How to read the paths", "كيف تقرأ الرسم",
             "Dark ink: actual. Ocean blue: ensemble. Tinted lines: all 6 single models showing model spread.", "", comp=n)
    notes = pd.DataFrame(notes, columns=["Page", "Category", "Company", "Ord", "Tone", "Title", "TitleAR", "Body", "Source"])

    sheets = {
        "Brand": brand, "Governorate": gov, "Months": months, "SearchTrend": trend, "SearchGeo": geo,
        "Revenue_Q": jq, "Revenue_FY": fy, "Models": lb, "Company": company, "Backtest": backtest,
        "Scenario": scenario,
        "TrendMetric": pd.DataFrame({"Metric": ["Interest", "Index 2021=100", "Share %"], "Ord": [1, 2, 3]}),
        "KPI": kpi, "Insight": ins, "Notes": notes, "Knowledge": kn, "Sources": src, "Feed": feed,
    }
    write_excel(sheets)
    payload = {k: json.loads(v.to_json(orient="records", date_format="iso", force_ascii=False)) for k, v in sheets.items()}
    (OUT / "naqi_data.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")

    rows = sum(len(v) for v in sheets.values())
    print("Naqi Market Intelligence · data build")
    print(f"  {len(sheets)} tables, {rows:,} rows  ->  data/{XLSX.name}")
    lead = {c: max((b for b in sos if s.loc[b, "Category"] == c), key=sos.get) for c in CATS}
    print("  Demand share (12M): " + " · ".join(f"{c}: {lead[c]} {sos[lead[c]] * 100:.1f}%" for c in CATS))
    print(f"  Forecast backtest (4 unseen quarters, {len(fc.MODELS)} models):")
    print(f"    {'business line':<24}{'ensemble':>9}{'best single model':>32}{'MASE':>7}{'80% band':>10}{'2027 SAR M':>12}{'real':>8}")
    for r in company.sort_values("EnsembleMAPE").itertuples():
        print(f"    {r.Company:<24}{r.EnsembleMAPE:>8.1f}%{r.BestModel + f' {r.BestModelMAPE:.1f}%':>32}{r.MASE:>7.2f}"
              f"{r.Coverage:>10}{r.Forecast2027:>12.1f}{r.RealGrowth2027 * 100:>+7.1f}%")


def write_excel(sheets):
    wb = Workbook()
    ab = wb.active
    ab.title = "About"
    lines = [
        "Naqi Market Intelligence 2026",
        "Dummy operational & demand dataset modeled after Naqi Water (naqi.sa) products, 13 Saudi regions, and recurring maintenance SLAs.",
        "Each sheet is one Power BI table. Sources sheet lists every source id used in the Source columns.",
        "Replace simulated sheets with live Fabric Lakehouse / Dynamics 365 SQL queries when moving to production.",
    ]
    for i, t in enumerate(lines, 1):
        ab.cell(row=i, column=1, value=t).font = Font(bold=(i == 1), size=14 if i == 1 else 11)
    head = PatternFill("solid", fgColor="186F9A")
    for name, df in sheets.items():
        ws = wb.create_sheet(name)
        ws.append(list(df.columns))
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = head
            c.alignment = Alignment(horizontal="center")
        for row in df.itertuples(index=False):
            ws.append([
                None if (isinstance(v, float) and np.isnan(v)) else
                (v.to_pydatetime() if isinstance(v, pd.Timestamp) else
                 (bool(v) if isinstance(v, np.bool_) else v))
                for v in row
            ])
        for i, col in enumerate(df.columns, 1):
            w = max(len(str(col)), *(len(str(v)) for v in df[col].head(200))) if len(df) else len(col)
            ws.column_dimensions[get_column_letter(i)].width = min(60, w + 2)
            if col in ("Month", "QuarterEnd"):
                for c in ws[get_column_letter(i)][1:]:
                    c.number_format = "yyyy-mm-dd"
        ws.freeze_panes = "A2"
    wb.save(XLSX)


if __name__ == "__main__":
    build()
