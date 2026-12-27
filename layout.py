"""One layout for the native pages, shared by the background renderer (tools/make_backgrounds.py)
and the report builder (build_pbip.py): every panel, tile and popup drawn in a background is the
exact box a Power BI visual is placed on. Coordinates are report pixels on a 1280 x 720 page.
"""

SIDE = 84                    # left rail width
X0, X1 = 100, 1264           # content columns
HEAD_H = 80                  # header zone

# rail: (page, English, Arabic, icon)
RAIL = [
    ("market", "Portal", "البوابة", "spark"),
    ("search", "Regions", "المناطق", "pin"),
    ("delivery", "Channels", "القنوات", "bike"),
    ("forecast", "Forecast", "التوقعات", "up"),
    ("deepdive", "Deep-dive", "القطاع", "box"),
]
RAIL_TOP, RAIL_STEP, RAIL_H = 92, 72, 62


def nav_boxes():
    """(key, x, y, w, h) of each rail item."""
    return [(k, 8, RAIL_TOP + i * RAIL_STEP, 68, RAIL_H) for i, (k, *_r) in enumerate(RAIL)]


ASK = (1156, 20, 108, 40)    # Ask AI pill
CLEAR = (1084, 24, 64, 32)   # clear all slicers


def tiles(y=88, h=80, n=5):
    w = (X1 - X0 - (n - 1) * 12) / n
    return [(round(X0 + i * (w + 12)), y, round(w), h) for i in range(n)]


T = tiles()
READ = (964, 180, 300, 528)                  # numbered notes column, every page
WIDE = (100, 180, 852, 316)                  # main chart
BOT_L, BOT_R = (100, 508, 420, 200), (532, 508, 420, 200)

POPUP = (240, 64, 800, 616)
POPUP_BODY = (264, 132, 752, 528)
POPUP_CLOSE = (996, 80, 28, 28)
AI_PANEL = (868, 100, 396, 608)
AI_CLOSE = (1228, 76, 28, 22)

PAGES = {
    "search": {
        "n": 2, "title": "Kingdom demand map", "ar": "خريطة الطلب في المملكة",
        "sub": "Simulated demand share across 13 Saudi regions · Jan 2021 – Oct 2026 · click a tile for details",
        "slicers": [
            ("Brand.Category", "Category", (652, 18, 156, 48)),
            ("Governorate.Region", "Macro-Region", (816, 18, 120, 48)),
            ("Governorate.Governorate", "Saudi Region", (944, 18, 132, 48)),
        ],
        "tiles": [
            (T[0], "National leader", "المتصدر", "target"),
            (T[1], "Its demand share", "حصته من الطلب", "spark"),
            (T[2], "Regions it leads", "مناطق يتصدرها", "pin"),
            (T[3], "Runner-up", "المركز الثاني", "people"),
            (T[4], "Urban pop. (M)", "سكان الحضر", "store"),
        ],
        "panels": [
            ((100, 180, 420, 528), "Leading product/channel by region", "Hover a region · darker = bigger lead", "pin"),
            ((532, 180, 420, 250), "Demand share by item", "Last 12 months · click a bar to filter", "target"),
            ((532, 442, 420, 266), "Leader's share: macro ▸ region", "Drill down with chart arrows", "up"),
        ],
        "popups": {
            "leader": "Share by Saudi macro-region",
            "led": "Where the leader wins, and by how much",
            "urban": "Urban population by Saudi region",
        },
    },
    "delivery": {
        "n": 3, "title": "Channels & SLA", "ar": "القنوات والصيانة الدورية",
        "sub": "App & Web, Periodic Maintenance (6M SLA), CRM & paid media · click a tile for details",
        "slicers": [("Brand.Brand", "Channel", (808, 18, 128, 48)), ("Months.Year", "Year", (944, 18, 132, 48))],
        "switch": (640, 188, 304, 28),
        "tiles": [
            (T[0], "2025 total revenue (sim.)", "إجمالي الإيرادات", "bike"),
            (T[1], "Recurring SLA share", "حصة الصيانة", "bag"),
            (T[2], "SLA vs App index", "الصيانة مقابل التطبيق", "rocket"),
            (T[3], "On-time SLA visits", "الالتزام بالمواعيد", "coins"),
            (T[4], "Fastest grower", "الأسرع نموًا", "up"),
        ],
        "panels": [
            (WIDE, "Monthly demand & channel momentum", "App ocean blue · SLA gold · others muted", "pulse"),
            (BOT_L, "Momentum: 2021 vs last 12 months", "Growth = last-12M average ÷ 2021", "rocket"),
            (BOT_R, "Demand share · last 12 months", "Click a bar to filter the page", "target"),
        ],
        "popups": {"app": "Naqi App & Web regional share", "maint": "Periodic Maintenance SLA climb"},
    },
    "forecast": {
        "n": 4, "title": "Revenue forecast (SAR)", "ar": "توقعات الإيرادات بالريال",
        "sub": "4 Naqi business lines · 6 models · rolling backtest · top-3 ensemble (dummy data)",
        "company": (560, 17, 584, 46),
        "switch": (676, 188, 268, 28),
        "tiles": [
            (T[0], "2025 revenue (SAR M)", "إيرادات 2025", "box"),
            (T[1], "2027 scenario (SAR M)", "توقع 2027", "spark"),
            (T[2], "Growth 2027 in SAR", "النمو بالريال", "up"),
            (T[3], "Real growth (ex-CPI)", "بعد خصم التضخم", "coins"),
            (T[4], "Error on unseen Qs", "متوسط الخطأ", "target"),
        ],
        "panels": [
            (WIDE, "Quarterly revenue, forecast & 80% band (SAR M)", "Dashed: backtest on unseen quarters", "pulse"),
            (BOT_L, "Model leaderboard", "Holdout error (4 unseen Qs) · ensemble weight", "target"),
            (BOT_R, "2027 growth: nominal SAR vs real", "Gap between bars is CPI baseline", "coins"),
        ],
        "popups": {"f27": "2027 forecast, quarter by quarter", "err": "How accurate is the forecast?"},
    },
    "deepdive": {
        "n": 5, "title": "Segment deep-dive", "ar": "تفاصيل القطاع",
        "sub": "Every model's path next to the ensemble · year ▸ quarter drill",
        "company": (560, 17, 584, 46),
        "tiles": [
            (T[0], "Best single model", "أدق نموذج", "target"),
            (T[1], "Ensemble error", "خطأ المزيج", "pulse"),
            (T[2], "MASE · < 1 beats naive", "مقارنة بالساذج", "spark"),
            (T[3], "80% band coverage", "تغطية الهامش", "box"),
            (T[4], "Confidence", "درجة الثقة", "shield"),
        ],
        "panels": [
            (WIDE, "Actual revenue and all 6 models' forecasts (SAR M)", "Ink: actual · blue: ensemble · tints: 6 models", "pulse"),
            (BOT_L, "Quarter by quarter", "Backtest vs actual, then forecast", "box"),
            (BOT_R, "Revenue by year ▸ quarter", "Drill down with chart arrows", "up"),
        ],
        "popups": {"acc": "Accuracy by horizon, quarter by quarter"},
    },
}
