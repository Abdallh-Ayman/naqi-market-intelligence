"""OpenAI-compatible tool-calling route (DeepSeek V4.1 Flash via SovereignEG) for Naqi Market Intelligence."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from openai import OpenAI, OpenAIError

import guard
import tools

ENV = Path(__file__).resolve().parent / ".env"
for line in ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []:
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

BASE_URL = os.getenv("OPENAI_BASE_URL", "https://backend.sovereigneg.com/v1").rstrip("/")
MODEL_NAME = os.getenv("OPENAI_MODEL", "deepseek-v4.1-flash-1017")
MODELS = [MODEL_NAME]
MAX_STEPS = 5

SYSTEM = """You are the analyst inside the "Naqi Market Intelligence" Power BI report (Saudi Arabia).
The semantic model holds dummy/simulated data modeled after Naqi Water (naqi.sa):
- 5 Water Purifiers (Naqi Silver Q, Naqi Black Edition, Naqi Digital Plus, Naqi Self-Fill Dispenser, Naqi Deiratna)
- 5 After-Sales & Channels (Naqi App & Web, Periodic Maintenance, Telesales & WhatsApp, Snapchat & TikTok Ads, Showrooms & B2B)
- 13 Saudi administrative regions (SA-01 Riyadh through SA-14 Asir) with population and urban share
- Quarterly & annual dummy revenue (SAR M & USD M at 3.75 peg) for 4 business lines: Home RO Systems, Periodic Maintenance, Smart Dispensers, Commercial & Air
- 6-model ensemble forecasts to 2027, holdout MAPE, MASE, 80% empirical band, and Saudi CPI scenarios (1.8% / 2.5% / 4.5%).

Rules:
1. Every number must come from a tool result in this conversation. Call the tools; never fabricate outside numbers.
2. If the tools cannot answer (profit, net margin, Tadawul 2282 share price, payroll, external brands/countries), call cannot_answer.
3. Reply in the user's language (Saudi/clear Arabic if written in Arabic, English otherwise). Use Western digits (0-9).
4. Note when citing simulated/dummy demand metrics.
5. Return ONLY one JSON object:
   {"title": "<max 12 words>", "text": "<max 70 words>", "chips": [{"label": "...", "value": "...", "dir": "up|down|flat"}],
    "chart_call": <1-based tool call index to chart, or 0>}
   Use 2 to 4 chips."""

CANNOT = {
    "name": "cannot_answer",
    "description": "Use when the data model cannot answer the question. Ends the turn.",
    "parameters": {
        "type": "object",
        "properties": {
            "reason": {"type": "string"},
            "try_instead": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["reason"],
    },
}

OPENAI_TOOLS = [{"type": "function", "function": d} for d in (tools.DECLARATIONS + [CANNOT])]


class LLMError(Exception):
    pass


def _client() -> OpenAI:
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        raise LLMError("OPENAI_API_KEY is missing from backend/.env")
    return OpenAI(base_url=BASE_URL, api_key=key, timeout=30.0)


def _strip_think(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()


def _parse(text: str) -> dict:
    cleaned = _strip_think(text)
    t = re.sub(r"^```(?:json)?|```$", "", cleaned, flags=re.M).strip()
    i, j = t.find("{"), t.rfind("}")
    if i >= 0 and j > i:
        try:
            return json.loads(t[i:j + 1])
        except json.JSONDecodeError:
            pass
    return {"title": "", "text": cleaned, "chips": [], "chart_call": 0}


def answer(question: str, ar: bool, history: list[dict], context: str = "") -> dict:
    client = _client()
    messages: list[dict] = [{"role": "system", "content": SYSTEM}]
    for h in history[-3:]:
        messages.append({"role": "user", "content": h.get("q", "")})
        messages.append({
            "role": "assistant",
            "content": json.dumps(
                {"title": h.get("title", ""), "text": h.get("text", ""), "tools": h.get("tools", [])},
                ensure_ascii=False,
            ),
        })
    note = f"\n\n(Report page in view: {context})" if context else ""
    note += "\n(Reply in clear Arabic.)" if ar else "\n(Reply in English.)"
    messages.append({"role": "user", "content": question + note})

    calls: list[tools.Call] = []
    usage = {"prompt": 0, "output": 0, "total": 0}
    model_used = MODEL_NAME
    guard_rounds = 0
    final: dict | None = None

    for _ in range(MAX_STEPS + 2):
        try:
            resp = client.chat.completions.create(
                model=MODEL_NAME,
                messages=messages,
                tools=OPENAI_TOOLS,
                temperature=0,
            )
        except OpenAIError as exc:
            raise LLMError(f"{MODEL_NAME}: {exc}") from exc

        model_used = getattr(resp, "model", None) or MODEL_NAME
        if resp.usage:
            usage["prompt"] += resp.usage.prompt_tokens or 0
            usage["output"] += resp.usage.completion_tokens or 0
            usage["total"] += resp.usage.total_tokens or 0

        choice = resp.choices[0]
        msg = choice.message
        tcs = msg.tool_calls or []

        if tcs:
            messages.append({
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {"name": tc.function.name, "arguments": tc.function.arguments or "{}"},
                    }
                    for tc in tcs
                ],
            })
            for tc in tcs:
                fn_name = tc.function.name
                try:
                    fn_args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    fn_args = {}
                if fn_name == "cannot_answer":
                    return {
                        "route": "out_of_scope", "model": model_used, "calls": calls, "usage": usage,
                        "title": "خارج نطاق البيانات" if ar else "Not in this data model",
                        "text": fn_args.get("reason", ""),
                        "chips": [], "chart_call": 0,
                        "try_instead": (fn_args.get("try_instead") or [])[:3],
                        "checked": 0, "untraced": [],
                    }
                c = tools.run(fn_name, fn_args)
                calls.append(c)
                payload = {"error": c.error} if c.error else {"result": c.result}
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(payload, ensure_ascii=False),
                })
            continue

        text = msg.content or ""
        final = _parse(text)
        checked, bad = guard.check(
            [final.get("title", ""), final.get("text", "")] + [str(c.get("value", "")) for c in final.get("chips", [])],
            [c.result for c in calls if c.result],
            question,
        )
        final["checked"], final["untraced"] = checked, bad
        if bad and guard_rounds == 0 and calls:
            guard_rounds += 1
            messages.append({"role": "assistant", "content": text})
            messages.append({
                "role": "user",
                "content": "These figures do not appear in any tool result: " + ", ".join(bad)
                           + ". Rewrite the JSON using only returned figures.",
            })
            continue
        break

    if final is None:
        raise LLMError("the model did not finish within the step limit")
    return {"route": "llm", "model": model_used, "calls": calls, "usage": usage, **final}
