"use strict";

import { Ctx, DataLike, T, clear, countUp, esc, h, setMarkup, uid } from "./core";
import { LOGOS } from "./logos";
import { NAQI_OFFICIAL_LOGO, PRODUCT_IMAGES, PRODUCT_SPECS } from "./products";

interface Item { brand: string; ar: string; company: string; origin: string; shape: string; share: number; i21: number; i12: number; }

export const STYLE: Record<string, { body: string; ink: string; wave: string; l1: string; l2: string; badge: string; logo?: "color" | "white" }> = {
    "Naqi Silver Q": { body: "#186F9A", ink: "#FFFFFF", wave: "#4CC3F7", l1: "SILVER Q", l2: "7-STAGE RO", badge: "08 TDS", logo: "white" },
    "Naqi Black Edition": { body: "#1E293B", ink: "#FFFFFF", wave: "#E2960E", l1: "BLACK", l2: "SMART RO", badge: "06 TDS", logo: "white" },
    "Naqi Digital Plus": { body: "#2B93C4", ink: "#FFFFFF", wave: "#BCE8FA", l1: "DIGITAL+", l2: "TDS SCREEN", badge: "09 TDS", logo: "white" },
    "Naqi Self-Fill Dispenser": { body: "#0C2D3F", ink: "#FFFFFF", wave: "#E2960E", l1: "SELF-FILL", l2: "DISPENSER", badge: "HOT/COLD", logo: "white" },
    "Naqi Deiratna": { body: "#8C7A5B", ink: "#FFFFFF", wave: "#E8DCC6", l1: "DEIRATNA", l2: "HOME FILTER", badge: "12 TDS", logo: "white" },
    "Naqi App & Web": { body: "#186F9A", ink: "#FFFFFF", wave: "#4CC3F7", l1: "NAQI APP", l2: "DIRECT WEB", badge: "ONLINE", logo: "white" },
    "Periodic Maintenance": { body: "#E2960E", ink: "#FFFFFF", wave: "#FFF0CC", l1: "SLA CARE", l2: "6M FILTER", badge: "AUTO 6M", logo: "white" },
    "Telesales & WhatsApp": { body: "#168A46", ink: "#FFFFFF", wave: "#A7F3C0", l1: "CRM DESK", l2: "WHATSAPP", badge: "24/7", logo: "white" },
    "Snapchat & TikTok Ads": { body: "#2B93C4", ink: "#FFFFFF", wave: "#E2960E", l1: "SOCIAL ADS", l2: "PAID MEDIA", badge: "ROAS", logo: "white" },
    "Showrooms & B2B": { body: "#526D7A", ink: "#FFFFFF", wave: "#CBDCE4", l1: "RETAIL", l2: "BRANCH & B2B", badge: "KSA", logo: "white" },
};

// 3D Service & Acquisition Channel Card SVG (used on the After-Sales & Channels tab)
function channelCardSVG(name: string): string {
    const s = STYLE[name] || { body: T.nile, ink: "#FFFFFF", wave: T.gold, l1: name, l2: "CHANNEL", badge: "LIVE" };
    const i = uid("k");
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 112 206">
<defs>
  <linearGradient id="ks${i}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".35"/></linearGradient>
</defs>
<ellipse cx="56" cy="196" rx="42" ry="6.5" fill="#0C2D3F" opacity=".20"/>
<rect x="14" y="28" width="84" height="162" rx="18" fill="${s.body}"/>
<rect x="20" y="34" width="72" height="150" rx="13" fill="none" stroke="#FFFFFF" stroke-opacity=".22" stroke-width="1.2"/>
<rect x="40" y="40" width="32" height="5" rx="2.5" fill="#000" opacity=".25"/>
<circle cx="56" cy="86" r="24" fill="#FFFFFF" opacity=".16"/>
<path d="M56 68 C56 68 44 82 44 90 a12 12 0 0 0 24 0 C68 82 56 68 56 68Z" fill="#FFFFFF"/>
<path d="M47 90 c3.5 -3.5 7.5 -3.5 11 0 s6 3.5 7 0" fill="none" stroke="${s.body}" stroke-width="2.2" stroke-linecap="round"/>
<rect x="28" y="122" width="56" height="17" rx="8.5" fill="${s.wave}" opacity=".9"/>
<text x="56" y="133.5" text-anchor="middle" font-family="Segoe UI,sans-serif" font-weight="800" font-size="8" fill="#0C2D3F" letter-spacing=".8">${esc(s.badge)}</text>
<text x="56" y="156" text-anchor="middle" font-family="Segoe UI Black,Arial Black,sans-serif" font-weight="900" font-size="11.5" fill="${s.ink}">${esc(s.l1)}</text>
<text x="56" y="169" text-anchor="middle" font-family="Segoe UI,sans-serif" font-weight="700" font-size="6.8" letter-spacing="1.2" fill="${s.ink}" opacity=".85">${esc(s.l2)}</text>
<rect x="14" y="28" width="84" height="162" rx="18" fill="url(#ks${i})"/>
</svg>`;
}

const st = { raf: 0, angle: 0, front: -1, next: 0, busy: false, hover: false };

function ease(t: number) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; }

export function renderCarousel(ctx: Ctx, d: DataLike) {
    cancelAnimationFrame(st.raf);
    clear(ctx.el);
    const items: Item[] = d.rows.map(r => ({
        brand: d.s(r, "Brand"), ar: d.s(r, "BrandAR"), company: d.s(r, "Company"), origin: d.s(r, "Origin"), shape: d.s(r, "Shape"),
        share: d.n(r, "Share of Search"), i21: d.n(r, "Interest 2021"), i12: d.n(r, "Interest Last 12M")
    })).filter(x => x.brand).sort((a, b) => (b.share || 0) - (a.share || 0));
    const root = h("div", "ep-car", undefined, ctx.el);
    const head = h("div", "ep-car-head", undefined, root);
    h("div", "ep-cardtitle", ctx.title || "Demand share, last 12 months", head);
    h("div", "ep-car-note", ctx.subtitle || "Official naqi.sa product lineup · simulated 12M demand share · click any unit", head);
    if (!items.length) { h("div", "ep-empty", "Add brand fields", root); return; }

    const stage = h("div", "ep-car-stage", undefined, root);
    const floor = h("div", "ep-car-floor", undefined, stage);
    const canH = Math.max(112, Math.min(188, ctx.height - 186));
    stage.style.height = canH + 22 + "px";
    floor.style.top = Math.round(canH * 0.78) + "px";

    const nodes = items.map((it, i) => {
        const photo = PRODUCT_IMAGES[it.brand];
        const n = h("div", "ep-can" + (photo ? " is-photo" : ""), undefined, stage);
        n.style.height = canH + "px";
        if (photo) {
            const w = Math.round(canH * 0.88);
            n.style.width = w + "px";
            n.style.marginLeft = -Math.round(w / 2) + "px";
            const img = h("img", "ep-prod-img", undefined, n);
            img.src = photo;
            img.alt = it.brand;
            img.draggable = false;
        } else {
            const w = Math.round(canH * 0.54);
            n.style.width = w + "px";
            n.style.marginLeft = -Math.round(w / 2) + "px";
            setMarkup(n, channelCardSVG(it.brand), true);
        }
        n.title = `${it.brand}: ${(it.share * 100).toFixed(1)}%`;
        n.onclick = () => rotateTo(i);
        return n;
    });

    const dots = h("div", "ep-car-dots", undefined, root);
    const dd = items.map(() => h("i", "", undefined, dots));

    const cap = h("div", "ep-car-cap2", undefined, root);
    const capLeft = h("div", "ep-car-left", undefined, cap);
    const big = h("div", "ep-car-share2", undefined, capLeft);
    const bigSub = h("div", "ep-car-sharesub", "12M demand share", capLeft);
    const meta = h("div", "ep-car-meta", undefined, cap);

    const n = items.length;
    const Rx = Math.min(ctx.width * 0.36, 270);
    const layout = () => {
        let best = -2, bi = 0;
        nodes.forEach((el, i) => {
            const th = st.angle + (i * 2 * Math.PI) / n;
            const z = Math.cos(th), s = 0.50 + 0.50 * ((z + 1) / 2);
            el.style.transform = `translate3d(${Math.sin(th) * Rx}px, ${-(1 - z) * 10}px, 0) scale(${s})`;
            el.style.zIndex = String(Math.round(z * 100) + 100);
            el.style.opacity = String(0.32 + 0.68 * ((z + 1) / 2));
            if (z > best) { best = z; bi = i; }
        });
        if (bi !== st.front) { st.front = bi; caption(items[bi]); dd.forEach((x, k) => x.classList.toggle("on", k === bi)); }
    };
    const caption = (it: Item) => {
        countUp(big, (it.share * 100).toFixed(1) + "%", 550);
        clear(meta);
        const photo = PRODUCT_IMAGES[it.brand];
        const spec = PRODUCT_SPECS[it.brand];
        const L = LOGOS[it.brand];
        if (photo) {
            const top = h("div", "ep-car-top", undefined, meta);
            const brandLogo = h("img", "ep-naqi-wordmark", undefined, top);
            brandLogo.src = NAQI_OFFICIAL_LOGO;
            brandLogo.alt = "Naqi";
            if (spec) h("span", "ep-badge is-spec", spec.tag, top);
            bigSub.textContent = spec ? `SKU ${spec.sku} · 12M share` : "12M demand share";
        } else {
            if (L) {
                const plate = h("div", "ep-plate sm", undefined, meta);
                const img = h("img", "", undefined, plate);
                img.src = L.color;
                img.alt = it.brand;
            }
            bigSub.textContent = "12M channel share";
        }
        const nm = h("div", "ep-car-name2", undefined, meta);
        h("span", "ep-car-ar2", spec ? spec.arFull : it.ar, nm);
        h("b", "", it.brand, nm);
        const line = h("div", "ep-car-co2", undefined, meta);
        h("span", "ep-badge is-eg", it.origin, line);
        const ratio = it.i21 > 0.05 ? it.i12 / it.i21 : NaN;
        const txt = !isFinite(ratio) ? (it.i12 > 0.05 ? "new launch" : "")
            : ratio >= 1.15 ? `${ratio.toFixed(1)}x demand vs 2021` : ratio <= 0.87 ? `${((1 - ratio) * 100).toFixed(0)}% below 2021` : "steady since 2021";
        if (txt) h("span", "ep-car-d2" + (ratio >= 1.15 ? " up" : ratio <= 0.87 ? " down" : ""), txt, line);
    };
    const rotateTo = (i: number) => {
        const step = (2 * Math.PI) / n, cur = st.angle;
        let target = -i * step;
        target = cur + ((((target - cur) % (2 * Math.PI)) + 3 * Math.PI) % (2 * Math.PI)) - Math.PI;
        const t0 = performance.now();
        st.busy = true;
        const tick = (now: number) => {
            const k = Math.min(1, (now - t0) / 900);
            st.angle = cur + (target - cur) * ease(k);
            if (k < 1) requestAnimationFrame(tick); else { st.busy = false; st.next = performance.now() + 2600; }
        };
        requestAnimationFrame(tick);
    };
    stage.onmouseenter = () => { st.hover = true; };
    stage.onmouseleave = () => { st.hover = false; st.next = performance.now() + 1200; };
    st.angle = 0; st.front = -1; st.busy = false; st.next = performance.now() + 2600;
    const loop = (now: number) => {
        if (!st.hover && !st.busy && now > st.next) rotateTo((st.front + 1) % n);
        layout();
        st.raf = requestAnimationFrame(loop);
    };
    st.raf = requestAnimationFrame(loop);
}
