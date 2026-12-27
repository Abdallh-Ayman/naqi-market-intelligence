"use strict";

import * as d3 from "d3";
import powerbi from "powerbi-visuals-api";
import { Ctx, DataLike, T, Tip, clear, esc, fmtNum, h, mix, uid } from "./core";
import { SAUDI } from "./saudiGeo";

interface Gov {
    code: string; name: string; ar: string; region: string; urban: number;
    leader: string; leaderShare: number; leaderColor: string; runner: string; runnerShare: number;
    focus: string; focusShare: number; focusColor: string;
    id: powerbi.visuals.ISelectionId; feature: d3.GeoPermissibleObjects;
}

const BIG_LABELS = new Set(["SA-01", "SA-02", "SA-03", "SA-04", "SA-05", "SA-06", "SA-07", "SA-08", "SA-10", "SA-12"]);
const INSET_LABELS = new Set(["SA-09", "SA-11", "SA-14"]);
const selected = new Set<string>();

function feature(code: string): d3.GeoPermissibleObjects {
    const rings = (SAUDI[code] || []).map(r => {
        let a = 0;
        for (let i = 0; i < r.length - 1; i++) a += r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1];
        return a > 0 ? [...r].reverse() : r; // d3-geo expects clockwise exteriors
    });
    return { type: "Feature", properties: { code }, geometry: { type: "MultiPolygon", coordinates: rings.map(r => [r]) } } as unknown as d3.GeoPermissibleObjects;
}

const shortName = (s: string) => s.replace("Eastern Province", "Eastern").replace("Northern Borders", "N. Borders").replace("Al Madinah", "Madinah");
const shortBrand = (s: string) => s.replace("Naqi Self-Fill Dispenser", "Self-Fill").replace("Naqi Black Edition", "Black Ed.").replace("Naqi Silver Q", "Silver Q").replace("Naqi Digital Plus", "Digital+").replace("Periodic Maintenance", "SLA Care").replace("Naqi App & Web", "App & Web").replace("Showrooms & B2B", "Retail/B2B");

export function renderMap(ctx: Ctx, d: DataLike) {
    clear(ctx.el);
    const root = h("div", "ep-map", undefined, ctx.el);
    const head = h("div", "ep-car-head", undefined, root);
    const titleEl = h("div", "ep-cardtitle", "", head);
    const note = h("div", "ep-car-note", ctx.subtitle || "Demand share by Saudi administrative region (13 regions)", head);

    const govs: Gov[] = d.rows.map((r, i) => ({
        code: d.s(r, "GovCode"), name: d.s(r, "Governorate"), ar: d.s(r, "GovernorateAR"), region: d.s(r, "Region"),
        urban: d.n(r, "UrbanPop"),
        leader: d.s(r, "Leader"), leaderShare: d.n(r, "Leader Share"), leaderColor: d.s(r, "Leader Color") || T.nile,
        runner: d.s(r, "Runner Up"), runnerShare: d.n(r, "Runner Share"),
        focus: d.s(r, "Focus Brand"), focusShare: d.n(r, "Focus Share"), focusColor: d.s(r, "Focus Color") || T.nile,
        id: d.table ? ctx.host.createSelectionIdBuilder().withTable(d.table, i).createSelectionId() : (null as unknown as powerbi.visuals.ISelectionId),
        feature: feature(d.s(r, "GovCode"))
    })).filter(g => SAUDI[g.code]);
    if (!govs.length) { h("div", "ep-empty", "Add region fields", root); return; }

    const focus = govs.find(g => g.focus)?.focus || "";
    const focusColor = T.nile;
    const freq = new Map<string, number>();
    govs.forEach(g => freq.set(g.leader, (freq.get(g.leader) || 0) + 1));
    const order = [...freq.entries()].sort((a, b) => b[1] - a[1]).map(e => e[0]);
    const pal = new Map<string, string>(order.map((b, i) => [b, [T.nile, T.gold, "#1E293B", "#526D7A"][Math.min(i, 3)]]));
    govs.forEach(g => { g.leaderColor = pal.get(g.leader) || T.nile; });
    titleEl.textContent = ctx.title || (focus ? `Where ${focus} leads in Saudi Arabia` : "Leading Naqi product/channel by region");
    const shares = govs.map(g => g.focusShare).filter(isFinite);
    const [lo, hi] = d3.extent(shares) as [number, number];
    const ramp = (v: number) => mix("#E8F2F8", focusColor, 0.14 + 0.86 * (hi > lo ? (v - lo) / (hi - lo) : 1));
    const fill = (g: Gov) => {
        if (focus) return isFinite(g.focusShare) ? ramp(g.focusShare) : "#E5EFF5";
        const lead = isFinite(g.runnerShare) ? g.leaderShare - g.runnerShare : g.leaderShare;
        return mix(g.leaderColor, "#EDF4F8", Math.max(0.08, 0.72 - lead * 1.9));
    };

    const W = ctx.width, H = Math.max(120, ctx.height - 46);
    const svg = d3.select(root).append("svg").attr("width", W).attr("height", H).attr("class", "ep-svg");
    const fc = { type: "FeatureCollection", features: govs.map(g => g.feature) } as unknown as d3.ExtendedFeatureCollection;
    const wide = W / H > 1.25;
    const insetW = wide ? Math.min(W * 0.36, 265) : W - 16;
    const insetH = wide ? insetW * 0.62 : Math.min(H * 0.34, insetW * 0.56);
    const ix = wide ? W - insetW - 8 : 8, iy = wide ? 8 : H - insetH - 30;
    const proj = d3.geoMercator().fitExtent(wide ? [[8, 8], [ix - 14, H - 30]] : [[8, 4], [W - 8, iy - 10]], fc);
    const path = d3.geoPath(proj);
    const tip = new Tip(root);

    const tipHtml = (g: Gov) => {
        const main = focus
            ? `<div class="ep-tip-r"><i style="background:${focusColor}"></i>${esc(focus)}<b>${(g.focusShare * 100).toFixed(0)}%</b></div>`
            : `<div class="ep-tip-r"><i style="background:${g.leaderColor}"></i>${esc(g.leader)}<b>${(g.leaderShare * 100).toFixed(0)}%</b></div>` +
              (g.runner ? `<div class="ep-tip-r"><i style="background:${pal.get(g.runner) || "#9BB6C4"}"></i>${esc(g.runner)}<b>${(g.runnerShare * 100).toFixed(0)}%</b></div>` : "");
        return `<div class="ep-tip-h">${esc(g.name)} <span class="ep-ar">${esc(g.ar)}</span></div><div class="ep-tip-sub">${esc(g.region)} · ${fmtNum(g.urban)} urban pop.</div>${main}`;
    };
    const onClick = (ev: MouseEvent, g: Gov) => {
        ev.stopPropagation();
        const multi = ev.ctrlKey || ev.metaKey;
        if (!multi) { const had = selected.has(g.code) && selected.size === 1; selected.clear(); if (!had) selected.add(g.code); }
        else if (selected.has(g.code)) selected.delete(g.code); else selected.add(g.code);
        const ids = govs.filter(x => selected.has(x.code)).map(x => x.id);
        if (d.table) { if (ids.length) ctx.selection.select(ids, false); else ctx.selection.clear(); }
        paint();
    };

    const drawLayer = (layer: d3.Selection<SVGGElement, unknown, null, undefined>, p: d3.GeoPath, labels: Set<string>, small: boolean) => {
        layer.selectAll("path").data(govs).join("path")
            .attr("d", g => p(g.feature as d3.GeoPermissibleObjects) || "")
            .attr("fill", g => fill(g)).attr("stroke", "#FFFFFF").attr("stroke-width", small ? 1.1 : 1.1).attr("class", "ep-gov").attr("data-code", g => (small ? "i-" : "") + g.code)
            .on("mousemove", (ev: MouseEvent, g) => tip.show(tipHtml(g), ev))
            .on("mouseleave", () => tip.hide())
            .on("click", onClick);
        layer.selectAll("text").data(govs.filter(g => labels.has(g.code))).join("text")
            .attr("class", "ep-maplab").attr("text-anchor", "middle")
            .attr("transform", g => { const c = p.centroid(g.feature as d3.GeoPermissibleObjects); return `translate(${c[0]},${c[1]})`; })
            .each(function (g) {
                const t = d3.select(this);
                t.selectAll("*").remove();
                t.append("tspan").attr("x", 0).attr("dy", "-0.15em").text(shortName(g.name));
                const v = focus ? g.focusShare : g.leaderShare;
                if (isFinite(v)) t.append("tspan").attr("x", 0).attr("dy", "1.15em").attr("class", "ep-maplab-v").text(`${(v * 100).toFixed(0)}%`);
            });
    };

    const main = svg.append("g");
    drawLayer(main, path, BIG_LABELS, false);

    // Southern Highlands zoom inset (Asir, Jazan, Al Bahah) where polygons are compact
    const south = { type: "MultiPoint", coordinates: [[40.4, 16.2], [44.6, 20.6]] } as unknown as d3.GeoPermissibleObjects;
    const iproj = d3.geoMercator().fitExtent([[ix + 8, iy + 24], [ix + insetW - 8, iy + insetH - 6]], south);
    const ipath = d3.geoPath(iproj);
    const cid = uid("clip");
    svg.append("defs").append("clipPath").attr("id", cid).append("rect").attr("x", ix).attr("y", iy).attr("width", insetW).attr("height", insetH).attr("rx", 10);
    const inset = svg.append("g");
    inset.append("rect").attr("x", ix).attr("y", iy).attr("width", insetW).attr("height", insetH).attr("rx", 10).attr("fill", "#F6FAFC").attr("stroke", T.line);
    const il = inset.append("g").attr("clip-path", `url(#${cid})`);
    drawLayer(il, ipath, INSET_LABELS, true);
    inset.append("text").attr("x", ix + 10).attr("y", iy + 15).attr("class", "ep-inset-t").text("South Zoom · عسير وجازان والباحة");
    const b0 = proj([40.4, 20.6])!, b1 = proj([44.6, 16.2])!;
    main.append("rect").attr("x", b0[0]).attr("y", b0[1]).attr("width", Math.max(4, b1[0] - b0[0])).attr("height", Math.max(4, b1[1] - b0[1]))
        .attr("fill", "none").attr("stroke", T.ink2).attr("stroke-dasharray", "3 2").attr("rx", 3).style("pointer-events", "none");

    const listTop = iy + insetH + 14 + 46, listH = H - (iy + insetH + 14) - 40;
    if (wide && listH > 86) {
        const list = h("div", "ep-map-list", undefined, root);
        Object.assign(list.style, { left: ix + "px", top: listTop + "px", width: insetW + "px", height: listH + "px" });
        const rowsN = Math.max(3, Math.min(6, Math.floor((listH - 22) / 25)));
        if (focus) {
            h("div", "ep-map-lt", `Top regions · ${shortBrand(focus)}`, list);
            govs.filter(g => isFinite(g.focusShare)).sort((a, b) => b.focusShare - a.focusShare).slice(0, rowsN).forEach(g => {
                const r = h("div", "ep-map-row", undefined, list);
                h("span", "ep-map-g", shortName(g.name), r);
                const b = h("span", "ep-map-bar", undefined, r);
                const f = h("i", "", undefined, b); f.style.width = (g.focusShare / (hi || 1)) * 100 + "%"; f.style.background = focusColor;
                h("b", "", `${(g.focusShare * 100).toFixed(0)}%`, r);
            });
        } else {
            h("div", "ep-map-lt", "Tightest races · lead in pts", list);
            govs.filter(g => isFinite(g.runnerShare)).sort((a, b) => (a.leaderShare - a.runnerShare) - (b.leaderShare - b.runnerShare)).slice(0, rowsN).forEach(g => {
                const r = h("div", "ep-map-row", undefined, list);
                h("span", "ep-map-g", shortName(g.name), r);
                const b = h("span", "ep-map-bar ep-map-duo", undefined, r);
                const a1 = h("i", "", undefined, b); a1.style.width = g.leaderShare * 100 + "%"; a1.style.background = g.leaderColor;
                const a2 = h("i", "", undefined, b); a2.style.width = g.runnerShare * 100 + "%"; a2.style.background = pal.get(g.runner) || "#9BB6C4";
                h("b", "", `${shortBrand(g.leader)} +${((g.leaderShare - g.runnerShare) * 100).toFixed(0)}`, r);
            });
        }
    }

    const lg = h("div", "ep-legend", undefined, root);
    if (focus) {
        h("span", "", `${(lo * 100).toFixed(0)}%`, lg);
        const bar = h("span", "ep-ramp", undefined, lg);
        bar.style.background = `linear-gradient(90deg, ${ramp(lo)}, ${ramp(hi)})`;
        h("span", "", `${(hi * 100).toFixed(0)}%`, lg);
    } else {
        const leaders = [...new Map(govs.map(g => [g.leader, g.leaderColor])).entries()];
        leaders.forEach(([name, col]) => { const c = h("span", "ep-chip", undefined, lg); const sw = h("i", "", undefined, c); sw.style.background = col; c.appendChild(document.createTextNode(shortBrand(name))); });
        h("span", "ep-legend-note", "darker = bigger lead", lg);
    }
    h("span", "ep-legend-note", "Click a region to filter", lg);

    const paint = () => {
        svg.selectAll<SVGPathElement, Gov>("path.ep-gov")
            .attr("opacity", g => !selected.size || selected.has(g.code) ? 1 : 0.30)
            .attr("stroke", g => selected.has(g.code) ? T.ink : "#FFFFFF")
            .attr("stroke-width", g => selected.has(g.code) ? 1.9 : 1);
    };
    svg.on("click", () => { selected.clear(); if (d.table) ctx.selection.clear(); paint(); });
    paint();
    if (ctx.first) svg.selectAll("path.ep-gov").attr("opacity", 0).transition().delay((_, i) => i * 25).duration(450).attr("opacity", 1);
    note.title = "Saudi 13 administrative regions (geoBoundaries SAU ADM1, CC BY 4.0)";
}
