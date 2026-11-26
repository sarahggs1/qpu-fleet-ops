# Fleet monitoring report – 2026-09-01 to 2026-10-30

Fictitious photonic QPU fleet, synthetic telemetry.

## Availability

| System | Hours within specification |
|---|---|
| QPU-A | 99.79 % |
| QPU-B | 97.01 % |
| QPU-C | 98.89 % |

## Incidents and first-level diagnosis

### 1. QPU-B – Fibre coupling degradation (critical)

- Started: 2026-10-01 13:00
- Subsystem: optics
- Likely cause: misalignment of the fibre coupling (mechanical or thermal drift); source itself not affected (g2 and visibility stable)
- Procedure: RB-01 · escalate to: Optics team
- Evidence:
  - coupling_eff: drift, slow drift of -0.0042 per day, detected on 2026-10-04 00:00 (worst 0.4845, baseline 0.6201)
  - source_brightness: drift, slow drift of -0.1225 per day, detected on 2026-10-04 14:00 (worst 13.79, baseline 18.01)
  - coupling_eff: limit, outside specification (min 0.5) (worst 0.4845, baseline 0.6201)
  - source_brightness: limit, outside specification (min 14.0) (worst 13.79, baseline 18.01)

### 2. QPU-C – Cryostat temperature excursion (critical)

- Started: 2026-10-14 19:00
- Subsystem: cryogenics
- Likely cause: cryocooler or compressor fault; detector and source performance follow the temperature
- Procedure: RB-02 · escalate to: Cryogenics team
- Evidence:
  - cryo_temp_K: spike, sudden change, 126 sigma (worst 6.356, baseline 3.201)
  - detector_eff: spike, sudden change, 83 sigma (worst 0.5203, baseline 0.899)
  - dark_counts_hz: spike, sudden change, 106 sigma (worst 407.7, baseline 31.01)
  - source_brightness: spike, sudden change, 32 sigma (worst 9.491, baseline 17.97)
  - g2: spike, sudden change, 48 sigma (worst 0.1154, baseline 0.0201)
  - hom_visibility: spike, sudden change, 38 sigma (worst 0.7839, baseline 0.9386)
  - cryo_temp_K: limit, outside specification (max 4.0) (worst 6.356, baseline 3.201)
  - detector_eff: limit, outside specification (min 0.8) (worst 0.5203, baseline 0.899)
  - g2: limit, outside specification (max 0.05) (worst 0.1154, baseline 0.0201)
  - dark_counts_hz: limit, outside specification (max 150.0) (worst 407.7, baseline 31.01)
  - source_brightness: limit, outside specification (min 14.0) (worst 9.491, baseline 17.97)
  - hom_visibility: limit, outside specification (min 0.88) (worst 0.7839, baseline 0.9386)

### 3. QPU-A – Excitation laser power loss (critical)

- Started: 2026-10-23 00:00
- Subsystem: laser / control electronics
- Likely cause: laser power drop; brightness follows, single-photon quality unchanged
- Procedure: RB-03 · escalate to: Electronics and control software team
- Evidence:
  - source_brightness: limit, outside specification (min 14.0) (worst 12.39, baseline 17.95)
  - source_brightness: spike, sudden change, 19 sigma (worst 12.39, baseline 17.95)
  - laser_power_mW: limit, outside specification (min 1.7) (worst 1.386, baseline 2.002)
  - laser_power_mW: spike, sudden change, 37 sigma (worst 1.386, baseline 2.002)

## Early warning

| System | Incident | First warning | First limit alarm | Lead time (days) |
|---|---|---|---|---|
| QPU-B | Fibre coupling degradation | 2026-10-04 00:00 | 2026-10-25 17:00 | 21.7 |
| QPU-C | Cryostat temperature excursion | 2026-10-14 19:00 | 2026-10-14 21:00 | 0.1 |
| QPU-A | Excitation laser power loss | 2026-10-23 00:00 | 2026-10-23 00:00 | 0.0 |

## Corrective interventions to plan

| system_id   | site    | incident                       | severity   | task                                                 | mode    |   duration_h | spare_parts                           | expertise                          | procedure   | escalate_to                           | status   |
|:------------|:--------|:-------------------------------|:-----------|:-----------------------------------------------------|:--------|-------------:|:--------------------------------------|:-----------------------------------|:------------|:--------------------------------------|:---------|
| QPU-B       | Germany | Fibre coupling degradation     | critical   | Fibre coupling realignment and stability check       | on site |            4 | fibre patch cords, index-matching gel | optics engineer                    | RB-01       | Optics team                           | to plan  |
| QPU-C       | Canada  | Cryostat temperature excursion | critical   | Cryocooler and compressor inspection after excursion | on site |            6 | compressor helium top-up kit          | cryogenics technician              | RB-02       | Cryogenics team                       | to plan  |
| QPU-A       | France  | Excitation laser power loss    | critical   | Laser power log review, firmware and interlock check | remote  |            2 | none                                  | control software engineer (remote) | RB-03       | Electronics and control software team | to plan  |

## Preventive maintenance due within 90 days (as of 2026-10-31)

| system_id   | site    | task                                     |   operating_hours |   due_at_hours | due_date   |   days_left |   duration_h | spare_parts                            | expertise                     | procedure   |
|:------------|:--------|:-----------------------------------------|------------------:|---------------:|:-----------|------------:|-------------:|:---------------------------------------|:------------------------------|:------------|
| QPU-C       | Canada  | Cryocooler cold head service             |              9640 |          10000 | 2026-11-15 |          15 |            8 | cold head seal kit, adsorber cartridge | cryogenics technician         | RB-02       |
| QPU-B       | Germany | Excitation laser check and recalibration |              7640 |           8760 | 2026-12-16 |          46 |            3 | none                                   | laser and control electronics | RB-03       |
