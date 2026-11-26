import numpy as np
import pandas as pd
import pytest

from fleetops.maintenance import corrective_plan, preventive_plan
from fleetops.monitoring import availability, detect, diagnose
from fleetops.report import build, early_warning
from fleetops.telemetry import SPECS, generate

DF = generate()
EVENTS = detect(DF)
DIAGS = diagnose(EVENTS)


def by_system(sid):
    return [d for d in DIAGS if d.system_id == sid]


def test_one_incident_per_fault_and_the_right_diagnosis():
    assert [(d.system_id, d.title) for d in DIAGS] == [
        ("QPU-B", "Fibre coupling degradation"),
        ("QPU-C", "Cryostat temperature excursion"),
        ("QPU-A", "Excitation laser power loss"),
    ]
    assert by_system("QPU-B")[0].runbook == "RB-01" and by_system("QPU-C")[0].escalate_to == "Cryogenics team"


def test_slow_drift_is_detected_weeks_before_the_limit():
    lead = {w["system_id"]: w["lead_time_days"] for w in early_warning(EVENTS, DIAGS)}
    assert lead["QPU-B"] > 14  # predictive maintenance window
    drift = next(e for e in EVENTS if e.system_id == "QPU-B" and e.metric == "coupling_eff" and e.kind == "drift")
    assert drift.start >= pd.Timestamp("2026-09-30") and drift.detected < pd.Timestamp("2026-10-08")


def test_no_false_alarm_on_a_healthy_period():
    healthy = DF[DF["time"] < pd.Timestamp("2026-09-28")]
    assert detect(healthy) == []


def test_source_quality_is_not_blamed_for_a_coupling_problem():
    b = [e for e in EVENTS if e.system_id == "QPU-B"]
    assert not {"g2", "hom_visibility", "cryo_temp_K"} & {e.metric for e in b}


def test_spike_versus_drift_classification():
    kinds_c = {e.kind for e in EVENTS if e.system_id == "QPU-C" and e.metric == "cryo_temp_K"}
    assert kinds_c == {"spike", "limit"}  # sudden excursion, not a drift


def test_lasting_step_and_two_simultaneous_faults_are_kept_apart():
    df = DF[DF["system_id"] == "QPU-A"].copy()
    late = df["time"] >= pd.Timestamp("2026-10-20")
    df.loc[late, "g2"] += 0.04  # source quality degrades at stable temperature
    evs = detect(df)
    assert any(e.metric == "g2" and e.kind == "step" for e in evs)  # sudden and lasting: neither spike nor drift
    titles = [d.title for d in diagnose(evs)]
    assert titles == ["Single-photon source quality degradation", "Excitation laser power loss"]


def test_availability():
    a = availability(DF).set_index("system_id")["availability_pct"]
    assert a["QPU-A"] > a["QPU-C"] > a["QPU-B"]
    assert (a > 90).all()


def test_maintenance_plans():
    prev = preventive_plan()
    cryo_c = prev[(prev["system_id"] == "QPU-C") & prev["task"].str.startswith("Cryocooler")].iloc[0]
    assert cryo_c["to_plan"] and cryo_c["days_left"] == 15 and "adsorber" in cryo_c["spare_parts"]
    corr = corrective_plan(DIAGS).set_index("system_id")
    assert corr.loc["QPU-B", "mode"] == "on site" and corr.loc["QPU-A", "mode"] == "remote"


def test_report_contains_every_section():
    r = build(DF)
    for section in ["## Availability", "## Incidents and first-level diagnosis", "## Early warning",
                    "## Corrective interventions to plan", "## Preventive maintenance"]:
        assert section in r
    assert r.count("### ") == len(DIAGS)


@pytest.mark.parametrize("metric", list(SPECS))
def test_nominal_values_are_within_specification(metric):
    spec = SPECS[metric]
    assert (spec["nominal"] <= spec["max"]) if "max" in spec else (spec["nominal"] >= spec["min"])
