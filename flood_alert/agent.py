"""AI alert-summary and community advisory agent.

Uses an OpenAI-compatible chat API when a key is present. Otherwise, and on any
API failure, a deterministic English fallback writes the same advisory shape.
"""

from __future__ import annotations

import json
from typing import Any

import httpx

from flood_alert.config import LLM_API_KEY, LLM_BASE_URL, LLM_MODEL, LLM_TIMEOUT_SECONDS

SYSTEM_PROMPT = (
    "You are the Flood Alert Agent PH advisory writer. Write concise English "
    "community alerts for Philippine local governments. Use only the supplied "
    "facts. State that sample data is synthetic when the payload says so. "
    "Do not invent official PAGASA warning numbers."
)


def _actions_for(severity: str) -> list[str]:
    if severity == "critical":
        return [
            "Activate pre-emptive evacuation for riverside and low-lying households.",
            "Open designated evacuation centers and stage rescue boats.",
            "Keep river gauges and spillways on continuous watch.",
        ]
    if severity == "high":
        return [
            "Prepare evacuation lists and charge communications equipment.",
            "Clear drainage outfalls and move livestock and equipment to higher ground.",
            "Issue barangay-level readiness notices.",
        ]
    if severity == "moderate":
        return [
            "Monitor river levels and rainfall every hour.",
            "Warn households in flood-prone sitios to prepare go-bags.",
            "Inspect pumps, canals, and evacuation routes.",
        ]
    return [
        "Continue routine rainfall and river monitoring.",
        "Keep drainage maintenance on schedule.",
    ]


def deterministic_advisory(context: dict[str, Any]) -> dict[str, Any]:
    scenario = context["scenario"]
    alerts = context["alerts"]
    basins = context["basins"]
    critical = [a for a in alerts if a["severity"] == "critical"]
    high = [a for a in alerts if a["severity"] == "high"]
    moderate = [a for a in alerts if a["severity"] == "moderate"]
    hottest = sorted(basins, key=lambda b: b["max_risk_score"], reverse=True)[:3]

    headline = (
        f"{scenario['title']}: {len(critical)} critical, {len(high)} high, "
        f"and {len(moderate)} moderate community alerts"
    )
    basin_bits = ", ".join(
        f"{b['name']} ({b['severity']}, max score {b['max_risk_score']})" for b in hottest
    )
    summary = (
        f"Sample scenario '{scenario['title']}' observed at {scenario['observed_at']}. "
        f"{scenario['summary']} Highest basin scores: {basin_bits}. "
        f"The pipeline issued {len(alerts)} alerts at moderate severity or above. "
        "These figures come from labeled synthetic Philippine sample data and are "
        "for demonstration of the monitoring workflow only."
    )

    advisories = []
    for alert in alerts:
        actions = _actions_for(alert["severity"])
        text = (
            f"{alert['severity'].upper()} flood risk for {alert['barangay_name']}, "
            f"{alert['city']}, {alert['province']} in the {alert['basin_name']}. "
            f"Risk score {alert['risk_score']} with {alert['mm_24h']} mm rain in 24 hours, "
            f"{alert['mm_72h']} mm in 72 hours, and mapped flood overlap "
            f"{round(alert['flood_overlap'] * 100, 1)}%. "
            f"About {alert['population']} people are in the sample exposure count. "
            + " ".join(actions)
        )
        advisories.append(
            {
                "alert_id": alert["alert_id"],
                "barangay_id": alert["barangay_id"],
                "severity": alert["severity"],
                "advisory": text,
                "actions": actions,
            }
        )

    return {
        "mode": "deterministic_fallback",
        "headline": headline,
        "summary": summary,
        "advisories": advisories,
        "model": None,
    }


def _llm_advisory(context: dict[str, Any]) -> dict[str, Any]:
    compact = {
        "scenario": context["scenario"],
        "alerts": [
            {
                "alert_id": a["alert_id"],
                "barangay": a["barangay_name"],
                "city": a["city"],
                "province": a["province"],
                "basin": a["basin_name"],
                "severity": a["severity"],
                "risk_score": a["risk_score"],
                "mm_24h": a["mm_24h"],
                "flood_overlap": a["flood_overlap"],
                "population": a["population"],
            }
            for a in context["alerts"]
        ],
        "basins": context["basins"],
        "sample_data": True,
    }
    user_prompt = (
        "Write a JSON object with keys headline, summary, and advisories. "
        "advisories is a list of {alert_id, advisory, actions}. "
        "Use English only. Facts:\n" + json.dumps(compact)
    )
    response = httpx.post(
        f"{LLM_BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {LLM_API_KEY}", "Content-Type": "application/json"},
        json={
            "model": LLM_MODEL,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        },
        timeout=LLM_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"]
    parsed = json.loads(content)
    fallback = deterministic_advisory(context)
    advisories = parsed.get("advisories") or fallback["advisories"]
    return {
        "mode": "llm",
        "headline": parsed.get("headline") or fallback["headline"],
        "summary": parsed.get("summary") or fallback["summary"],
        "advisories": advisories,
        "model": LLM_MODEL,
    }


def generate_advisory(context: dict[str, Any], force_fallback: bool = False) -> dict[str, Any]:
    if force_fallback or not LLM_API_KEY:
        return deterministic_advisory(context)
    try:
        return _llm_advisory(context)
    except Exception:
        result = deterministic_advisory(context)
        result["mode"] = "deterministic_fallback_after_llm_error"
        return result
