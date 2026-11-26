"""Synthetic telemetry of a small fleet of photonic quantum processors installed at customer sites.

The model is deliberately simplified and fictitious: it only aims at producing realistic-looking
operational signals for monitoring and first-level diagnosis. Hourly metrics per system:

    cryo_temp_K          temperature of the cryostat stage holding the source and detectors
    source_brightness    detected single-photon rate at the source output (MHz)
    g2                   second-order correlation g2(0): lower is a purer single-photon source
    hom_visibility       two-photon interference visibility: indistinguishability of photons
    coupling_eff         fibre coupling efficiency from the source to the photonic chip
    detector_eff         single-photon detector efficiency
    dark_counts_hz       detector counts without light
    laser_power_mW       excitation laser power

Injected faults (the story the data tells):
    QPU-B  slow drift of the fibre coupling (mechanical/thermal misalignment) from day 30
    QPU-C  cryostat temperature excursion on day 44 (cryocooler fault), detectors degrade, then recovery
    QPU-A  short laser power drop on day 52 (laser restarted by the control software)
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

START = datetime(2026, 9, 1)
DAYS = 60

SPECS = {  # nominal value and alarm limits (fictitious)
    "cryo_temp_K": {"nominal": 3.2, "max": 4.0},
    "source_brightness": {"nominal": 18.0, "min": 14.0},
    "g2": {"nominal": 0.02, "max": 0.05},
    "hom_visibility": {"nominal": 0.94, "min": 0.88},
    "coupling_eff": {"nominal": 0.62, "min": 0.50},
    "detector_eff": {"nominal": 0.90, "min": 0.80},
    "dark_counts_hz": {"nominal": 30.0, "max": 150.0},
    "laser_power_mW": {"nominal": 2.0, "min": 1.7},
}


@dataclass(frozen=True)
class System:
    system_id: str
    customer: str
    site: str
    installed: datetime
    cryocooler_hours_at_start: int


FLEET = [
    System("QPU-A", "Research data centre (fictitious)", "France", datetime(2024, 3, 1), 9100),
    System("QPU-B", "Industrial customer (fictitious)", "Germany", datetime(2025, 1, 15), 6200),
    System("QPU-C", "University lab (fictitious)", "Canada", datetime(2025, 6, 10), 8200),
]


def generate(seed: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    t = pd.date_range(START, periods=DAYS * 24, freq="h")
    day = np.arange(len(t)) / 24
    frames = []
    for s in FLEET:
        n = len(t)
        noise = lambda sd: rng.normal(0, sd, n)  # noqa: E731
        cryo = SPECS["cryo_temp_K"]["nominal"] + noise(0.03)
        coupling = SPECS["coupling_eff"]["nominal"] + noise(0.006)
        laser = SPECS["laser_power_mW"]["nominal"] + noise(0.015)

        if s.system_id == "QPU-B":  # coupling drifts by about 0.4 % per day after day 30
            coupling -= np.where(day > 30, (day - 30) * 0.0042, 0)
        if s.system_id == "QPU-C":  # cryocooler fault: temperature rises for 10 h on day 44, then recovers
            excursion = np.clip(1 - np.abs(day - 44.2) / 0.45, 0, None)
            cryo += 3.2 * excursion
        if s.system_id == "QPU-A":  # laser power drop for 3 hours on day 52
            laser -= np.where((day >= 52) & (day < 52.125), 0.6, 0)

        warm = np.clip(cryo - 3.2, 0, None)
        detector = SPECS["detector_eff"]["nominal"] - 0.12 * warm + noise(0.004)
        dark = SPECS["dark_counts_hz"]["nominal"] * (1 + 4 * warm) + noise(3)
        brightness = (SPECS["source_brightness"]["nominal"] * (laser / 2.0) * (coupling / 0.62)
                      * (1 - 0.15 * warm) + noise(0.2))
        g2 = SPECS["g2"]["nominal"] + 0.03 * warm + noise(0.002)
        hom = SPECS["hom_visibility"]["nominal"] - 0.05 * warm + noise(0.004)

        frames.append(pd.DataFrame({
            "time": t, "system_id": s.system_id, "cryo_temp_K": cryo, "source_brightness": brightness,
            "g2": g2, "hom_visibility": hom, "coupling_eff": coupling, "detector_eff": detector,
            "dark_counts_hz": dark, "laser_power_mW": laser,
        }))
    return pd.concat(frames, ignore_index=True)


def fleet_table() -> pd.DataFrame:
    return pd.DataFrame([s.__dict__ for s in FLEET])
