"""Monitoring report (Markdown) for the support team and the customers' technical contacts."""

from __future__ import annotations

import pandas as pd

from .maintenance import NOW, corrective_plan, preventive_plan
from .monitoring import availability, detect, diagnose


def early_warning(events, diagnoses) -> list[dict]:
    """For each incident, time between the first detection of a drift or spike and the first limit alarm."""
    out = []
    for d in diagnoses:
        evs = d.events
        first_warning = min((e.detected for e in evs if e.kind in ("drift", "spike", "step")), default=None)
        first_limit = min((e.start for e in evs if e.kind == "limit"), default=None)
        lead = (first_limit - first_warning).total_seconds() / 86400 if first_warning is not None and first_limit is not None else None
        out.append({"system_id": d.system_id, "incident": d.title, "first_warning": first_warning,
                    "first_limit_alarm": first_limit, "lead_time_days": None if lead is None else round(lead, 1)})
    return out


def build(df: pd.DataFrame) -> str:
    events = detect(df)
    diags = diagnose(events)
    avail = availability(df)
    lines = [f"# Fleet monitoring report – {df['time'].min():%Y-%m-%d} to {df['time'].max():%Y-%m-%d}", "",
             "Fictitious photonic QPU fleet, synthetic telemetry.", "", "## Availability", "",
             "| System | Hours within specification |", "|---|---|"]
    lines += [f"| {r.system_id} | {r.availability_pct} % |" for r in avail.itertuples()]
    lines += ["", "## Incidents and first-level diagnosis", ""]
    for i, d in enumerate(diags, 1):
        lines += [f"### {i}. {d.system_id} – {d.title} ({d.severity})", "",
                  f"- Started: {d.start:%Y-%m-%d %H:%M}",
                  f"- Subsystem: {d.subsystem}",
                  f"- Likely cause: {d.likely_cause}",
                  f"- Procedure: {d.runbook} · escalate to: {d.escalate_to}",
                  "- Evidence:"] + [f"  - {ev}" for ev in d.evidence] + [""]
    lines += ["## Early warning", "", "| System | Incident | First warning | First limit alarm | Lead time (days) |", "|---|---|---|---|---|"]
    for w in early_warning(events, diags):
        fmt = lambda t: "–" if t is None else f"{t:%Y-%m-%d %H:%M}"  # noqa: E731
        lines.append(f"| {w['system_id']} | {w['incident']} | {fmt(w['first_warning'])} | {fmt(w['first_limit_alarm'])} | {w['lead_time_days'] if w['lead_time_days'] is not None else '–'} |")
    lines += ["", "## Corrective interventions to plan", "", corrective_plan(diags).to_markdown(index=False), "",
              f"## Preventive maintenance due within 90 days (as of {NOW:%Y-%m-%d})", "",
              preventive_plan().query("to_plan").drop(columns=["to_plan"]).to_markdown(index=False), ""]
    return "\n".join(lines)
