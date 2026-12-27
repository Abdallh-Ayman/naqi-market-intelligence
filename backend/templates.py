"""Zero-token instant answer templates and chart builders for Naqi Market Intelligence."""
from __future__ import annotations

from tools import COMPANY_AR, catalog

BLUE, LIGHT, GOLD, GRAY = "#186F9A", "#5EA4C7", "#E2960E", "#9BB6C4"


def pct(v: float) -> str:
    return f"{v * 100:.0f}%"


def bname(b: str, ar: bool) -> str:
    return (catalog()["brands"].get(b, {}).get("AR") or b) if ar else b


def gname(code: str, ar: bool) -> str:
    g = catalog()["govs"].get(code, {})
    return (g.get("AR") if ar else g.get("EN")) or code


def cname(c: str, ar: bool) -> str:
    return COMPANY_AR.get(c, c) if ar else c


def sar_m(v_m: float, ar: bool) -> str:
    return f"{v_m:.1f} مليون ريال" if ar else f"SAR {v_m:.1f}M"


def ratio_chip(label: str, r, ar: bool) -> dict:
    if r is None:
        return {"label": label, "value": "جديد" if ar else "new", "dir": "up"}
    if r >= 1.15:
        return {"label": label, "value": f"▲ {r:.1f}x", "dir": "up"}
    if r <= 0.87:
        return {"label": label, "value": f"▼ {(1 - r) * 100:.0f}%", "dir": "down"}
    return {"label": label, "value": "≈ ثابت" if ar else "≈ flat", "dir": "flat"}


def chart_for(tool: str, p: dict, ar: bool) -> dict | None:
    if not p:
        return None
    if tool == "search_share":
        if "brands" in p:
            return {"kind": "bars", "fmt": "pct", "bars": [{"label": bname(x["b"], ar), "v": x["s"], "color": LIGHT if i else BLUE} for i, x in enumerate(p["brands"])]}
        if "top" in p:
            bars = [{"label": gname(x["g"], ar), "v": x["s"], "color": LIGHT if i else BLUE} for i, x in enumerate(p["top"])]
            return {"kind": "bars", "fmt": "pct", "bars": bars + [{"label": "المتوسط" if ar else "Median", "v": p["median_share"], "color": GRAY}]}
        return {"kind": "bars", "fmt": "pct", "bars": [{"label": bname(x["b"], ar), "v": x["s"], "color": LIGHT if i else BLUE} for i, x in enumerate(p["national_last_12m"])]}
    if tool == "search_trend":
        if "brands" in p:
            rows = sorted(p["brands"], key=lambda x: -x["share"])
            return {"kind": "bars", "fmt": "pct", "bars": [{"label": bname(x["b"], ar), "v": x["share"], "color": LIGHT if i else BLUE} for i, x in enumerate(rows)]}
        pal = [BLUE, GOLD, LIGHT, GRAY, "#1E293B"]
        return {"kind": "lines", "fmt": "num", "lines": [{"name": bname(b, ar), "color": pal[i % 5], "pts": pts} for i, (b, pts) in enumerate(p["series"].items())]}
    if tool == "company_financials":
        ys = [y for y in p["years"] if y["basis"] == "Actual"]
        key, fmt = ("usd_m", "usd_m") if p.get("unit_asked") == "USD" else ("sar_m", "sar_m")
        return {"kind": "bars", "fmt": fmt, "bars": [{"label": str(y["y"]), "v": y[key], "color": BLUE if i == len(ys) - 1 else LIGHT} for i, y in enumerate(ys)]}
    if tool == "forecast":
        if "companies" in p:
            pal = [BLUE, GOLD, LIGHT, GRAY]
            return {"kind": "lines", "fmt": "index", "lines": [{"name": cname(c["c"], ar), "color": pal[i % 4], "pts": c["indexed"]} for i, c in enumerate(p["companies"])]}
        fc = p["forecast"]
        return {
            "kind": "lines", "fmt": "sar_m",
            "lines": [
                {"name": "فعلي" if ar else "Actual", "color": BLUE, "pts": p["actual"]},
                {"name": "متوقع" if ar else "Forecast", "color": GOLD, "pts": [p["actual"][-1]] + [[x["q"], x["f"]] for x in fc]},
            ],
            "band": [{"x": x["q"], "lo": x["lo80"], "hi": x["hi80"]} for x in fc],
        }
    if tool == "where_sold":
        return {"kind": "bars", "fmt": "m", "bars": [{"label": gname(x["g"], ar), "v": x["urban_m"], "color": BLUE if i < 3 else LIGHT} for i, x in enumerate(p["top"])]}
    return None


def help_answer(ar: bool) -> dict:
    return {
        "title": "أقدر أساعدك في" if ar else "I can help with",
        "text": ("أقوى مناطق المملكة لكل منتج أو قناة من نقي، نمو القنوات والصيانة الدورية، إيرادات القطاعات الأربعة بالريال والدولار، وتوقعات 2026 و2027 مع هامش الثقة (بيانات محاكاة).")
        if ar else ("top Saudi regions per Naqi product or channel, channel & SLA momentum, revenue by business line in SAR/USD, and 2026–2027 ensemble forecasts (simulated data)."),
        "chips": [], "chart": None,
    }


def render(intent: str, tool: str, p: dict, ar: bool, q: str = "") -> dict:
    chart = chart_for(tool, p, ar)
    if intent == "gov_category":
        rows = p["brands"]
        a = rows[0]
        cat_ar = "قنوات البيع والصيانة" if p["category"] == "After-Sales & Channels" else "أجهزة تحلية المياه"
        rest = rows[1:3]
        if ar:
            tail = "".join([f"، تليها {bname(rest[0]['b'], True)} بنسبة {pct(rest[0]['s'])}" if rest else "",
                            f" ثم {bname(rest[1]['b'], True)} بنسبة {pct(rest[1]['s'])}" if len(rest) > 1 else ""])
            title = f"{bname(a['b'], True)} تتصدر {gname(p['governorate'], True)}"
            text = f"في {gname(p['governorate'], True)} تستحوذ {bname(a['b'], True)} على {pct(a['s'])} من {cat_ar}{tail}."
        else:
            tail = "".join([f", then {rest[0]['b']} at {pct(rest[0]['s'])}" if rest else "",
                            f" and {rest[1]['b']} at {pct(rest[1]['s'])}" if len(rest) > 1 else ""])
            title = f"{a['b']} leads {gname(p['governorate'], False)}"
            text = f"In {gname(p['governorate'], False)}, {a['b']} holds {pct(a['s'])} of {p['category'].lower()} demand{tail}."
        chips = [{"label": bname(r["b"], ar), "value": pct(r["s"]), "dir": "up" if i == 0 else "flat"} for i, r in enumerate(rows[:3])]
    elif intent == "where_brand":
        top, med, b = p["top"], p["median_share"], p["brand"]
        three = ("، " if ar else ", ").join(f"{gname(x['g'], ar)} ({pct(x['s'])})" for x in top[:3])
        title = f"{bname(b, True)} الأقوى في {gname(top[0]['g'], True)}" if ar else f"{b} is strongest in {gname(top[0]['g'], False)}"
        text = (f"أعلى حصة لـ{bname(b, True)} في {three}، مقابل {pct(med)} في المنطقة المتوسطة." if ar
                else f"Top Saudi regions: {three}, versus {pct(med)} in the median region.")
        chips = [{"label": gname(top[0]["g"], ar), "value": f"▲ +{(top[0]['s'] - med) * 100:.0f} {'نقطة' if ar else 'pts'}", "dir": "up"},
                 {"label": "المتوسط" if ar else "Median", "value": pct(med), "dir": "flat"}]
    elif intent == "momentum":
        rows = sorted(p["brands"], key=lambda x: -(99 if x["ratio"] is None else x["ratio"]))
        up = [r for r in rows if (r["ratio"] or 0) >= 1.15]
        if ar:
            title = f"{bname(up[0]['b'], True)} الأسرع نموًا" if up else "نمو متوازن"
            text = "مقارنة متوسط 2021 بآخر 12 شهرًا: " + "، ".join(f"{bname(r['b'], True)} {r['ratio']:.1f}x" for r in rows if r["ratio"]) + "."
        else:
            title = f"{up[0]['b']} is growing fastest" if up else "Steady category momentum"
            text = "2021 average vs last 12 months: " + ", ".join(f"{r['b']} {r['ratio']:.1f}x" for r in rows if r["ratio"]) + "."
        chips = [ratio_chip(bname(r["b"], ar), r["ratio"], ar) for r in rows[:5]]
    elif intent == "company_usd":
        ys = [y for y in p["years"] if y["basis"] == "Actual"]
        a, z, c = ys[0], ys[-1], p["company"]
        x, g = z["sar_m"] / a["sar_m"], z["usd_m"] / a["usd_m"] - 1
        title = (f"{cname(c, True)}: {x:.1f} أضعاف ({sar_m(z['sar_m'], True)})" if ar
                 else f"{c}: {x:.1f}x since {a['y']} ({sar_m(z['sar_m'], False)})")
        text = (f"نمت الإيرادات التقديرية من {sar_m(a['sar_m'], True)} في {a['y']} إلى {sar_m(z['sar_m'], True)} في {z['y']} (مربوطة بسعر صرف 3.75 ريال/دولار)."
                if ar else f"Simulated revenue grew from {sar_m(a['sar_m'], False)} ({a['y']}) to {sar_m(z['sar_m'], False)} ({z['y']}), pegged at 3.75 SAR/USD.")
        chips = [{"label": "SAR", "value": f"▲ {x:.1f}x", "dir": "up"}, {"label": "USD", "value": f"▲ +{g * 100:.0f}%", "dir": "up"}]
    elif intent == "forecast":
        c, fy, m = p["company"], p["fy_sar_m"], p["ensemble_mape_holdout_pct"]
        f26, f27 = fy.get(2026), fy.get(2027)
        best = min(p["models"], key=lambda r: r["mape_holdout_pct"]) if p["models"] else None
        yr = 2026 if "2026" in q and "2027" not in q else 2027
        rg = p.get("real_growth_2027_pct")
        sc = p["inflation_scenarios_2027_sar_m"]
        title = f"{cname(c, True)}: {sar_m(fy.get(yr), True)} متوقعة في {yr}" if ar else f"{c}: {sar_m(fy.get(yr), False)} expected in {yr}"
        text = (f"التوقعات {sar_m(f26, True)} في 2026 و{sar_m(f27, True)} في 2027، بخطأ اختبار {m:.1f}% (أفضل نموذج منفرد: {best['m']})."
                + (f" بعد التضخم النمو الحقيقي {rg:+.1f}% (بين {sar_m(sc['low_1_8pct'], True)} و{sar_m(sc['high_4_5pct'], True)})." if rg is not None else "")
                if ar else f"Ensemble projects {sar_m(f26, False)} in 2026 and {sar_m(f27, False)} in 2027 (holdout MAPE {m:.1f}%; best single: {best['m']})."
                + (f" Real ex-CPI growth: {rg:+.1f}%, spanning {sar_m(sc['low_1_8pct'], False)}–{sar_m(sc['high_4_5pct'], False)}." if rg is not None else ""))
        chips = [{"label": "2027", "value": f"▲ +{(f27 / f26 - 1) * 100:.0f}%", "dir": "up"},
                 {"label": "Real ex-CPI", "value": f"▲ {rg:+.1f}%" if rg is not None else "–", "dir": "up"},
                 {"label": "MAPE", "value": f"{m:.1f}%", "dir": "flat"}]
    elif intent == "forecast_compare":
        rows = p["companies"]
        best = rows[0]
        title = f"{cname(best['c'], True)} الأسرع نموًا في 2027: +{best['growth_2027'] * 100:.0f}%" if ar else f"{best['c']} grows fastest in 2027: +{best['growth_2027'] * 100:.0f}%"
        text = (f"مؤشر 100 من أول ربع لمقارنة السرعة: تتصدر {cname(best['c'], True)} بإيرادات متوقعة {sar_m(best['f2027_m'], True)}."
                if ar else f"Indexed to 100 at Q1 to compare pace: {best['c']} leads, projected at {sar_m(best['f2027_m'], False)} in 2027.")
        chips = [{"label": f"{cname(r['c'], ar)} · {r['mape_holdout_pct']:.1f}% err", "value": f"▲ +{r['growth_2027'] * 100:.0f}%", "dir": "up"} for r in rows]
    elif intent == "delivery_size":
        k = {x["k"]: x for x in p["kpis"]}
        title = "مؤشرات القنوات والصيانة الدورية" if ar else "Channels & Periodic Maintenance SLA summary"
        text = (f"إجمالي الإيرادات التقديرية 2025: {k.get('gmv', {}).get('v', '')}، حصة الصيانة الدورية {k.get('nongcc', {}).get('v', '')}، والالتزام بالمواعيد {k.get('ontime', {}).get('v', '')}."
                if ar else f"2025 total revenue (sim.): {k.get('gmv', {}).get('v', '')}, recurring SLA share {k.get('nongcc', {}).get('v', '')}, on-time visit rate {k.get('ontime', {}).get('v', '')}.")
        chips = [{"label": "2025 Rev", "value": k.get("gmv", {}).get("v", ""), "dir": "up"},
                 {"label": "SLA Share", "value": k.get("nongcc", {}).get("v", ""), "dir": "up"},
                 {"label": "On-Time", "value": k.get("ontime", {}).get("v", ""), "dir": "flat"}]
        chart = None
    elif intent == "where_sold":
        top = p["top"]
        share = sum(x["pct"] for x in top[:3])
        names = (" و" if ar else ", ").join(gname(x["g"], ar) for x in top[:3])
        title = f"أكبر 3 مناطق تضم {pct(share)} من سكان الحضر" if ar else f"Top 3 Saudi regions hold {pct(share)} of urban pop."
        text = f"{names} تمثل المركز الأكبر للطلب على أجهزة التحلية والصيانة في المملكة." if ar else f"{names} represent the largest addressable urban water-purification base."
        chips = [{"label": gname(x["g"], ar), "value": f"{x['urban_m']:.1f}M", "dir": "up" if i == 0 else "flat"} for i, x in enumerate(top[:3])]
    else:
        raise KeyError(intent)
    return {"title": title, "text": text, "chips": chips, "chart": chart}
