"""Recompute headline metrics for Naqi Market Intelligence -> docs/metrics.json."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).absolute().parent.parent
OUT = ROOT / "docs" / "metrics.json"
PBIP = ROOT / "pbip"
NAME = "Naqi Intelligence"
sys.path.insert(0, str(ROOT / "backend"))


def compute() -> dict:
    d = json.loads((ROOT / "data" / "naqi_data.json").read_text(encoding="utf-8"))
    m: dict = {"tables": len(d), "rows": sum(len(v) for v in d.values())}

    lead = {}
    for b in d["Brand"]:
        c = b["Category"]
        if c not in lead or b["ShareOfSearch12M"] > lead[c]["ShareOfSearch12M"]:
            lead[c] = b
    m["demand_leaders"] = {c: f'{b["Brand"]} {b["ShareOfSearch12M"] * 100:.1f}%' for c, b in lead.items()}

    comp = sorted(d["Company"], key=lambda r: r["EnsembleMAPE"])
    m["forecast"] = {
        r["Company"]: {
            "ensemble_mape": round(r["EnsembleMAPE"], 1),
            "mase": round(r["MASE"], 2),
            "band_80": r["Coverage"],
            "sar_2027_m": round(r["Forecast2027"], 1),
            "growth_2027_pct": round(r["Growth2027"] * 100, 1),
            "real_growth_2027_pct": round(r["RealGrowth2027"] * 100, 1),
        } for r in comp
    }
    m["best_ensemble_mape"] = f'{comp[0]["EnsembleMAPE"]:.1f}%'

    import evals
    ok = sum((not got.startswith("instant")) if want == "not instant" else got == want
             for q, want in evals.CASES for got in [evals.decide(q)])
    m["routing"] = f"{ok}/{len(evals.CASES)}"

    sm = PBIP / f"{NAME}.SemanticModel" / "definition"
    m["measures"] = sum(sum(ln.startswith("\tmeasure ") for ln in t.read_text(encoding="utf-8").splitlines())
                        for t in (sm / "tables").glob("*.tmdl"))
    m["relationships"] = sum(ln.startswith("relationship ") for ln in (sm / "relationships.tmdl").read_text(encoding="utf-8").splitlines())
    m["pages"] = sum(p.is_dir() for p in (PBIP / f"{NAME}.Report" / "definition" / "pages").iterdir())
    return m


def main():
    m = compute()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(m, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(m, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
