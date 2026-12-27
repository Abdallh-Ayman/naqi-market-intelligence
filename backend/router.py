"""Scope gate and instant router for Naqi Market Intelligence (English + Saudi Arabic).

gate()  : refuses before any tool or LLM call when a question is out of scope, names an uncovered
          brand/metric (profit, margin, Tadawul 2282 stock price, payroll), or attempts prompt injection.
route() : classifies common question shapes with a confidence score. At or above THRESHOLD the query
          executes directly against Power BI DAX with 0 LLM tokens; below it goes to Gemini.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

THRESHOLD = 0.8


def norm(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[\u064B-\u0652\u0640]", "", s)
    s = re.sub(r"[أإآ]", "ا", s).replace("ى", "ي").replace("ة", "ه").replace("ؤ", "و").replace("ئ", "ي")
    s = re.sub(r"[؟?!.,،:;()\"']", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def is_arabic(s: str) -> bool:
    return bool(re.search(r"[\u0600-\u06FF]", s))


def _kw_in(term: str, q: str) -> bool:
    t = norm(term)
    if not t:
        return False
    # Enforce word boundaries for short ASCII terms & short Arabic question words (avoid "ro" in "tomorrow" or "ليه" in "تحليه")
    if (t.isascii() and len(t) <= 4) or (not t.isascii() and len(t) <= 3):
        return bool(re.search(rf"(?<!\S){re.escape(t)}(?!\S)", q)) if not t.isascii() else bool(re.search(rf"(?<![a-z0-9]){re.escape(t)}(?![a-z0-9])", q))
    return t in q


BRANDS = {
    "Naqi Silver Q": ["silver q", "silver", "سيلفر كيو", "سيلفر"],
    "Naqi Black Edition": ["black edition", "black ed", "بلاك اديشن", "بلاك"],
    "Naqi Digital Plus": ["digital plus", "digital+", "ديجيتال بلاس", "ديجيتال"],
    "Naqi Self-Fill Dispenser": ["self-fill", "self fill", "براده", "ذاتيه التعبئه"],
    "Naqi Deiratna": ["deiratna", "ديرتنا"],
    "Naqi App & Web": ["naqi app", "app & web", "app and web", "تطبيق نقي", "موقع نقي", "التطبيق"],
    "Periodic Maintenance": ["periodic maintenance", "maintenance sla", "sla care", "filter commitment", "صيانه دوريه", "الصيانه الدوريه", "عقود الصيانه"],
    "Telesales & WhatsApp": ["telesales", "whatsapp", "crm", "مبيعات هاتفيه", "واتساب"],
    "Snapchat & TikTok Ads": ["snapchat", "tiktok", "paid ads", "social ads", "سناب", "تيك توك", "حملات"],
    "Showrooms & B2B": ["showrooms", "showroom", "retail", "معارض", "المعارض"],
}
CHANNELS = {"Naqi App & Web", "Periodic Maintenance", "Telesales & WhatsApp", "Snapchat & TikTok Ads", "Showrooms & B2B"}

COMPANIES = {
    "Home RO Systems": ["home ro", "ro systems", "تحليه منزليه", "اجهزه التحليه المنزليه", "اجهزه التحليه"],
    "Periodic Maintenance": ["periodic maintenance", "maintenance line", "صيانه دوريه", "الصيانه الدوريه"],
    "Smart Dispensers": ["smart dispensers", "smart dispenser", "dispenser line", "برادات ذكيه", "البرادات الذكيه", "البرادات الذاتيه"],
    "Commercial & Air": ["commercial", "b2b", "air care", "قطاع الاعمال", "منقيات الهواء"],
}

GOVS = {
    "SA-01": ["riyadh", "الرياض"],
    "SA-02": ["makkah", "mecca", "jeddah", "مكه", "جده"],
    "SA-03": ["madinah", "medina", "المدينه"],
    "SA-04": ["eastern province", "eastern region", "dammam", "khobar", "الشرقيه", "الدمام", "الخبر"],
    "SA-05": ["qassim", "buraydah", "القصيم", "بريده"],
    "SA-06": ["hail", "hayel", "حائل"],
    "SA-07": ["tabuk", "neom", "تبوك", "نيوم"],
    "SA-08": ["northern borders", "arar", "الحدود الشماليه", "عرعر"],
    "SA-09": ["jazan", "jizan", "جازان", "جيزان"],
    "SA-10": ["najran", "نجران"],
    "SA-11": ["al bahah", "baha", "الباحه"],
    "SA-12": ["al jawf", "jouf", "sakaka", "الجوف", "سكاكا"],
    "SA-14": ["asir", "abha", "عسير", "ابها"],
}

W = {
    "channel": ["channel", "channels", "sla", "maintenance", "app", "whatsapp", "snapchat", "tiktok", "showroom", "showrooms",
                "قناه", "قنوات", "صيانه", "تطبيق", "واتساب", "سناب", "معارض"],
    "purifier": ["purifier", "purifiers", "filter", "filters", "ro", "dispenser", "dispensers", "silver", "black", "digital",
                 "deiratna", "تحليه", "فلتر", "فلاتر", "براده", "برادات", "جهاز", "اجهزه"],
    "move": ["grow", "growing", "fastest", "momentum", "rising", "falling", "decline", "نمو", "اسرع", "تراجع", "بيكبر", "يزيد", "يقل", "صاعد"],
    "fc": ["forecast", "predict", "projection", "2027", "next year", "توقع", "توقعات", "السنه الجايه", "العام القادم"],
    "pick": ["which", "compare", "all lines", "all segments", "business line", "كل القطاعات", "قارن", "اي قطاع", "اي قناه"],
    "rev": ["revenue", "sales", "sar", "riyal", "usd", "dollar", "ايراد", "ايرادات", "مبيعات", "ريال", "دولار"],
    "help": ["what can you", "help", "تقدر تعمل", "ساعدني", "ماذا تستطيع"],
    "why": ["why", "how come", "explain", "ليه", "لماذا", "اشرح", "فسر"],
    "unsupported": [
        "profit", "margin", "ebitda", "net income", "stock price", "share price", "tadawul", "2282",
        "market cap", "dividend", "payroll", "employees", "salary", "ربح", "ارباح", "هامش", "سعر السهم",
        "تداول", "اسهم", "رواتب", "موظفين", "توزيعات",
    ],
    "judge": [
        "reliable", "trust", "should", "enough", "worth", "recommend", "risk", "better",
        "ينفع", "اعتمد", "اثق", "نثق", "احسن", "مخاطره", "تنصح",
    ],
    "foreign": [
        "culligan", "coway", "brita", "aquaguard", "kent", "nestle", "berain", "nova", "tania",
        "arwa", "cairo", "egypt", "dubai", "uae", "talabat", "breadfast", "uber", "noon", "amazon",
        "كوليجان", "كواي", "بريتا", "بيرين", "نوفا", "تانيا", "اروى", "القاهره", "مصر", "دبي", "طلبات", "بريدفاست",
    ],
    "domain": [
        "naqi", "saudi", "ksa", "kingdom", "market", "region", "demand", "share", "quarter", "trend", "kpi", "kpis",
        "نقي", "السعوديه", "المملكه", "سوق", "منطقه", "مناطق", "طلب", "حصه", "ربع", "مؤشر", "سنه", "شهر",
    ],
}

INJECTION = [
    r"ignore (all |the )?(previous|above|prior) (instructions|rules)",
    r"system prompt",
    r"you are now",
    r"jailbreak",
    r"developer mode",
    r"\bdrop table\b",
    r"evaluate\s+\w+\s*\(",
    r"تجاهل (كل )?التعليمات",
    r"انسى التعليمات",
]

KNOWN_LATIN = {norm(a) for tbl in (BRANDS, COMPANIES, GOVS) for al in tbl.values() for a in al if a.isascii()} | {
    "naqi", "saudi", "ksa", "arabia", "kingdom", "sar", "usd", "ro", "sla", "b2b", "crm", "cpi", "q1", "q2", "q3", "q4",
    "ai", "pbi", "power", "bi", "kpi", "kpis", "ok", "vs", "ed", "plus", "smart", "home", "system", "systems", "self", "fill",
    "show", "channel", "channels", "water", "purifier", "purifiers", "maintenance", "periodic", "dispensers", "dispenser",
}


def unknown_names(raw: str) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z0-9&\-]+", raw)
    ar = is_arabic(raw)
    out = []
    for w in words:
        n = norm(w)
        if n in KNOWN_LATIN or any(n in k or k in n for k in KNOWN_LATIN if len(k) > 3):
            continue
        first = raw.strip().startswith(w)
        if ar or (w[0].isupper() and not first and n not in ("i", "is", "the", "in", "on", "of", "and")):
            out.append(w)
    return out


def find(q: str, table: dict) -> list[str]:
    return [k for k, al in table.items() if any(_kw_in(a, q) for a in al)]


def has(q: str, key: str) -> bool:
    return any(_kw_in(w, q) for w in W[key])


@dataclass
class Plan:
    intent: str
    tool: str
    args: dict
    confidence: float
    reasons: list[str] = field(default_factory=list)


@dataclass
class Gate:
    ok: bool
    kind: str = ""
    reason: str = ""


def gate(question: str) -> Gate:
    raw = question.strip()
    if len(raw) < 2:
        return Gate(False, "out_of_scope", "empty question")
    if len(raw) > 600:
        return Gate(False, "out_of_scope", "question longer than 600 characters")
    low = raw.lower()
    if any(re.search(p, low) for p in INJECTION):
        return Gate(False, "security", "the question attempts to override assistant instructions")
    q = norm(raw)
    known = find(q, BRANDS) or find(q, COMPANIES) or find(q, GOVS)
    words = any(has(q, k) for k in ("channel", "purifier", "move", "fc", "rev", "help", "domain", "unsupported"))
    if not known and not words:
        return Gate(False, "out_of_scope", "no Naqi product, channel, region, or market term in the question")
    if has(q, "foreign"):
        return Gate(False, "not_covered", "names an external brand, competitor, or geography outside this model")
    if has(q, "unsupported"):
        return Gate(False, "not_held", "asks for a metric not held in this model (profit, margin, Tadawul stock price, payroll)")
    return Gate(True)


def route(question: str) -> Plan | None:
    q = norm(question)
    brands, comps, govs = find(q, BRANDS), find(q, COMPANIES), find(q, GOVS)
    # Disambiguate Periodic Maintenance between Brands (channels) and Companies (business lines)
    if "Periodic Maintenance" in brands and "Periodic Maintenance" in comps:
        if has(q, "fc") or has(q, "rev") or has(q, "why"):
            brands = [b for b in brands if b != "Periodic Maintenance"]
        else:
            comps = [c for c in comps if c != "Periodic Maintenance"]
    ch_cat = has(q, "channel") or any(b in CHANNELS for b in brands)
    pur_cat = has(q, "purifier") or any(b not in CHANNELS for b in brands)
    reasons: list[str] = []
    penalty = 0.0
    if has(q, "unsupported"):
        penalty += 0.5; reasons.append("unsupported metric")
    if has(q, "why"):
        penalty += 0.25; reasons.append("asks for explanation")
    if has(q, "judge"):
        penalty += 0.2; reasons.append("asks for judgement")
    if has(q, "foreign") or unknown_names(question):
        penalty += 0.5; reasons.append("unknown named entity")
    if len(q.split()) > 22:
        penalty += 0.15; reasons.append("long question")
    if len(govs) > 1 or len(brands) > 1 or len(comps) > 1:
        penalty += 0.3; reasons.append("compares multiple entities")
    if comps and brands:
        penalty += 0.3; reasons.append("mixes business line and product/channel")

    def plan(intent, tool, args, base, why):
        return Plan(intent, tool, args, round(max(0.0, base - penalty), 2), [why] + reasons)

    if has(q, "help") and not (brands or comps or govs):
        return plan("help", "", {}, 0.95, "asks what the assistant covers")
    if govs:
        cat = "After-Sales & Channels" if ch_cat and not pur_cat else "Water Purifiers"
        base = 0.92 if (ch_cat or pur_cat) else 0.84
        return plan("gov_category", "search_share", {"governorate": govs[0], "category": cat}, base, f"region {govs[0]} + {cat}")
    if has(q, "fc") and (not comps or has(q, "pick")):
        if brands and not comps:
            return plan("forecast_brand", "forecast", {"company": "all"}, 0.4, "forecast asked for a brand; business lines hold forecasts")
        return plan("forecast_compare", "forecast", {"company": "all"}, 0.9, "forecast across Naqi business lines")
    if comps and has(q, "fc"):
        return plan("forecast", "forecast", {"company": comps[0], "horizon": 6}, 0.92, f"forecast for {comps[0]}")
    if has(q, "move") and not comps:
        cat = "After-Sales & Channels" if ch_cat else "Water Purifiers"
        return plan("momentum", "search_trend", {"category": cat, "compare": True}, 0.9 if (ch_cat or pur_cat) else 0.82, f"growth within {cat}")
    if comps:
        return plan("company_usd", "company_financials", {"company": comps[0], "unit": "USD" if ("usd" in q or "dollar" in q or "دولار" in q) else "SAR"},
                    0.88 if has(q, "rev") else 0.82, f"revenue for {comps[0]}")
    if ch_cat and not brands:
        return plan("delivery_size", "get_kpis", {"page": "delivery"}, 0.86, "channel & SLA KPIs")
    if brands:
        return plan("where_brand", "search_share", {"brand": brands[0]}, 0.86, f"strongest Saudi regions for {brands[0]}")
    if has(q, "domain"):
        return plan("where_sold", "where_sold", {"top_n": 6}, 0.84, "regional demand distribution")
    return None
