"""Render 2x retina PNG backgrounds and transparent bookmark popups for the 4 native Naqi pages.

Uses Playwright with installed Microsoft Edge (`channel="msedge"`) — zero browser download required.
Run: python tools/make_backgrounds.py
"""
import asyncio
import re
import sys
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import layout as L  # noqa: E402

OUT = ROOT / "pbip_assets"
OUT.mkdir(parents=True, exist_ok=True)
src = (ROOT / "visual" / "src" / "core.ts").read_text(encoding="utf-8")
ICONS = dict(re.findall(r'^\s+(\w+): "([^"]+)",?$', src.split("const ICONS")[1].split("};")[0], flags=re.M))

NILE, NILE2, GOLD, INK, INK2, MUTED, LINE, CANVAS = "#186F9A", "#2B93C4", "#E2960E", "#162A33", "#4A626E", "#7D939E", "#D8E6EE", "#F2F7FA"
RAIL_BG = "#0C2D3F"

DROPLET = (
    '<svg viewBox="0 0 40 42" width="{w}" height="{h}">'
    '<defs><linearGradient id="dq{u}" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#4CC3F7"/><stop offset="0.55" stop-color="#186F9A"/><stop offset="1" stop-color="#0C2D3F"/>'
    '</linearGradient></defs>'
    '<path d="M20 2 C20 2 5 19.5 5 27.5 a15 15 0 0 0 30 0 C35 19.5 20 2 20 2Z" fill="url(#dq{u})"/>'
    '<path d="M10 27.5 c4.5 -5 10.5 -5 15 0 s8.5 5 10 0" fill="none" stroke="#FFFFFF" stroke-width="2.5" stroke-linecap="round" opacity=".92"/>'
    '<path d="M12.5 33 c3.5 -3 7.5 -3 11 0 s6 3 8 0" fill="none" stroke="#F5C35B" stroke-width="2" stroke-linecap="round" opacity=".95"/>'
    '<circle cx="15" cy="19.5" r="2.2" fill="#FFFFFF" opacity=".6"/></svg>'
)


def droplet(w, h, u):
    return DROPLET.format(w=w, h=h, u=u)


def icon(name, color, size=16, stroke=1.9):
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{stroke}" '
        f'stroke-linecap="round" stroke-linejoin="round"><path d="{ICONS[name]}"/></svg>'
    )


CSS = f"""
*{{box-sizing:border-box}}html,body{{margin:0;width:1280px;height:720px;font-family:'Segoe UI',sans-serif;overflow:hidden}}
.abs{{position:absolute}}
.canvas{{left:0;top:0;width:1280px;height:720px;background:{CANVAS}}}
.canvas:before{{content:"";position:absolute;right:-120px;top:-160px;width:540px;height:440px;border-radius:50%;
  background:radial-gradient(closest-side,rgba(43,147,196,.11),rgba(43,147,196,0))}}
.canvas:after{{content:"";position:absolute;left:120px;bottom:-180px;width:520px;height:380px;border-radius:50%;
  background:radial-gradient(closest-side,rgba(226,150,14,.06),rgba(226,150,14,0))}}
.rail{{left:0;top:0;width:{L.SIDE}px;height:720px;background:{RAIL_BG}}}
.mark{{position:absolute;left:19px;top:16px;width:46px;height:46px;border-radius:14px;display:grid;place-items:center;
  background:linear-gradient(140deg,{NILE2},{NILE} 60%,#0C2D3F);box-shadow:0 8px 18px -8px rgba(24,111,154,.75)}}
.nav{{position:absolute;left:8px;width:68px;border-radius:14px;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;
  color:#9FBCCE;font:700 10.5px 'Segoe UI';text-align:center;line-height:1.1}}
.nav small{{font:600 9.5px 'Segoe UI';color:#6F93AA;direction:rtl}}
.nav.on{{background:linear-gradient(140deg,{NILE2},{NILE});color:#fff;box-shadow:0 8px 18px -8px rgba(43,147,196,.85)}}
.nav.on small{{color:#D4EBF7}}
.rfoot{{position:absolute;bottom:18px;width:100%;text-align:center}}
.rfoot b{{display:block;font:800 11px 'Segoe UI';color:#F5C35B;letter-spacing:.08em}}.rfoot span{{font:600 9.5px 'Segoe UI';color:#6F93AA}}
.crumb{{font:700 9px 'Segoe UI';letter-spacing:.22em;color:#B87609}}.crumb b{{color:{NILE};font-weight:800}}
.h1{{font:800 22px 'Segoe UI';color:{INK};white-space:nowrap;letter-spacing:-.005em}}
.h1 span{{font:700 15.5px 'Segoe UI';color:#E2960E;margin-left:10px}}
.sub{{font:500 10.8px 'Segoe UI';color:{MUTED};white-space:nowrap}}
.ask{{border-radius:20px;display:flex;align-items:center;justify-content:center;gap:8px;font:700 12.5px 'Segoe UI';color:#fff;
  background:linear-gradient(135deg,{NILE2},{NILE} 55%,{RAIL_BG});box-shadow:0 10px 20px -10px rgba(24,111,154,.9)}}
.ask i{{width:22px;height:22px;border-radius:50%;background:rgba(255,255,255,.16);display:grid;place-items:center}}
.clear{{border-radius:16px;display:flex;align-items:center;justify-content:center;font:700 10.5px 'Segoe UI';color:{INK2};
  background:#FFFFFF;border:1px solid {LINE}}}
.card{{position:absolute;background:#fff;border:1px solid {LINE};border-radius:14px;box-shadow:0 6px 16px -12px rgba(12,45,63,.30)}}
.tile{{overflow:hidden}}
.tile:after{{content:"";position:absolute;left:0;top:0;bottom:0;width:3.5px;background:linear-gradient({NILE2},{GOLD});opacity:.95}}
.tile .ic{{position:absolute;left:12px;top:10px;width:26px;height:26px;border-radius:8px;background:#E8F2F8;display:grid;place-items:center}}
.tile .lb{{position:absolute;left:46px;top:15px;right:30px;font:600 11px/1.2 'Segoe UI';color:{INK2};white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.tile .go{{position:absolute;right:9px;top:10px;width:17px;height:17px;border-radius:50%;background:#E8F2F8;display:grid;place-items:center;
  font:700 11px/1 'Segoe UI';color:{NILE}}}
.panel{{border-radius:16px}}
.panel .ic{{position:absolute;left:14px;top:12px;width:26px;height:26px;border-radius:8px;background:#E8F2F8;display:grid;place-items:center}}
.panel h3{{position:absolute;left:48px;top:9px;margin:0;font:700 13px 'Segoe UI';color:{INK};white-space:nowrap}}
.panel p{{position:absolute;left:48px;top:27px;margin:0;font:500 10px 'Segoe UI';color:{MUTED};white-space:nowrap}}
.read{{background:linear-gradient(180deg,#FFFFFF 0,#FFFFFF 60%,#F7FBFD 100%)}}
.read .ic{{background:linear-gradient(140deg,#F0AD31,{GOLD});}}
.read h3 span{{font:700 11.5px 'Segoe UI';color:#B87609;margin-left:6px}}
.dim{{left:0;top:0;width:1280px;height:720px;background:rgba(12,45,63,.44)}}
.pop{{position:absolute;border-radius:18px;background:#fff;border:1px solid {LINE};box-shadow:0 30px 60px -24px rgba(12,45,63,.55);overflow:hidden}}
.pop .eyebrow{{position:absolute;left:62px;top:13px;font:700 8.5px 'Segoe UI';letter-spacing:.22em;color:#B87609}}
.pop h2{{position:absolute;left:62px;top:25px;margin:0;font:800 17px 'Segoe UI';color:{INK}}}
.pop .pic{{position:absolute;left:20px;top:14px;width:32px;height:32px;border-radius:10px;background:linear-gradient(140deg,{NILE2},{NILE});display:grid;place-items:center}}
.pop .rule{{position:absolute;left:20px;right:20px;top:58px;height:1px;background:#E1EDF4}}
.x{{position:absolute;border-radius:50%;background:#F6FAFC;border:1px solid {LINE};color:{INK2};display:grid;place-items:center;font:400 17px/1 'Segoe UI'}}
"""


def rail(active):
    items = "".join(
        f'<div class="nav{" on" if k == active else ""}" style="top:{y}px;height:{h}px">'
        f'{icon(ic, "#FFFFFF" if k == active else "#9FBCCE", 20)}<span>{en}</span><small>{ar}</small></div>'
        for (k, _x, y, _w, h), (_k, en, ar, ic) in zip(L.nav_boxes(), L.RAIL))
    return (f'<div class="abs rail"><div class="mark">{droplet(28, 30, "r")}</div>{items}'
            f'<div class="rfoot"><b>NAQI</b><span>live model</span></div></div>')


def header(p):
    x0 = L.X0
    ask = L.ASK
    out = (f'<div class="abs crumb" style="left:{x0}px;top:13px">NAQI MARKET INTELLIGENCE&nbsp;&nbsp;·&nbsp;&nbsp;<b>0{p["n"]}</b> / 05</div>'
           f'<div class="abs h1" style="left:{x0 - 1}px;top:24px">{p["title"]}<span>{p["ar"]}</span></div>'
           f'<div class="abs sub" style="left:{x0}px;top:56px">{p["sub"]}</div>'
           f'<div class="abs ask" style="left:{ask[0]}px;top:{ask[1]}px;width:{ask[2]}px;height:{ask[3]}px">'
           f'<i>{icon("spark", "#FFFFFF", 13, 2.2)}</i>Ask AI</div>')
    if p.get("slicers"):
        c = L.CLEAR
        out += f'<div class="abs clear" style="left:{c[0]}px;top:{c[1]}px;width:{c[2]}px;height:{c[3]}px">Clear ✕</div>'
    return out


def tile(box, en, ar, ic):
    x, y, w, h = box
    return (f'<div class="card tile" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">'
            f'<div class="ic">{icon(ic, NILE, 15, 2)}</div><div class="lb">{en}</div><div class="go">›</div></div>')


def panel(box, title, sub, ic):
    x, y, w, h = box
    return (f'<div class="card panel" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"><div class="ic">{icon(ic, NILE, 15, 2)}</div>'
            f'<h3>{title}</h3><p>{sub}</p></div>')


def read_panel():
    x, y, w, h = L.READ
    return (f'<div class="card panel read" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"><div class="ic">{icon("spark", "#FFFFFF", 15, 2.2)}</div>'
            f'<h3>The read<span>الخلاصة</span></h3><p>Numbered notes from the model\'s numbers</p></div>')


def page_html(key, p):
    tiles = "".join(tile(*t) for t in p["tiles"])
    panels = "".join(panel(*q) for q in p["panels"])
    return (f"<!doctype html><meta charset=utf-8><style>{CSS}</style><div class='abs canvas'></div>"
            f"{rail(key)}{header(p)}{tiles}{panels}{read_panel()}")


def popup_html(title, page_title):
    x, y, w, h = L.POPUP
    cx, cy, cw, ch = L.POPUP_CLOSE
    return (f"<!doctype html><meta charset=utf-8><style>{CSS}html,body{{background:transparent}}</style>"
            f"<div class='abs dim'></div><div class='pop' style='left:{x}px;top:{y}px;width:{w}px;height:{h}px'>"
            f"<div class='pic'>{icon('spark', '#FFFFFF', 16, 2.2)}</div><div class='eyebrow'>{page_title.upper()} · DETAILS</div>"
            f"<h2>{title}</h2><div class='rule'></div></div>"
            f"<div class='x' style='left:{cx}px;top:{cy}px;width:{cw}px;height:{ch}px'>×</div>")


def ai_html():
    x, y, w, h = L.AI_PANEL
    cx, cy, cw, ch = L.AI_CLOSE
    return (f"<!doctype html><meta charset=utf-8><style>{CSS}html,body{{background:transparent}}</style>"
            f"<div class='abs dim' style='background:rgba(12,45,63,.30)'></div>"
            f"<div class='pop' style='left:{x - 8}px;top:{y - 34}px;width:{w + 16}px;height:{h + 42}px'>"
            f"<div class='abs' style='left:16px;top:9px;font:800 12.5px Segoe UI;color:{INK}'>"
            f"<span style='color:{NILE}'>✦</span> Ask Naqi AI <span style='font-weight:600;color:#B87609;margin-left:6px'>بالعربي أو الإنجليزي</span></div></div>"
            f"<div class='x' style='left:{cx}px;top:{cy}px;width:{cw}px;height:{ch + 4}px;font-size:15px'>×</div>")


MARK = (
    f"<!doctype html><meta charset=utf-8><style>html,body{{margin:0;background:transparent}}"
    f".m{{width:92px;height:92px;border-radius:26px;display:grid;place-items:center;"
    f"background:linear-gradient(140deg,{NILE2},{NILE} 60%,{RAIL_BG})}}</style>"
    f"<div class='m'>{droplet(56, 58, 'm')}</div>"
)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="msedge", headless=True)
        pg = await b.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
        made = []
        for key, spec in L.PAGES.items():
            await pg.set_content(page_html(key, spec))
            await pg.screenshot(path=str(OUT / f"bg_{key}.png"))
            made.append(f"bg_{key}.png")
            for pk, title in spec["popups"].items():
                await pg.set_content(popup_html(title, spec["title"]))
                await pg.screenshot(path=str(OUT / f"pop_{key}_{pk}.png"), omit_background=True)
                made.append(f"pop_{key}_{pk}.png")
        await pg.set_content(ai_html())
        await pg.screenshot(path=str(OUT / "pop_ai.png"), omit_background=True)
        made.append("pop_ai.png")
        mp = await b.new_page(viewport={"width": 92, "height": 92}, device_scale_factor=2)
        await mp.set_content(MARK)
        await mp.screenshot(path=str(OUT / "logo_mark.png"), omit_background=True)
        await b.close()
    print("rendered:", ", ".join(made))


if __name__ == "__main__":
    asyncio.run(main())
