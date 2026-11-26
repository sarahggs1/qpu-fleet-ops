# QPU Fleet Ops

Operational monitoring, first-level diagnosis and maintenance planning for a small fleet of
photonic quantum processors installed at customer sites.

The goal is to show the day-to-day work of a technical support and operations engineer:
watch the telemetry of systems in the field, catch a problem before the customer sees it,
find which subsystem is involved, open the right procedure, decide who to escalate to, and
plan the intervention (on site or remote, duration, spare parts, expertise).

> The fleet, the customers, the specifications and the physics are fictitious and deliberately
> simplified. The telemetry is synthetic. This is a portfolio project, not a model of any real product.

![Incidents](docs/screenshots/incidents.png)

## Scenario

Three systems (France, Germany, Canada), 60 days of hourly telemetry, eight metrics per system:
cryostat temperature, source brightness, g2(0), HOM visibility, fibre coupling efficiency,
detector efficiency, dark counts and excitation laser power.

Three faults are injected, and the tool finds all three, in the right order, with no false alarm
on the healthy period:

| System | Fault | What the tool does |
|---|---|---|
| QPU-B | Slow drift of the fibre coupling | CUSUM drift detection **21.7 days before** the first specification alarm, diagnosis "fibre coupling degradation" (source quality stable, so the source is not blamed), procedure RB-01, on-site intervention by the optics team |
| QPU-C | Cryostat temperature excursion | Sudden change on temperature, detectors and source quality grouped into one incident, root cause "cryogenics" rather than six separate alarms, procedure RB-02 |
| QPU-A | 3-hour laser power drop | Laser and brightness grouped, single-photon quality unchanged, remote intervention (logs, firmware, interlocks), procedure RB-03 |

The preventive plan also flags that the QPU-C cryocooler reaches its 10,000-hour service in 15 days.

![Telemetry](docs/screenshots/telemetry.png)

## How it works

- `fleetops/telemetry.py`: synthetic fleet and telemetry, specification limits.
- `fleetops/monitoring.py`
  - detection: limit alarms (merged over 24 h), sudden changes (robust z-score against a 7-day
    baseline), slow drifts (CUSUM), lasting steps (a sudden change that does not come back);
  - first-level diagnosis: transparent rules that map a pattern of events to a subsystem,
    a likely cause, a procedure and an escalation team; events are grouped into incidents so that
    one fault gives one ticket, while two simultaneous faults stay separate;
  - availability: share of hours with every metric within specification.
- `fleetops/maintenance.py`: preventive plan from operating hours, corrective plan from incidents.
- `fleetops/report.py`: Markdown report for the support team and the customer's technical contact
  ([example](docs/example_monitoring_report.md)).
- `docs/runbooks/`: troubleshooting procedures RB-01 to RB-03 (fictitious).
- `app.py`: Streamlit dashboard (incidents, telemetry, maintenance plan, fleet).

The rules are kept explicit on purpose: in support, a diagnosis must be explainable to the customer
and to the expert team it is escalated to.

## Run

```bash
pip install -r requirements.txt
python -m pytest -q
streamlit run app.py
```

## Limits

- Thresholds are tuned on one synthetic dataset; real systems need tuning per system and per metric.
- The diagnosis rules cover four known patterns; anything else is flagged "Unclassified" and goes to manual investigation.
- No ticketing, alert routing or customer SLA logic.

## License

MIT
