"""Fleet monitoring dashboard.   streamlit run app.py"""

import pandas as pd
import streamlit as st

from fleetops.maintenance import corrective_plan, preventive_plan
from fleetops.monitoring import METRICS, availability, detect, diagnose
from fleetops.report import build, early_warning
from fleetops.telemetry import SPECS, fleet_table, generate

st.set_page_config(page_title="QPU Fleet Ops", layout="wide")
df = generate()
events = detect(df)
diags = diagnose(events)

st.title("QPU Fleet Ops")
st.caption("Operational monitoring of a fictitious fleet of photonic quantum processors installed at customer sites · synthetic telemetry")

avail = availability(df).set_index("system_id")["availability_pct"]
cols = st.columns(len(avail) + 1)
for c, (sid, a) in zip(cols, avail.items()):
    open_inc = sum(d.system_id == sid for d in diags)
    c.metric(sid, f"{a} % in spec", f"{open_inc} incident(s)", delta_color="inverse" if open_inc else "off")
cols[-1].download_button("Monitoring report (Markdown)", build(df), file_name="fleet_monitoring_report.md")

tab_inc, tab_sys, tab_maint, tab_fleet = st.tabs(["Incidents", "System telemetry", "Maintenance plan", "Fleet"])

with tab_inc:
    warnings = {(w["system_id"], w["incident"]): w for w in early_warning(events, diags)}
    for d in diags:
        w = warnings[(d.system_id, d.title)]
        with st.expander(f"{d.system_id} · {d.title} · {d.severity} · started {d.start:%Y-%m-%d %H:%M}", expanded=True):
            st.write(f"**Subsystem:** {d.subsystem} · **likely cause:** {d.likely_cause}")
            st.write(f"**Procedure:** {d.runbook} · **escalate to:** {d.escalate_to}")
            if w["lead_time_days"]:
                st.success(f"Detected {w['lead_time_days']} days before the first specification alarm.")
            st.markdown("\n".join(f"- {e}" for e in d.evidence))

with tab_sys:
    sid = st.selectbox("System", sorted(df["system_id"].unique()), index=1)
    metric = st.selectbox("Metric", METRICS, index=METRICS.index("coupling_eff"))
    g = df[df["system_id"] == sid].set_index("time")[[metric]]
    spec = SPECS[metric]
    g["limit"] = spec.get("min", spec.get("max"))
    st.line_chart(g)
    st.dataframe(pd.DataFrame([e.__dict__ for e in events if e.system_id == sid and e.metric == metric]), hide_index=True)

with tab_maint:
    st.subheader("Corrective interventions")
    st.dataframe(corrective_plan(diags), hide_index=True, use_container_width=True)
    st.subheader("Preventive maintenance (next 90 days)")
    st.dataframe(preventive_plan().query("to_plan").drop(columns=["to_plan"]), hide_index=True, use_container_width=True)

with tab_fleet:
    st.dataframe(fleet_table(), hide_index=True)
