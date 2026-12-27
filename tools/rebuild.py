"""One-command rebuild pipeline for Naqi Market Intelligence."""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(cmd, cwd=ROOT):
    print(">>", " ".join(str(x) for x in cmd))
    r = subprocess.run(cmd, cwd=str(cwd), shell=(sys.platform == "win32"))
    if r.returncode != 0:
        raise SystemExit(r.returncode)


def main():
    run([sys.executable, "make_geo.py"])
    run([sys.executable, "make_logos.py"])
    run([sys.executable, "make_products.py"])
    run([sys.executable, "build_naqi_data.py"])
    run(["npx", "pbiviz", "package", "--no-stats"], cwd=ROOT / "visual")
    pkg = next((ROOT / "visual" / "dist").glob("*.pbiviz"))
    shutil.copy(pkg, ROOT / "dist" / "NaqiPulse.pbiviz")
    run([sys.executable, "tools/make_backgrounds.py"])
    run([sys.executable, "build_pbip.py", "dist/NaqiPulse.pbiviz"])
    run([sys.executable, "backend/evals.py"])
    run([sys.executable, "tools/metrics.py"])
    print("\nRebuild complete! Open pbip/Naqi Intelligence.pbip in Power BI Desktop and click Refresh.")


if __name__ == "__main__":
    main()
