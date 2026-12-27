<div align="center">

<img src="docs/banner.svg" width="100%" alt="Naqi Market Intelligence — Power BI, TypeScript + D3 Custom Visual, 6-Model Forecasting & Bilingual AI Gateway" />

<br />

![Power BI](https://img.shields.io/badge/Power%20BI-PBIP%20%C2%B7%20TMDL%20%C2%B7%20PBIR-186F9A?style=flat-square&logo=powerbi&logoColor=white)
![Custom Visual](https://img.shields.io/badge/Custom%20Visual-TypeScript%20%2B%20D3.js-2B93C4?style=flat-square&logo=typescript&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-0C2D3F?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/AI%20Gateway-FastAPI-168A46?style=flat-square&logo=fastapi&logoColor=white)
![LLM](https://img.shields.io/badge/Tool%20Calling-OpenAI%20SDK%20%2F%20DeepSeek-E2960E?style=flat-square)
![MCP](https://img.shields.io/badge/MCP-7%20DAX%20Tools-186F9A?style=flat-square)
![Evals](https://img.shields.io/badge/Routing%20Evals-42%2F42%20Passed-168A46?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-0C2D3F?style=flat-square)

### A code-generated Power BI Market Intelligence suite with a bilingual (English / Arabic) Ask AI assistant.<br />Every figure in an AI answer traces directly to a live DAX query against the open semantic model.

</div>

> **Disclaimer:** Operational and revenue figures in `data/Naqi_Market_Intelligence_2026.xlsx` are **synthetic dummy data** modeled after public [naqi.sa](https://www.naqi.sa/) product lines, 13 Saudi administrative regions, and typical after-sales / periodic maintenance SLA workflows. Replace the Excel sheet queries with live Microsoft Fabric Lakehouse or Dynamics 365 SQL sources for production deployment.

---

## Architecture (4 Layers)

```mermaid
flowchart LR
    A["Layer 1: Python Data & Forecast Engine\n(6 statsmodels models + rolling backtest)"] --> B["data/Naqi_Market_Intelligence_2026.xlsx\n(18 tables · 3,970 rows)"]
    B --> C["Layer 3: PBIP / TMDL Semantic Model\n(18 tables · 78 DAX measures · 8 relationships)"]
    D["Layer 2: TypeScript + D3 Custom Visual\n(NaqiPulse.pbiviz · real naqi.sa cutouts)"] --> C
    C --> E["Power BI Desktop\n(5 pages · 1280×720 · bookmarks & popups)"]
    E <-->|"Live ADOMD.NET DAX"| F["Layer 4: FastAPI AI Gateway\n(Scope gate · 0-token router · OpenAI/DeepSeek tool calling · Hallucination guard)"]
    F <--> G["stdio MCP Server\n(mcp/naqi_mcp.py · 7 typed DAX tools)"]
```

| Layer | Components | Highlights |
|---|---|---|
| **1. Data & Forecasting** | `make_geo.py`, `make_logos.py`, `make_products.py`, `forecast_models.py`, `forecast_plus.py`, `build_naqi_data.py` | Saudi 13-region ADM1 simplified GeoJSON (`SA-01`–`SA-14`), transparent WebP studio cutouts extracted from `naqi.sa`, 6 quarterly `statsmodels` forecasters (`Seasonal naive`, `Naive + drift`, `Holt-Winters ETS`, `Theta`, `SARIMA`, `Trend + season OLS`), top-3 inverse-MAPE ensemble, empirical 80% prediction band, MASE, and Saudi CPI scenarios (`1.8%` / `2.5%` / `4.5%`). |
| **2. Custom Power BI Visual** | `visual/` → `dist/NaqiPulse.pbiviz` | Multi-mode TypeScript + D3 v7 visual (Power BI Visuals API `5.11.1`): full-canvas `page` Portal with left navy rail, animated ticker, **3D rotating shelf with real transparent product cutouts**, framed product demand mix board, 13-region Saudi choropleth with South Highlands zoom inset, `SAR`/`USD` forecast fan chart, numbered notes, and floating bilingual `Ask Naqi AI` drawer. |
| **3. PBIP / TMDL / PBIR Report** | `layout.py`, `tools/make_backgrounds.py`, `build_pbip.py`, `pbip/` | **18 TMDL tables**, **78 explicit DAX measures**, **8 `1:*` relationships**, 2× retina Playwright PNG page shells & bookmark popups, and **5 `1280×720` pages**: `Portal`, `Regions & Map`, `Channels & SLA`, `SAR Forecast`, `Deep-dive`. |
| **4. Bilingual AI Gateway & MCP** | `backend/`, `mcp/naqi_mcp.py` | Scope gate & prompt-injection blocker, **0-token instant router** for common English & Arabic questions, **OpenAI SDK tool-calling loop** (`deepseek-v4.1-flash-1017` via any OpenAI-compatible provider), **numeric hallucination guard** (`guard.py` verifying every number against returned DAX rows), SQLite trace log UI at `/logs`, and stdio MCP server. |

---

## Key Metrics (Verified)

- **Semantic Model:** `18` tables · `3,970` rows · `78` explicit DAX measures · `8` relationships · `5` report pages
- **Forecasting Backtest (4 unseen quarters, top-3 inverse-MAPE ensemble):**

| Business Line (Dummy Data) | Ensemble MAPE | MASE | 80% Band Coverage | 2027 Forecast (SAR M) | Real Growth (ex-CPI) |
|---|---:|---:|---:|---:|---:|
| Periodic Maintenance | **0.6%** | 0.04 | 20 of 20 | 182.2 | +24.9% |
| Commercial & Air | **0.8%** | 0.07 | 19 of 20 | 58.8 | +17.5% |
| Home RO Systems | **1.1%** | 0.12 | 20 of 20 | 205.7 | +10.5% |
| Smart Dispensers | **1.3%** | 0.12 | 14 of 20 | 80.0 | +18.8% |

- **AI Routing & Safety Guard (`backend/evals.py`):** **42/42 passed (100%)** across English & Saudi Arabic instant routes, multi-entity LLM comparisons, unsupported-metric refusals (net profit margin, stock price, payroll), external-competitor refusals, and prompt-injection blocks.

---

## Security & Anti-Hallucination Design

- **No API Keys in Source Control:** Secrets live strictly in gitignored `backend/.env`. Only placeholder `backend/.env.example` is committed.
- **Model Never Sees Raw Tables:** The LLM only accesses **7 typed DAX tools** (`search_share`, `search_trend`, `company_financials`, `forecast`, `get_kpis`, `where_sold`, `sources`) plus `cannot_answer`.
- **Numeric Grounding Guard (`backend/guard.py`):** Every figure in an LLM response is verified against the exact numbers returned by DAX tool calls (with automatic retry if any figure is untraced).
- **Full Auditability:** Every request is logged in local SQLite (`backend/traces.db`) with exact DAX queries, token usage, latency, route, and guard status at `http://localhost:8765/logs`.

---

## Quick Start

### 1. Open the Power BI Project
Open `pbip/Naqi Intelligence.pbip` in **Power BI Desktop** and click **Refresh** once.  
*(The published `XlsxPath` parameter points directly to the workbook in this repo over HTTPS so a fresh clone refreshes out of the box with no path editing.)*

### 2. Run the Bilingual Ask AI Gateway (Optional)
```powershell
pip install -r requirements.txt
copy backend\.env.example backend\.env   # add your OPENAI_BASE_URL, OPENAI_API_KEY, OPENAI_MODEL
cd backend
python -m uvicorn app:app --host 127.0.0.1 --port 8765
```
- Health check: `http://localhost:8765/api/health`
- Trace log UI: `http://localhost:8765/logs`

### 3. Run the MCP Server (Optional)
```powershell
python mcp/naqi_mcp.py
```

### 4. Rebuild Everything from Code
```powershell
python tools/rebuild.py
```

---

## Acknowledgements
Architectural inspiration from [Moataz-Elmesmary/egypt-market-intelligence](https://github.com/Moataz-Elmesmary/egypt-market-intelligence), adapted and extended for Saudi Arabia (`naqi.sa`), real product cutouts, SAR/USD pegged macro scenarios, and an OpenAI-compatible DeepSeek tool-calling backend.

## License
MIT License — see [LICENSE](LICENSE).
