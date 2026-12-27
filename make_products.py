"""Download real studio product photos and official wordmark from naqi.sa, create clean transparent
WebP cutouts (preserving interior white purifier surfaces via border-seeded flood-fill), and emit
visual/src/products.ts for offline rendering inside the Power BI custom visual.

Run: python make_products.py
"""
import base64
import io
import json
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
RAW_DIR = HERE / "raw" / "products"
RAW_DIR.mkdir(parents=True, exist_ok=True)
OUT_TS = HERE / "visual" / "src" / "products.ts"

PRODUCTS = {
    "Naqi Silver Q": {
        "slug": "naqi-silver-q",
        "url": "https://naqi-customer-app-cdn.naqi.sa/products/6509/main/1797797929_1794991938-20260404212527-6sf7pc.webp",
        "sku": "NQ-SQ-07",
        "tag": "7-Stage RO · Flagship",
        "arFull": "فلتر نقي سيلفر كيو - 7 مراحل",
    },
    "Naqi Black Edition": {
        "slug": "naqi-black-edition",
        "url": "https://naqi-customer-app-prod.s3.eu-central-1.amazonaws.com/products/10150/media/20260408151857_XbQrFU.webp",
        "sku": "NQ-BE-100",
        "tag": "100G Smart RO · Matte Black",
        "arFull": "فلتر نقي بلاك إديشن - 7 مراحل",
    },
    "Naqi Digital Plus": {
        "slug": "naqi-digital-plus",
        "url": "https://naqi-customer-app-prod.s3.eu-central-1.amazonaws.com/products/10170/media/20260406120935_vNZgT2.webp",
        "sku": "NQ-DP-01",
        "tag": "Digital TDS · High Flow",
        "arFull": "فلتر نقي ديجيتال بلس",
    },
    "Naqi Self-Fill Dispenser": {
        "slug": "naqi-self-fill-dispenser",
        "url": "https://naqi-customer-app-cdn.naqi.sa/products/6682/main/20260407133754_OIkc02.webp",
        "sku": "NQ-SP-01",
        "tag": "Touchless Auto-Fill · Hot/Cold",
        "arFull": "برادة نقي سنس برو ذاتية التعبئة",
    },
    "Naqi Deiratna": {
        "slug": "naqi-deiratna",
        "url": "https://naqi-customer-app-cdn.naqi.sa/products/10207/main/20260317220228_XzLQmx.webp",
        "sku": "NQ-DR-BG",
        "tag": "Compact Home RO · Beige",
        "arFull": "فلتر مياه نقي ديرتنا - بيج",
    },
}

LOGO_URL = "https://www.naqi.sa/images/logo/mainlogo-v2.png"


def fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read()


def make_cutout(raw_bytes: bytes, max_h: int = 360) -> bytes:
    im = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
    arr = np.array(im, dtype=np.uint8)

    # Only run white-background flood-fill when the image lacks native transparency
    if np.mean(arr[:, :, 3] < 15) <= 0.10:
        rgb = arr[:, :, :3].astype(np.int16)
        chroma = rgb.max(axis=2) - rgb.min(axis=2)
        white_cand = (rgb[:, :, 0] >= 246) & (rgb[:, :, 1] >= 246) & (rgb[:, :, 2] >= 246) & (chroma <= 8)
        labeled, _ = ndimage.label(white_cand)
        border_labels = set(np.unique(np.concatenate([labeled[0, :], labeled[-1, :], labeled[:, 0], labeled[:, -1]]))) - {0}
        bg = np.isin(labeled, list(border_labels))
        fg = (~bg).astype(np.float32)

        # Feather ONLY the immediate 1px boundary transition so there is zero white halo
        eroded = ndimage.binary_erosion(~bg, iterations=1)
        dilated = ndimage.binary_dilation(~bg, iterations=1)
        edge_band = dilated & (~eroded)
        smooth_alpha = ndimage.gaussian_filter(fg * 255.0, sigma=0.75)
        alpha = np.where(bg, 0.0, 255.0)
        alpha = np.where(edge_band, smooth_alpha, alpha)
        arr[:, :, 3] = np.clip(alpha, 0, 255).astype(np.uint8)

    # Tight bounding-box crop with 8px transparent margin
    ys, xs = np.where(arr[:, :, 3] > 16)
    if len(xs) and len(ys):
        pad = 8
        y0, y1 = max(0, int(ys.min()) - pad), min(arr.shape[0], int(ys.max()) + pad + 1)
        x0, x1 = max(0, int(xs.min()) - pad), min(arr.shape[1], int(xs.max()) + pad + 1)
        arr = arr[y0:y1, x0:x1]

    out_im = Image.fromarray(arr, mode="RGBA")
    if out_im.height > max_h or out_im.width > max_h:
        out_im.thumbnail((max_h, max_h), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    out_im.save(buf, format="WEBP", quality=88, method=6)
    return buf.getvalue()


def to_data_uri(webp_bytes: bytes) -> str:
    return "data:image/webp;base64," + base64.b64encode(webp_bytes).decode("ascii")


def main():
    images = {}
    specs = {}
    for name, info in PRODUCTS.items():
        print(f"Downloading {name}...")
        raw = fetch_bytes(info["url"])
        raw_path = RAW_DIR / f"{info['slug']}_raw.webp"
        raw_path.write_bytes(raw)

        cutout = make_cutout(raw, max_h=360)
        cut_path = RAW_DIR / f"{info['slug']}.webp"
        cut_path.write_bytes(cutout)

        images[name] = to_data_uri(cutout)
        specs[name] = {"sku": info["sku"], "tag": info["tag"], "arFull": info["arFull"]}
        print(f"  -> {cut_path.name}: {len(cutout):,} bytes")

    print("Downloading official Naqi logo...")
    logo_raw = fetch_bytes(LOGO_URL)
    (RAW_DIR / "naqi_logo_raw.png").write_bytes(logo_raw)
    logo_im = Image.open(io.BytesIO(logo_raw)).convert("RGBA")
    logo_buf = io.BytesIO()
    logo_im.save(logo_buf, format="WEBP", quality=92, method=6)
    logo_uri = to_data_uri(logo_buf.getvalue())
    print(f"  -> naqi_logo: {len(logo_buf.getvalue()):,} bytes")

    ts = (
        "// Real studio product cutouts & official logo from naqi.sa, generated by make_products.py.\n"
        f"export const PRODUCT_IMAGES: Record<string, string> = {json.dumps(images)};\n\n"
        f"export const PRODUCT_SPECS: Record<string, {{ sku: string; tag: string; arFull: string }}> = {json.dumps(specs, ensure_ascii=False)};\n\n"
        f"export const NAQI_OFFICIAL_LOGO = {json.dumps(logo_uri)};\n"
    )
    OUT_TS.parent.mkdir(parents=True, exist_ok=True)
    OUT_TS.write_text(ts, encoding="utf-8")
    print(f"Wrote {OUT_TS} ({len(ts) / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
