"""Monitoring: limit alarms, spike detection (robust z-score) and slow drift detection (CUSUM),
grouped into events, then a rule-based first-level diagnosis that points to the subsystem, the
runbook to follow and the expert team to involve."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .telemetry import SPECS

METRICS = list(SPECS)
BASELINE_DAYS = 7


@dataclass
class Event:
    system_id: str
    metric: str
    kind: str  # "limit", "spike" (sudden, short), "step" (sudden, lasting), "drift" (slow)
    start: pd.Timestamp
    end: pd.Timestamp
    worst: float
    baseline: float
    detail: str = ""
    detected: pd.Timestamp | None = None  # when the monitoring raised it (a drift is detected after it starts)

    def __post_init__(self) -> None:
        if self.detected is None:
            self.detected = self.start

    @property
    def duration_h(self) -> float:
        return (self.end - self.start).total_seconds() / 3600 + 1


def _segments(mask: pd.Series) -> list[tuple[int, int]]:
    """Index ranges [i, j] where mask is True (consecutive hours)."""
    idx = np.flatnonzero(mask.to_numpy())
    if idx.size == 0:
        return []
    breaks = np.flatnonzero(np.diff(idx) > 1)
    starts = np.r_[idx[0], idx[breaks + 1]]
    ends = np.r_[idx[breaks], idx[-1]]
    return list(zip(starts, ends))


def detect(df: pd.DataFrame, z_threshold: float = 6.0, cusum_k: float = 0.5, cusum_h: float = 40.0,
           merge_gap_h: int = 6) -> list[Event]:
    """Detect events per system and metric.

    limit: value outside the specification limit (alarm for the customer)
    spike: robust z-score above z_threshold against the baseline period (sudden change)
    drift: one-sided CUSUM on the standardised value crosses cusum_h (slow degradation, long before a limit)
    """
    events: list[Event] = []
    for sid, g in df.groupby("system_id"):
        g = g.sort_values("time").reset_index(drop=True)
        base = g[g["time"] < g["time"].iloc[0] + pd.Timedelta(days=BASELINE_DAYS)]
        for m in METRICS:
            x = g[m]
            med = base[m].median()
            mad = 1.4826 * (base[m] - med).abs().median() or 1e-9
            z = (x - med) / mad
            spec = SPECS[m]
            bad_dir = 1 if "max" in spec else -1  # direction in which the metric degrades

            drift_window = None
            out = (x > spec["max"]) if "max" in spec else (x < spec["min"])
            for i, j in _merge(_segments(out), 24):  # flickering around a limit = one alarm
                w = x.iloc[i:j + 1].max() if bad_dir > 0 else x.iloc[i:j + 1].min()
                events.append(Event(sid, m, "limit", g["time"][i], g["time"][j], float(w), float(med),
                                    f"outside specification ({'max' if bad_dir > 0 else 'min'} {spec.get('max', spec.get('min'))})"))

            s, alarm_at = 0.0, None
            for k, zk in enumerate(bad_dir * z):
                s = max(0.0, s + zk - cusum_k)
                if s > cusum_h:
                    alarm_at = k
                    break
            if alarm_at is not None:
                # start of the drift = last time the CUSUM was at zero before the alarm
                s, start = 0.0, 0
                for k in range(alarm_at + 1):
                    s = max(0.0, s + bad_dir * z.iloc[k] - cusum_k)
                    if s == 0:
                        start = k + 1
                tail = x.iloc[start:]
                w = tail.max() if bad_dir > 0 else tail.min()
                sudden = spike_mask_any(bad_dir * z, z_threshold, start, alarm_at)
                if not sudden:
                    slope = np.polyfit(np.arange(len(tail)) / 24, tail.to_numpy(), 1)[0]
                    drift_window = (g["time"][min(start, len(g) - 1)], g["time"].iloc[-1])
                    events.append(Event(sid, m, "drift", *drift_window, float(w), float(med),
                                        f"slow drift of {slope:+.4f} per day, detected on {g['time'][alarm_at]:%Y-%m-%d %H:%M}",
                                        g["time"][alarm_at]))
            spike = (bad_dir * z) > z_threshold
            for i, j in _merge(_segments(spike), merge_gap_h):
                if drift_window and drift_window[0] <= g["time"][i] <= drift_window[1]:
                    continue  # already explained by the slow drift of this metric
                w = x.iloc[i:j + 1].max() if bad_dir > 0 else x.iloc[i:j + 1].min()
                kind = "step" if j - i > 48 else "spike"  # a sudden change that persists is a step
                events.append(Event(sid, m, kind, g["time"][i], g["time"][j], float(w), float(med),
                                    f"{'sudden lasting change' if kind == 'step' else 'sudden change'}, {abs(float((w - med) / mad)):.0f} sigma"))

    return sorted(events, key=lambda e: e.start)


def spike_mask_any(bz: pd.Series, threshold: float, start: int, end: int) -> bool:
    """True if the change before the CUSUM alarm was sudden (a spike) rather than progressive."""
    return bool((bz.iloc[start:end + 1] > threshold).any()) and end - start < 12


def _merge(segments: list[tuple[int, int]], gap: int) -> list[tuple[int, int]]:
    merged: list[list[int]] = []
    for i, j in segments:
        if merged and i - merged[-1][1] <= gap:
            merged[-1][1] = j
        else:
            merged.append([i, j])
    return [(a, b) for a, b in merged]


# --------------------------------------------------------------------------- first-level diagnosis


@dataclass
class Diagnosis:
    system_id: str
    title: str
    subsystem: str
    likely_cause: str
    severity: str           # "critical" (service down / limit), "major" (degraded), "minor"
    runbook: str
    escalate_to: str
    evidence: list[str] = field(default_factory=list)
    start: pd.Timestamp | None = None
    events: list[Event] = field(default_factory=list, repr=False)


RULES = [
    # (title, condition on the set of degraded metrics, subsystem, cause, runbook, team)
    ("Cryostat temperature excursion",
     lambda d: "cryo_temp_K" in d,
     "cryogenics", "cryocooler or compressor fault; detector and source performance follow the temperature",
     "RB-02", "Cryogenics team"),
    ("Fibre coupling degradation",
     lambda d: "coupling_eff" in d and "cryo_temp_K" not in d and "laser_power_mW" not in d,
     "optics", "misalignment of the fibre coupling (mechanical or thermal drift); source itself not affected (g2 and visibility stable)",
     "RB-01", "Optics team"),
    ("Excitation laser power loss",
     lambda d: "laser_power_mW" in d,
     "laser / control electronics", "laser power drop; brightness follows, single-photon quality unchanged",
     "RB-03", "Electronics and control software team"),
    ("Single-photon source quality degradation",
     lambda d: ({"g2", "hom_visibility"} & d) and "cryo_temp_K" not in d,
     "quantum dot source", "source quality degraded at stable temperature: source characterisation needed",
     "RB-04", "Source physics team"),
]


def diagnose(events: list[Event], window_h: int = 24) -> list[Diagnosis]:
    """Group events of a system that start close in time, then apply the first matching rule."""
    out: list[Diagnosis] = []
    for sid in sorted({e.system_id for e in events}):
        evs = sorted((e for e in events if e.system_id == sid), key=lambda e: e.start)
        groups: list[list[Event]] = []
        for e in evs:
            # an event joins an incident if it starts close to the incident start, or if it is the same
            # metric as an ongoing event of that incident (a drift that later crosses its limit)
            target = next((grp for grp in groups
                           if e.start - grp[0].start <= pd.Timedelta(hours=window_h)
                           or any(x.metric == e.metric and x.start <= e.start <= x.end + pd.Timedelta(hours=window_h) for x in grp)), None)
            if target is not None:
                target.append(e)
            else:
                groups.append([e])
        for grp in groups:
            degraded = {e.metric for e in grp}
            for title, cond, subsystem, cause, runbook, team in RULES:
                if cond(degraded):
                    severity = "critical" if any(e.kind == "limit" for e in grp) else "major"
                    out.append(Diagnosis(sid, title, subsystem, cause, severity, runbook, team,
                                         [f"{e.metric}: {e.kind}, {e.detail} (worst {e.worst:.4g}, baseline {e.baseline:.4g})" for e in grp],
                                         grp[0].start, grp))
                    break
            else:
                out.append(Diagnosis(sid, "Unclassified anomaly", "unknown", "no rule matched: characterise manually",
                                     "major", "RB-00", "Support lead", [f"{e.metric}: {e.kind}" for e in grp], grp[0].start, grp))
    return sorted(out, key=lambda d: d.start)


def availability(df: pd.DataFrame) -> pd.DataFrame:
    """Share of hours where every metric is within specification (service available)."""
    ok = pd.Series(True, index=df.index)
    for m, spec in SPECS.items():
        ok &= (df[m] <= spec["max"]) if "max" in spec else (df[m] >= spec["min"])
    return (df.assign(ok=ok).groupby("system_id")["ok"].mean() * 100).round(2).rename("availability_pct").reset_index()
