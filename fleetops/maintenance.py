"""Maintenance planning: preventive schedule from operating hours, corrective interventions from the
diagnosed incidents, with the resources, spare parts and expertise each intervention needs."""

from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd

from .monitoring import Diagnosis
from .telemetry import DAYS, FLEET, START

NOW = START + timedelta(days=DAYS)

PREVENTIVE = [
    # task, interval (operating hours), duration (h), spare parts, expertise, procedure
    ("Cryocooler cold head service", 10_000, 8, ["cold head seal kit", "adsorber cartridge"], "cryogenics technician", "RB-02"),
    ("Excitation laser check and recalibration", 8_760, 3, ["none"], "laser and control electronics", "RB-03"),
]

CORRECTIVE = {
    "RB-01": ("Fibre coupling realignment and stability check", 4, ["fibre patch cords", "index-matching gel"], "optics engineer"),
    "RB-02": ("Cryocooler and compressor inspection after excursion", 6, ["compressor helium top-up kit"], "cryogenics technician"),
    "RB-03": ("Laser power log review, firmware and interlock check", 2, ["none"], "control software engineer (remote)"),
    "RB-04": ("Source characterisation (g2, HOM, brightness)", 6, ["none"], "source physicist"),
}


def preventive_plan(now: datetime = NOW, horizon_days: int = 90) -> pd.DataFrame:
    rows = []
    for s in FLEET:
        hours = s.cryocooler_hours_at_start + DAYS * 24  # continuous operation since the start of monitoring
        for task, interval, duration, parts, expertise, proc in PREVENTIVE:
            done_cycles = hours // interval
            next_at = (done_cycles + 1) * interval
            due = now + timedelta(hours=next_at - hours)
            rows.append({"system_id": s.system_id, "site": s.site, "task": task, "operating_hours": hours,
                         "due_at_hours": next_at, "due_date": due.date(), "days_left": (due - now).days,
                         "duration_h": duration, "spare_parts": ", ".join(parts), "expertise": expertise,
                         "procedure": proc, "to_plan": (due - now).days <= horizon_days})
    return pd.DataFrame(rows).sort_values("days_left").reset_index(drop=True)


def corrective_plan(diagnoses: list[Diagnosis]) -> pd.DataFrame:
    site = {s.system_id: s.site for s in FLEET}
    rows = []
    for d in diagnoses:
        task, duration, parts, expertise = CORRECTIVE.get(d.runbook, ("Manual investigation", 4, ["tbd"], d.escalate_to))
        on_site = d.subsystem in ("optics", "cryogenics")
        rows.append({"system_id": d.system_id, "site": site[d.system_id], "incident": d.title, "severity": d.severity,
                     "task": task, "mode": "on site" if on_site else "remote", "duration_h": duration,
                     "spare_parts": ", ".join(parts), "expertise": expertise, "procedure": d.runbook,
                     "escalate_to": d.escalate_to, "status": "to plan"})
    return pd.DataFrame(rows)
