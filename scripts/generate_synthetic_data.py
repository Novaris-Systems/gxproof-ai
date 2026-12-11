#!/usr/bin/env python3
"""Generate the synthetic records for the GxProof AI prototype.

Everything this script writes is fictional. "Sahyadri Formulations" is an
invented tablet manufacturer; every deviation, batch, person, equipment
number, CAPA and result below is made up for the prototype. No real SOP,
batch record, deviation report or company text was used.

Outputs (data/records/):
  past_deviations.csv   ~200 past deviations, Jan 2024 – Nov 2026
  equipment.csv         equipment master
  equipment_log.csv     calibration, preventive maintenance, tooling and breakdown events
  training_records.csv  SOP training per employee and SOP revision

The output is deterministic (fixed seed). ``--check`` regenerates in memory
and fails if the committed files differ, so CI catches hand edits that the
generator would silently overwrite.

A handful of rows are written by hand (``PLANTED``) because the demo and
the later evaluation depend on them: recurring hardness failures on
compression line 2, a CAPA on turret-speed changes whose effectiveness
check is still pending, and repeated cases of operators working to a
superseded SOP revision. Everything else is drawn from templates.
"""

from __future__ import annotations

import argparse
import csv
import io
import random
import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Callable

SEED = 20261212
REPO = Path(__file__).resolve().parent.parent
OUT = REPO / "data" / "records"
START, END = date(2024, 1, 3), date(2026, 11, 20)
AS_OF = date(2026, 11, 30)  # register extract date
N_DEVIATIONS = 200

# --------------------------------------------------------------------------
# Plant master data (fictional)
# --------------------------------------------------------------------------

PRODUCTS = {
    "SF-P101": dict(name="Paracetamol Tablets IP 500 mg", coated=False, hard=(6.0, 10.0), wt=600, wt_tol=5.0,
                    lod=(1.0, 2.5), fri=1.0, press=["CMP-02"], tooling="PS-07"),
    "SF-P118": dict(name="Amlodipine Besylate Tablets IP 5 mg", coated=False, hard=(4.0, 7.0), wt=200, wt_tol=7.5,
                    lod=(1.5, 3.0), fri=1.0, press=["CMP-01"], tooling="PS-09"),
    "SF-P205": dict(name="Metformin Hydrochloride Tablets USP 500 mg", coated=True, hard=(12.0, 18.0), wt=560,
                    wt_tol=5.0, lod=(1.0, 2.0), fri=0.8, press=["CMP-01", "CMP-02"], tooling="PS-04",
                    wg=(2.5, 3.5)),
    "SF-P242": dict(name="Cetirizine Hydrochloride Tablets USP 10 mg", coated=True, hard=(5.0, 9.0), wt=160,
                    wt_tol=7.5, lod=(2.0, 3.5), fri=1.0, press=["CMP-01"], tooling="PS-11", wg=(3.0, 4.0)),
}

EQUIPMENT = [
    # id, name, area, type, calibration/PM frequency
    ("DSP-01", "Dispensing booth with reverse laminar air flow", "Dispensing", "Facility", "PM quarterly"),
    ("WB-03", "Weighing balance, 60 kg", "Dispensing", "Instrument", "Calibration monthly; verification daily"),
    ("WB-05", "Weighing balance, 600 g", "Dispensing", "Instrument", "Calibration monthly; verification daily"),
    ("RMG-01", "Rapid mixer granulator, 600 L", "Granulation", "Process equipment", "PM quarterly"),
    ("FBD-01", "Fluid bed dryer, 300 kg", "Granulation", "Process equipment", "PM quarterly; inlet temperature probe calibration quarterly"),
    ("MB-01", "Moisture balance (loss on drying)", "Granulation", "Instrument", "Calibration monthly"),
    ("MLT-01", "Multi mill", "Granulation", "Process equipment", "PM quarterly"),
    ("BLD-01", "Octagonal blender, 1200 L", "Blending", "Process equipment", "PM quarterly"),
    ("CMP-01", "Rotary tablet press, compression line 1, 35 stations", "Compression", "Process equipment", "PM quarterly"),
    ("CMP-02", "Rotary tablet press, compression line 2, 27 stations", "Compression", "Process equipment", "PM quarterly"),
    ("HT-01", "Tablet hardness tester, compression line 1", "Compression", "Instrument", "Calibration quarterly"),
    ("HT-02", "Tablet hardness tester, compression line 2", "Compression", "Instrument", "Calibration quarterly"),
    ("FT-01", "Friability tester", "Compression", "Instrument", "Calibration quarterly"),
    ("DT-01", "Disintegration tester", "Compression", "Instrument", "Calibration quarterly"),
    ("MD-02", "Metal detector, compression line 2", "Compression", "Instrument", "Challenge test per batch; PM quarterly"),
    ("PS-04", "Punch set, 12.7 mm round biconvex (SF-P205)", "Compression", "Tooling", "Inspection every 250,000 compressions"),
    ("PS-07", "Punch set, 13.0 mm round flat bevelled (SF-P101)", "Compression", "Tooling", "Inspection every 250,000 compressions"),
    ("PS-09", "Punch set, 8.0 mm round flat (SF-P118)", "Compression", "Tooling", "Inspection every 250,000 compressions"),
    ("PS-11", "Punch set, 7.0 mm round biconvex (SF-P242)", "Compression", "Tooling", "Inspection every 250,000 compressions"),
    ("COT-01", "Perforated pan auto coater, 48 inch", "Coating", "Process equipment", "PM quarterly; spray gun inspection monthly"),
    ("BPL-01", "Blister packing line 1", "Packaging", "Process equipment", "PM quarterly; sealing temperature sensor calibration quarterly"),
    ("AHU-07", "Air handling unit, compression block", "Utilities", "Utility", "PM quarterly"),
    ("DH-02", "Dehumidifier, compression cubicles", "Utilities", "Utility", "PM quarterly"),
    ("PW-01", "Purified water generation and loop", "Utilities", "Utility", "PM quarterly; conductivity sensor calibration quarterly"),
]

EMPLOYEES = [
    # id, name, role, joined, sops
    ("OP-104", "S. Pawar", "Compression operator", date(2019, 6, 3), ["SF-PR-001", "SF-PR-003", "SF-EN-001", "SF-QA-001"]),
    ("OP-108", "D. Salunkhe", "Packaging operator", date(2020, 2, 17), ["SF-PR-001", "SF-EN-001", "SF-QA-001"]),
    ("OP-117", "K. Gaikwad", "Compression operator", date(2021, 8, 9), ["SF-PR-001", "SF-PR-003", "SF-EN-001", "SF-QA-001"]),
    ("OP-121", "A. Kale", "Granulation operator", date(2019, 11, 18), ["SF-PR-001", "SF-PR-002", "SF-EN-001", "SF-QA-001"]),
    ("OP-126", "M. Bhosale", "Compression operator", date(2020, 9, 7), ["SF-PR-001", "SF-PR-003", "SF-EN-001", "SF-QA-001"]),
    ("OP-131", "R. Thorat", "Production operator (cleaning)", date(2022, 1, 10), ["SF-PR-001", "SF-EN-001", "SF-QA-001"]),
    ("OP-142", "P. More", "Granulation operator", date(2022, 7, 4), ["SF-PR-001", "SF-PR-002", "SF-EN-001", "SF-QA-001"]),
    ("OP-149", "T. Jagtap", "Coating operator", date(2021, 3, 22), ["SF-PR-001", "SF-PR-004", "SF-EN-001", "SF-QA-001"]),
    ("OP-156", "V. Mane", "Packaging operator", date(2023, 2, 13), ["SF-PR-001", "SF-EN-001", "SF-QA-001"]),
    ("OP-163", "S. Kadam", "Dispensing operator", date(2022, 10, 3), ["SF-PR-001", "SF-EN-001", "SF-QA-001"]),
    ("SUP-21", "R. Shinde", "Production supervisor, compression and coating", date(2017, 4, 3),
     ["SF-PR-001", "SF-PR-003", "SF-PR-004", "SF-EN-001", "SF-QA-001", "SF-QA-002", "SF-QA-006"]),
    ("SUP-24", "G. Chavan", "Production supervisor, dispensing and granulation", date(2018, 1, 15),
     ["SF-PR-001", "SF-PR-002", "SF-EN-001", "SF-QA-001", "SF-QA-002", "SF-QA-006"]),
    ("SUP-27", "N. Pathak", "Packaging supervisor", date(2018, 8, 20), ["SF-PR-001", "SF-EN-001", "SF-QA-001", "SF-QA-006"]),
    ("IPC-05", "N. Kulkarni", "In-process control chemist", date(2019, 5, 6), ["SF-PR-002", "SF-PR-003", "SF-PR-004", "SF-QA-001"]),
    ("IPC-08", "H. Sawant", "In-process control chemist", date(2021, 12, 1), ["SF-PR-002", "SF-PR-003", "SF-PR-004", "SF-QA-001"]),
    ("EN-31", "V. Jadhav", "Engineering technician, tooling and maintenance", date(2018, 3, 12), ["SF-EN-002", "SF-QA-001", "SF-QA-004"]),
    ("EN-35", "Y. Kamble", "Instrumentation and calibration technician", date(2020, 6, 1), ["SF-EN-002", "SF-QA-001"]),
    ("QA-11", "A. Joshi", "QA officer", date(2019, 9, 2),
     ["SF-QA-001", "SF-QA-002", "SF-QA-003", "SF-QA-004", "SF-QA-005", "SF-QA-006", "SF-PR-001"]),
    ("QA-14", "F. Shaikh", "QA officer", date(2022, 4, 18),
     ["SF-QA-001", "SF-QA-002", "SF-QA-003", "SF-QA-004", "SF-QA-005", "SF-QA-006", "SF-PR-001"]),
    ("QA-02", "M. Deshpande", "Head of Quality Assurance (Quality Unit approver)", date(2016, 7, 1),
     ["SF-QA-001", "SF-QA-002", "SF-QA-003", "SF-QA-004", "SF-QA-005", "SF-QA-006"]),
    ("PR-01", "S. Patil", "Head of Production", date(2016, 10, 3),
     ["SF-QA-001", "SF-QA-002", "SF-QA-003", "SF-QA-004", "SF-QA-006", "SF-PR-001"]),
]

# Every SOP's revisions: (version, effective date). The markdown header of each
# SOP in data/sops must name the latest entry; tests/test_data_integrity.py checks it.
SOP_VERSIONS = {
    "SF-QA-001": [(4, date(2023, 3, 1)), (5, date(2024, 8, 1)), (6, date(2026, 2, 1))],
    "SF-QA-002": [(2, date(2023, 9, 1)), (3, date(2025, 5, 1))],
    "SF-QA-003": [(3, date(2024, 4, 1)), (4, date(2025, 11, 1))],
    "SF-QA-004": [(4, date(2023, 10, 1)), (5, date(2025, 3, 1))],
    "SF-QA-005": [(3, date(2024, 6, 1)), (4, date(2026, 1, 15))],
    "SF-QA-006": [(2, date(2023, 5, 1)), (3, date(2025, 1, 10))],
    "SF-PR-001": [(3, date(2023, 1, 9)), (4, date(2024, 11, 1)), (5, date(2026, 6, 1))],
    "SF-PR-002": [(3, date(2024, 2, 1)), (4, date(2025, 9, 1))],
    "SF-PR-003": [(3, date(2023, 6, 1)), (4, date(2025, 7, 1)), (5, date(2026, 9, 15))],
    "SF-PR-004": [(2, date(2023, 8, 1)), (3, date(2025, 4, 1))],
    "SF-EN-001": [(3, date(2024, 3, 1)), (4, date(2025, 12, 1))],
    "SF-EN-002": [(3, date(2023, 2, 1)), (4, date(2024, 7, 1))],
}


def batch_for(d: date, rng: random.Random) -> str:
    """Plant-wide sequential batch numbers, roughly 2.94 batches a day."""
    return f"SF-{21000 + round((d - date(2024, 1, 1)).days * 2.94) + rng.randint(-4, 4)}"


def pick(rng: random.Random, *options: str) -> str:
    return rng.choice(options)


def hhmm(rng: random.Random) -> str:
    return f"{rng.choice([8, 9, 10, 11, 13, 14, 15, 16, 17, 19, 20, 22, 23])}:00"


def emp(eid: str) -> str:
    name = next(e[1] for e in EMPLOYEES if e[0] == eid)
    return f"{eid} ({name})"


def no_capa(correction: str) -> str:
    return f"None — correction only: {correction}"


# --------------------------------------------------------------------------
# Deviation templates. Each returns the row fields that vary; the caller adds
# id, date, batch, and resolves {capa} to a CAPA number.
# --------------------------------------------------------------------------

Row = dict


def t_hardness_tooling(rng: random.Random, d: date) -> Row:
    pc = rng.choice(["SF-P118", "SF-P205", "SF-P242"])
    p = PRODUCTS[pc]
    lo = p["hard"][0]
    mean = round(lo + rng.uniform(-0.6, 0.3), 1)
    n = rng.randint(2, 5)
    k = rng.randint(2, 4)
    wear = round(rng.uniform(0.051, 0.068), 3)
    return dict(
        area="Compression", equipment="CMP-01", product=pc, category="Process — in-process control result outside limit",
        classification="Major",
        description=pick(rng,
            f"At the {hhmm(rng)} hourly IPC on CMP-01, mean hardness was {mean} kP and {n} of 10 tablets were below the lower limit of {lo} kP. Press stopped; tablets compressed since the last passing check were segregated.",
            f"IPC hardness on CMP-01 failed: {n} of 10 tablets below {lo} kP (mean {mean} kP). Weight and thickness within limits. Compression halted and the affected containers placed on hold.",
        ),
        root_cause_category="Equipment — tooling wear",
        root_cause=pick(rng,
            f"Tip wear on {k} upper punches of set {p['tooling']} measured {wear} mm against the 0.05 mm limit at the post-event inspection; wear progressed faster than the inspection interval assumed on this granule.",
            f"Worn upper punch tips on {k} stations of {p['tooling']} ({wear} mm, limit 0.05 mm) reduced effective compression on those stations.",
        ),
        capa=f"CAPA-{{capa}}: replace the worn punches and re-inspect the full set; shorten the inspection interval for {p['tooling']} to 200,000 compressions under SF-EN-002 pending a wear-trend review.",
        _eff="Effective — no tooling-related hardness failures on CMP-01 in the 90-day review.",
    )


def t_hardness_high_lod(rng: random.Random, d: date) -> Row:
    pc = rng.choice(["SF-P101", "SF-P118", "SF-P205"])
    p = PRODUCTS[pc]
    hi = p["hard"][1]
    press = rng.choice(p["press"])
    lod = round(p["lod"][1] - rng.uniform(0.0, 0.15), 2)
    return dict(
        area="Compression", equipment=press, product=pc, category="Process — in-process control result outside limit",
        classification="Major",
        description=f"Hardness above the upper limit of {hi} kP at the {hhmm(rng)} IPC on {press} (maximum {round(hi + rng.uniform(0.3, 1.4), 1)} kP; {rng.randint(2, 4)} of 10 tablets above limit). Disintegration time {rng.randint(9, 14)} min, within limit.",
        root_cause_category="Process — granule property variation",
        root_cause=f"Dried granule LOD of {lod}% was at the upper end of the {p['lod'][0]}–{p['lod'][1]}% limit; the higher moisture made the granule more plastic and raised hardness at the set compression force.",
        capa=f"CAPA-{{capa}}: add an alert limit of {round(p['lod'][1] - 0.3, 1)}% LOD in SF-PR-002 at which drying is extended and compression force reviewed before start; trend LOD against hardness for the product.",
        _eff="Effective — LOD alert applied on subsequent batches; no recurrence in the 90-day review.",
    )


def t_weight_variation(rng: random.Random, d: date) -> Row:
    pc = rng.choice(list(PRODUCTS))
    p = PRODUCTS[pc]
    press = rng.choice(p["press"])
    cause = rng.random()
    if cause < 0.5:
        rcc = "Process — granule property variation"
        rc = f"Fines above 30% in the lubricated blend (sieve analysis {rng.randint(31, 38)}% passing 60 mesh) caused uneven die fill."
        capa = "CAPA-{capa}: add a fines check of the milled granule to SF-PR-002 with an action limit of 30% passing 60 mesh; review mill screen selection."
    else:
        rcc = "Equipment — malfunction or breakdown"
        rc = f"Force-feeder paddle on {press} worn at two blades, giving intermittent die fill; found at engineering inspection."
        capa = f"CAPA-{{capa}}: replace the feeder paddle; add paddle blade inspection to the quarterly PM checklist for {press}."
    return dict(
        area="Compression", equipment=press, product=pc, category="Process — in-process control result outside limit",
        classification="Major",
        description=f"Average weight of 20 tablets at the {hhmm(rng)} check was outside the ±{p['wt_tol']}% limit around {p['wt']} mg ({round(p['wt'] * (1 + rng.choice([-1, 1]) * rng.uniform(0.052, 0.08)), 1)} mg). Individual weights scattered more than at the previous checks.",
        root_cause_category=rcc, root_cause=rc, capa=capa,
        _eff="Effective — no weight-variation deviations on the press in the 90-day review.",
    )


def t_capping(rng: random.Random, d: date) -> Row:
    pc = rng.choice(["SF-P101", "SF-P205", "SF-P242"])
    p = PRODUCTS[pc]
    press = rng.choice(p["press"])
    lod = round(p["lod"][0] - rng.uniform(0.15, 0.45), 2)
    return dict(
        area="Compression", equipment=press, product=pc, category="Process — in-process control result outside limit",
        classification="Major",
        description=f"Capping seen in {rng.randint(3, 9)} tablets during the friability test at the {hhmm(rng)} IPC on {press}; friability {round(p['fri'] + rng.uniform(0.1, 0.6), 2)}% against a limit of NMT {p['fri']}%.",
        root_cause_category="Process — granule property variation",
        root_cause=f"Over-dried granules: LOD {lod}% against the {p['lod'][0]}–{p['lod'][1]}% limit was recorded but the batch was released to blending without QA review because the moisture balance printout was attached late.",
        capa="CAPA-{capa}: make the LOD result a hold point in the BMR that IPC must sign before granules move to blending; retrain granulation operators on SF-PR-002.",
        _eff="Effective — hold point in use; no capping deviations in the 90-day review.",
    )


def t_sticking_rh(rng: random.Random, d: date) -> Row:
    pc = rng.choice(["SF-P101", "SF-P205"])
    press = rng.choice(PRODUCTS[pc]["press"])
    rh = rng.randint(57, 64)
    return dict(
        area="Compression", equipment=press, product=pc, category="Environment — area condition outside limit",
        classification="Major",
        description=f"Sticking and picking on upper punch faces on {press} from about {hhmm(rng)}; logo fill-in on tablets. Cubicle RH read {rh}% (limit NMT 55%).",
        root_cause_category="Environment — temperature or RH excursion",
        root_cause=pick(rng,
            f"Dehumidifier DH-02 tripped on high condenser pressure during monsoon humidity; RH rose to {rh}% and the granule picked up moisture on the press.",
            f"AHU-07 dehumidification coil iced up and RH in the compression cubicle reached {rh}%; the hygroscopic granule stuck to punch faces.",
        ),
        capa="CAPA-{capa}: add an RH alarm at 52% to the compression cubicle BMS with operator response in SF-PR-003; schedule DH-02 condenser service before each monsoon.",
        _eff=pick(rng, "Effective — no sticking deviations linked to RH in the next 90 days.",
                  "Not effective — RH-related sticking recurred in the following monsoon; CAPA extended to add standby dehumidification."),
        _months=(6, 7, 8, 9),
    )


def t_metal_detector(rng: random.Random, d: date) -> Row:
    pc = rng.choice(["SF-P101", "SF-P205"])
    return dict(
        area="Compression", equipment="MD-02", product=pc, category="Equipment — failure or malfunction",
        classification="Major",
        description=f"Metal detector MD-02 failed the {pick(rng, 'start-of-shift', 'mid-batch', 'end-of-batch')} challenge test with the {pick(rng, '0.8 mm ferrous', '1.0 mm non-ferrous', '1.2 mm stainless steel')} test piece. Tablets passed since the last successful challenge were held for re-inspection.",
        root_cause_category="Equipment — malfunction or breakdown",
        root_cause=pick(rng, "Reject flap actuator solenoid stuck intermittently; the detector signalled but the flap did not divert.",
                        "Detector head sensitivity had drifted after a firmware reset during PM and was not re-verified."),
        capa="CAPA-{capa}: repair and re-qualify MD-02; add a challenge test after any PM or firmware change to SF-EN-002.",
        _eff="Effective — all subsequent challenge tests passed in the 90-day review.",
    )


def t_thickness_alert(rng: random.Random, d: date) -> Row:
    pc = rng.choice(list(PRODUCTS))
    press = rng.choice(PRODUCTS[pc]["press"])
    return dict(
        area="Compression", equipment=press, product=pc, category="Process — in-process control result outside alert limit",
        classification="Minor",
        description=f"Tablet thickness at the {hhmm(rng)} check was outside the alert range but within the specification. Press adjusted by the operator under supervisor instruction; next two checks within the alert range.",
        root_cause_category="Process — normal variation",
        root_cause="Normal drift of fill depth over the run; no assignable cause found.",
        capa=no_capa("adjustment recorded in the BMR; included in the monthly IPC trend review"),
    )


def t_hardness_tester_cal(rng: random.Random, d: date) -> Row:
    ht = rng.choice(["HT-01", "HT-02"])
    pc = rng.choice(["SF-P101", "SF-P205"] if ht == "HT-02" else ["SF-P118", "SF-P242", "SF-P205"])
    return dict(
        area="Compression", equipment=ht, product=pc, category="Equipment — calibration status",
        classification="Major",
        description=pick(rng,
            f"Hardness tester {ht} was used for IPC for {rng.randint(1, 3)} days after its calibration due date; found by QA during BMR review.",
            f"Daily verification of {ht} with the reference weight read {round(rng.uniform(0.3, 0.6), 1)} kP high; IPC results since the previous verification were in doubt.",
        ),
        root_cause_category="Equipment — calibration",
        root_cause=pick(rng,
            "Calibration due date was tracked on a paper schedule that was not updated after the instrument was moved between lines.",
            "Load cell drift; as-found calibration out of tolerance. Previous IPC results re-evaluated with the as-found error and remained within limits.",
        ),
        capa="CAPA-{capa}: move instrument calibration tracking into the electronic calibration register with an interlock label; add a calibration-status check to the start-of-batch line clearance in SF-PR-001.",
        _eff="Effective — no instrument used beyond its due date in the 90-day review.",
    )


def t_lod_high(rng: random.Random, d: date) -> Row:
    pc = rng.choice(list(PRODUCTS))
    p = PRODUCTS[pc]
    lod = round(p["lod"][1] + rng.uniform(0.1, 0.7), 2)
    cause = rng.random()
    if cause < 0.4:
        rcc, rc = "Equipment — calibration", f"FBD-01 inlet air temperature probe read {rng.randint(3, 6)} °C high; actual inlet temperature was below the set point, so drying was incomplete in the set time."
        capa = "CAPA-{capa}: recalibrate the probe; reduce the probe calibration interval from six months to quarterly in SF-EN-002."
    elif cause < 0.7:
        rcc, rc = "Equipment — malfunction or breakdown", "FBD-01 filter bags partially blinded; air flow was about 20% below normal, slowing drying."
        capa = "CAPA-{capa}: replace filter bags; add a differential-pressure limit across the bags to the FBD-01 drying record."
    else:
        rcc, rc = "Personnel — procedure not followed", "Drying stopped at the BMR time without the LOD end-point check required by SF-PR-002; operator assumed the time was sufficient."
        capa = "CAPA-{capa}: retrain granulation operators on the LOD end-point; make the LOD entry a mandatory field before the 'drying complete' step can be signed."
    return dict(
        area="Granulation", equipment="FBD-01", product=pc, category="Process — in-process control result outside limit",
        classification="Major",
        description=f"Loss on drying of dried granules {lod}% against the limit of {p['lod'][0]}–{p['lod'][1]}% (MB-01). Granules returned to FBD-01 for additional drying under QA approval.",
        root_cause_category=rcc, root_cause=rc, capa=capa,
        _eff="Effective — LOD within limit at first check on subsequent batches in the 90-day review.",
    )


def t_binder_time(rng: random.Random, d: date) -> Row:
    pc = rng.choice(list(PRODUCTS))
    return dict(
        area="Granulation", equipment="RMG-01", product=pc, category="Process — parameter outside BMR range",
        classification="Major",
        description=f"Binder addition took {rng.randint(5, 8)} min against the BMR range of 2–4 min. Wet mass end-point (impeller amperage) reached normally; granules met LOD and sieve limits.",
        root_cause_category=pick(rng, "Equipment — malfunction or breakdown", "Personnel — procedure not followed"),
        root_cause=pick(rng, "Binder transfer pump delivered a low flow because of a partly closed suction valve.",
                        "Operator added binder manually in portions after the pump tripped, without informing the supervisor."),
        capa="CAPA-{capa}: add a binder pump flow check to the pre-start checklist; state in SF-PR-002 that a pump failure stops the step until the supervisor decides.",
        _eff="Effective — no recurrence in the 90-day review.",
    )


def t_fbd_bag_tear(rng: random.Random, d: date) -> Row:
    pc = rng.choice(list(PRODUCTS))
    return dict(
        area="Granulation", equipment="FBD-01", product=pc, category="Equipment — failure or malfunction",
        classification="Major",
        description=f"Filter bag tear found on FBD-01 at unloading; fine powder seen on the exhaust side. Yield after drying {round(rng.uniform(94.0, 96.5), 1)}% against the usual 98–99%.",
        root_cause_category="Equipment — malfunction or breakdown",
        root_cause="Bag seam failure at the clamp ring; the bag had been in use beyond its recommended number of cycles because the usage log was not maintained.",
        capa="CAPA-{capa}: replace the bag set; start a bag-usage log with a cycle limit; add a bag integrity check before each batch to the FBD-01 operating instruction.",
        _eff="Effective — no bag failures in the 90-day review.",
    )


def t_blend_gdp(rng: random.Random, d: date) -> Row:
    pc = rng.choice(list(PRODUCTS))
    return dict(
        area="Blending", equipment="BLD-01", product=pc, category="Documentation — good documentation practice",
        classification="Minor",
        description=pick(rng,
            "Lubrication blend time recorded as 50 min instead of 5 min in the BMR; the blender PLC printout confirmed 5 min.",
            "Blending start time overwritten without a single-line strike-through, date and signature.",
        ),
        root_cause_category="Documentation — good documentation practice error",
        root_cause="Entry error by the operator; the step itself was performed correctly as shown by the equipment printout.",
        capa=no_capa("entry corrected per GDP with justification; individual coaching on GDP recorded"),
    )


def t_lubricant_early(rng: random.Random, d: date) -> Row:
    pc = rng.choice(list(PRODUCTS))
    return dict(
        area="Blending", equipment="BLD-01", product=pc, category="Process — sequence not followed",
        classification="Major",
        description="Magnesium stearate was added before the pre-lubrication blend was complete. Blend uniformity samples from 10 locations were tested before compression.",
        root_cause_category="Personnel — procedure not followed",
        root_cause="Two batches of the same product were being blended back to back and the operator read the step sequence from the previous batch's BMR page.",
        capa="CAPA-{capa}: issue BMR pages per stage with the batch number pre-printed on each page; add a supervisor check before lubricant addition.",
        _eff="Effective — no sequence errors in the 90-day review.",
    )


def t_balance_verification(rng: random.Random, d: date) -> Row:
    wb = rng.choice(["WB-03", "WB-05"])
    pc = rng.choice(list(PRODUCTS))
    return dict(
        area="Dispensing", equipment=wb, product=pc, category="Equipment — calibration status",
        classification="Minor",
        description=f"Daily verification of balance {wb} not recorded before dispensing started; the verification was done {rng.randint(40, 120)} min later and passed.",
        root_cause_category="Personnel — procedure not followed",
        root_cause="Shift change; the incoming operator assumed the outgoing shift had verified the balance.",
        capa=no_capa("verification recorded with a late-entry note; materials dispensed before it were re-weighed and confirmed"),
    )


def t_wrong_quantity(rng: random.Random, d: date) -> Row:
    pc = rng.choice(list(PRODUCTS))
    return dict(
        area="Dispensing", equipment="WB-03", product=pc, category="Material — dispensing error",
        classification="Major",
        description=f"Second-person verification found {pick(rng, 'povidone', 'microcrystalline cellulose', 'croscarmellose sodium', 'maize starch')} dispensed at {rng.randint(108, 125)}% of the BMR quantity. Corrected before release to granulation.",
        root_cause_category="Personnel — procedure not followed",
        root_cause="Operator dispensed from the quantity for a larger batch size printed on the adjacent dispensing sheet.",
        capa="CAPA-{capa}: one dispensing sheet on the booth at a time; label sheets with batch size in large print.",
        _eff="Effective — no dispensing quantity errors in the 90-day review.",
    )


def t_rlaf_dp(rng: random.Random, d: date) -> Row:
    return dict(
        area="Dispensing", equipment="DSP-01", product=rng.choice(list(PRODUCTS)), category="Environment — area condition outside limit",
        classification="Minor",
        description=f"RLAF differential pressure alarm on DSP-01 for {rng.randint(4, 15)} min during dispensing. Dispensing paused; no material exposed while the alarm was active.",
        root_cause_category="Utilities — HVAC or water system",
        root_cause="Pre-filter loading; filter replaced and pressure restored.",
        capa=no_capa("filter replaced; pre-filter change frequency reviewed in the next PM"),
    )


def t_coating_wg(rng: random.Random, d: date) -> Row:
    pc = rng.choice(["SF-P205", "SF-P242"])
    p = PRODUCTS[pc]
    return dict(
        area="Coating", equipment="COT-01", product=pc, category="Process — in-process control result outside limit",
        classification="Major",
        description=f"Coating weight gain {round(p['wg'][0] - rng.uniform(0.2, 0.6), 2)}% at the end of spraying against the {p['wg'][0]}–{p['wg'][1]}% limit; tablets looked mottled.",
        root_cause_category="Equipment — malfunction or breakdown",
        root_cause="One spray gun nozzle partly blocked by dried suspension; spray rate log showed a drop after the second hour that was not acted on.",
        capa="CAPA-{capa}: add an hourly spray-rate check per gun to the coating record with an action limit; clean nozzles at every suspension changeover.",
        _eff="Effective — weight gain within limit on subsequent batches in the 90-day review.",
    )


def t_coating_rh(rng: random.Random, d: date) -> Row:
    pc = rng.choice(["SF-P205", "SF-P242"])
    return dict(
        area="Coating", equipment="COT-01", product=pc, category="Process — appearance defect",
        classification="Major",
        description=f"Logo bridging and edge peeling on about {rng.randint(1, 4)}% of tablets in an AQL check after coating.",
        root_cause_category="Environment — temperature or RH excursion",
        root_cause="Inlet air dew point high during monsoon; coating dried slowly and bridged the logo.",
        capa="CAPA-{capa}: set a maximum inlet dew point in SF-PR-004 with an increased inlet temperature range for monsoon months.",
        _eff="Effective — no bridging in the next 90 days.",
        _months=(6, 7, 8, 9),
    )


def t_suspension_hold(rng: random.Random, d: date) -> Row:
    pc = rng.choice(["SF-P205", "SF-P242"])
    return dict(
        area="Coating", equipment="COT-01", product=pc, category="Process — hold time exceeded",
        classification="Major",
        description=f"Coating suspension used {rng.randint(26, 40)} h after preparation against a 24 h hold time.",
        root_cause_category="Personnel — procedure not followed",
        root_cause="Coating was delayed by a COT-01 breakdown and the suspension preparation time was not checked before restart.",
        capa="CAPA-{capa}: label suspension vessels with a use-by time; add the check to the coating start step in SF-PR-004.",
        _eff="Effective — no hold-time exceedances in the 90-day review.",
    )


def t_blister_leak(rng: random.Random, d: date) -> Row:
    pc = rng.choice(list(PRODUCTS))
    return dict(
        area="Packaging", equipment="BPL-01", product=pc, category="Process — in-process control result outside limit",
        classification="Major",
        description=f"Blister leak test failed: {rng.randint(2, 6)} of 10 blisters showed dye ingress at the {hhmm(rng)} check.",
        root_cause_category=pick(rng, "Equipment — calibration", "Equipment — malfunction or breakdown"),
        root_cause=pick(rng, "Sealing roller temperature sensor read 8 °C high; actual sealing temperature was below range.",
                        "Knurling on the sealing roller worn, giving incomplete seal pattern at the edges."),
        capa="CAPA-{capa}: repair or recalibrate as found; add a seal-pattern visual check every 30 minutes to the packaging record.",
        _eff="Effective — leak tests passed in the 90-day review.",
    )


def t_overprint(rng: random.Random, d: date) -> Row:
    pc = rng.choice(list(PRODUCTS))
    return dict(
        area="Packaging", equipment="BPL-01", product=pc, category="Packaging — printed information error",
        classification="Major",
        description="Expiry date overprinted on blister foil did not match the BMR for the first strips; detected at the start-up check before any packs were cartoned.",
        root_cause_category="Personnel — procedure not followed",
        root_cause="Coding die for the previous batch was not changed; the start-up check caught it as designed.",
        capa="CAPA-{capa}: add a second-person sign-off of the coding die set-up before start-up.",
        _eff="Effective — no coding errors in the 90-day review.",
    )


def t_line_clearance_residue(rng: random.Random, d: date) -> Row:
    eq = rng.choice(["CMP-01", "CMP-02", "BPL-01", "COT-01"])
    area = {"CMP-01": "Compression", "CMP-02": "Compression", "BPL-01": "Packaging", "COT-01": "Coating"}[eq]
    pc = rng.choice(list(PRODUCTS))
    prev = rng.choice([p for p in PRODUCTS if p != pc])
    return dict(
        area=area, equipment=eq, product=pc, category="Line clearance — failure",
        classification="Major",
        description=f"During QA line clearance check before batch start, {rng.randint(2, 7)} tablets of the previous product {prev} were found {pick(rng, 'under the turret guard', 'in the discharge chute', 'behind the feed frame', 'in the rejection bin')}.",
        root_cause_category=pick(rng, "Cleaning — residue or inadequate cleaning", "Personnel — procedure not followed"),
        root_cause=pick(rng, "The area named was not on the line clearance checklist and was not cleaned or checked.",
                        "Operator skipped the area because the previous cleaning record showed it as cleaned."),
        capa="CAPA-{capa}: add the location to the line clearance checklist in SF-PR-001 with a photo guide; QA to verify the location at each clearance for three months.",
        _eff="Effective — no previous-product findings at line clearance in the 90-day review.",
    )


def t_lc_not_signed(rng: random.Random, d: date) -> Row:
    eq = rng.choice(["CMP-01", "CMP-02", "BPL-01", "RMG-01"])
    area = {"CMP-01": "Compression", "CMP-02": "Compression", "BPL-01": "Packaging", "RMG-01": "Granulation"}[eq]
    return dict(
        area=area, equipment=eq, product=rng.choice(list(PRODUCTS)), category="Line clearance — failure",
        classification="Major",
        description=f"Batch started on {eq} before QA signed the line clearance; QA signed {rng.randint(15, 50)} min after start. No previous-product material found on retrospective check.",
        root_cause_category="Personnel — procedure not followed",
        root_cause="Production started on the supervisor's verbal clearance while the QA officer was attending another line.",
        capa="CAPA-{capa}: make QA line clearance an interlock — the BMR stage cannot be issued to the line until the QA signature is recorded.",
        _eff="Effective — no starts before QA clearance in the 90-day review.",
    )


def t_cleaning_hold(rng: random.Random, d: date) -> Row:
    eq = rng.choice(["RMG-01", "BLD-01", "CMP-01", "CMP-02", "COT-01"])
    area = {"RMG-01": "Granulation", "BLD-01": "Blending", "CMP-01": "Compression", "CMP-02": "Compression", "COT-01": "Coating"}[eq]
    return dict(
        area=area, equipment=eq, product=rng.choice(list(PRODUCTS)), category="Cleaning — hold time exceeded",
        classification="Minor",
        description=f"{eq} held dirty for {rng.randint(52, 80)} h after use against the 48 h dirty equipment hold time in SF-EN-001. Equipment was not used; it was cleaned by the extended-hold procedure and swab results passed before release.",
        root_cause_category="Personnel — procedure not followed",
        root_cause="Cleaning crew was diverted to a product changeover on another line over a weekend; the hold-time status board was not updated.",
        capa="CAPA-{capa}: add dirty-hold expiry time to the equipment status label; supervisor to review status labels at shift start.",
        _eff="Effective — no hold-time exceedances in the 90-day review.",
    )


def t_visual_residue(rng: random.Random, d: date) -> Row:
    eq = rng.choice(["RMG-01", "BLD-01", "CMP-01", "CMP-02", "COT-01"])
    area = {"RMG-01": "Granulation", "BLD-01": "Blending", "CMP-01": "Compression", "CMP-02": "Compression", "COT-01": "Coating"}[eq]
    return dict(
        area=area, equipment=eq, product=rng.choice(list(PRODUCTS)), category="Cleaning — residue or inadequate cleaning",
        classification="Major",
        description=f"Visible white residue on {pick(rng, 'the impeller shaft seal', 'the blender baffle', 'the feed frame', 'the spray gun manifold', 'the die table')} of {eq} at QA visual inspection after cleaning.",
        root_cause_category="Cleaning — residue or inadequate cleaning",
        root_cause="The part was cleaned in place; SF-EN-001 does not require dismantling it, and residue builds up in the crevice.",
        capa="CAPA-{capa}: revise SF-EN-001 to dismantle the part at every product changeover; verify by swab for the next three cleanings.",
        _eff="Effective — visual and swab results clean in the 90-day review.",
    )


def t_not_qualified(rng: random.Random, d: date) -> Row:
    eq = rng.choice(["CMP-01", "CMP-02", "COT-01", "RMG-01"])
    area = {"CMP-01": "Compression", "CMP-02": "Compression", "COT-01": "Coating", "RMG-01": "Granulation"}[eq]
    return dict(
        area=area, equipment=eq, product=rng.choice(list(PRODUCTS)), category="Personnel — training or qualification",
        classification="Major",
        description=f"A newly transferred operator performed the set-up of {eq} under supervision but before on-the-job qualification on the equipment was signed off.",
        root_cause_category="Personnel — procedure not followed",
        root_cause="The supervisor treated 'under supervision' as permitted; SF-QA-006 requires qualification before independent or supervised set-up.",
        capa="CAPA-{capa}: clarify SF-QA-006 wording on supervised work; supervisor briefing on the training matrix.",
        _eff="Effective — no unqualified set-ups in the 90-day review.",
    )


def t_rh_excursion(rng: random.Random, d: date) -> Row:
    return dict(
        area="Compression", equipment=rng.choice(["AHU-07", "DH-02"]), product=rng.choice(["SF-P101", "SF-P205"]),
        category="Environment — area condition outside limit", classification="Minor",
        description=f"RH in the compression corridor reached {rng.randint(56, 60)}% for {rng.randint(20, 70)} min (limit NMT 55%). No product was exposed: presses were stopped for changeover.",
        root_cause_category="Utilities — HVAC or water system",
        root_cause="Dehumidifier regeneration heater failed; repaired the same shift.",
        capa=no_capa("repair recorded in the equipment log; event included in the monthly environmental trend"),
    )


def t_pw_conductivity(rng: random.Random, d: date) -> Row:
    return dict(
        area="Utilities", equipment="PW-01", product=rng.choice(list(PRODUCTS)), category="Utilities — water system alert",
        classification="Minor",
        description=f"Purified water loop conductivity reached the alert level ({round(rng.uniform(1.0, 1.2), 2)} µS/cm) for {rng.randint(10, 40)} min; below the action limit. Water was not drawn for binder preparation during the alert.",
        root_cause_category="Utilities — HVAC or water system",
        root_cause="RO membrane cleaning cycle due; conductivity returned to normal after the cycle.",
        capa=no_capa("cleaning cycle run; added to the utilities trend"),
    )


def t_rm_temperature(rng: random.Random, d: date) -> Row:
    return dict(
        area="Warehouse", equipment="—", product=rng.choice(list(PRODUCTS)), category="Environment — storage condition outside limit",
        classification="Minor",
        description=f"Raw material store temperature reached {rng.randint(26, 29)} °C for {rng.randint(2, 6)} h (limit NMT 25 °C) during a power outage. QA assessment found all stored materials within their labelled storage conditions.",
        root_cause_category="Utilities — HVAC or water system",
        root_cause="Store air conditioning was not on the backup generator circuit.",
        capa="CAPA-{capa}: move store air conditioning to the generator-backed supply.",
        _eff="Effective — no storage temperature excursions in the 90-day review.",
    )


def t_bmr_page_missing(rng: random.Random, d: date) -> Row:
    return dict(
        area=rng.choice(["Compression", "Granulation", "Packaging"]), equipment="—", product=rng.choice(list(PRODUCTS)),
        category="Documentation — record incomplete", classification="Major",
        description="At QA batch record review, the page for the in-process checks of one shift was missing from the BMR. The page was later found filed with another batch's records.",
        root_cause_category="Documentation — good documentation practice error",
        root_cause="Loose IPC sheets were used during a printer outage and were filed by date, not by batch.",
        capa="CAPA-{capa}: loose sheets only from a QA-issued, numbered pad reconciled at BMR review.",
        _eff="Effective — no missing pages in the 90-day review.",
    )


def t_mixup(rng: random.Random, d: date) -> Row:
    pc, other = "SF-P101", "SF-P118"
    return dict(
        area="Compression", equipment="CMP-02", product=pc, category="Material — product mix-up",
        classification="Critical",
        description=f"{rng.randint(2, 6)} tablets of {other} {PRODUCTS[other]['name']} were found in an in-process container of {pc} tablets during the AQL check before coating hold. All containers of the batch were quarantined.",
        root_cause_category="Cleaning — residue or inadequate cleaning",
        root_cause=f"Tablets of {other} had lodged in the CMP-02 discharge chute extension, which was not dismantled at the product changeover and was not on the line clearance checklist.",
        capa="CAPA-{capa}: 100% visual inspection of the affected batch under QA; add the chute extension to the SF-EN-001 dismantling list and the SF-PR-001 checklist; review all CMP-02 changeovers in the previous six months.",
        _eff="Effective — no foreign tablets found at the next 20 changeovers verified by QA.",
    )


def t_prefilled_ipc(rng: random.Random, d: date) -> Row:
    pc = rng.choice(list(PRODUCTS))
    press = rng.choice(PRODUCTS[pc]["press"])
    return dict(
        area="Compression", equipment=press, product=pc, category="Data integrity — record not contemporaneous",
        classification="Critical",
        description=f"QA walk-through found IPC hardness and thickness results for the {hhmm(rng)} check already written in the BMR about 40 minutes before the check time; the hardness tester printout for that time did not exist.",
        root_cause_category="Personnel — procedure not followed",
        root_cause="Operator pre-filled expected values to save time during a two-press assignment; staffing plan gave one operator two presses on that shift.",
        capa="CAPA-{capa}: data-integrity investigation of the operator's records for the previous three months; attach tester printouts to the BMR for every IPC check; staffing rule of one operator per running press.",
        _eff="Effective — printouts attached for all checks reviewed in the 90-day period; no further pre-filled entries found.",
    )


TEMPLATES: list[tuple[Callable[[random.Random, date], Row], float]] = [
    (t_hardness_tooling, 3), (t_hardness_high_lod, 3), (t_weight_variation, 6), (t_capping, 4),
    (t_sticking_rh, 5), (t_metal_detector, 2), (t_thickness_alert, 12), (t_hardness_tester_cal, 3),
    (t_lod_high, 6), (t_binder_time, 3), (t_fbd_bag_tear, 2), (t_blend_gdp, 12), (t_lubricant_early, 2),
    (t_balance_verification, 9), (t_wrong_quantity, 2), (t_rlaf_dp, 7), (t_coating_wg, 3), (t_coating_rh, 3),
    (t_suspension_hold, 2), (t_blister_leak, 4), (t_overprint, 2), (t_line_clearance_residue, 4),
    (t_lc_not_signed, 2), (t_cleaning_hold, 7), (t_visual_residue, 3), (t_not_qualified, 2),
    (t_rh_excursion, 7), (t_pw_conductivity, 7), (t_rm_temperature, 4), (t_bmr_page_missing, 2),
    (t_mixup, 0.6), (t_prefilled_ipc, 0.6),
]

# --------------------------------------------------------------------------
# Hand-written rows (the demo and the evaluation depend on these)
# --------------------------------------------------------------------------

PLANTED: list[dict] = [
    dict(
        _key="ps07_wear_2024", _mode="t_hardness_tooling", date_reported=date(2024, 5, 14), area="Compression", equipment="CMP-02", product="SF-P101",
        category="Process — in-process control result outside limit", classification="Major",
        description="At the 15:00 hourly IPC on CMP-02, mean hardness 5.7 kP with 4 of 10 tablets below the 6.0 kP lower limit. Weight within limits. Press stopped and tablets since the 14:00 check segregated.",
        root_cause_category="Equipment — tooling wear",
        root_cause="Upper punches U3 and U8 of set PS-07 had tip wear of 0.06–0.07 mm (limit 0.05 mm). SF-EN-002 version 3 required punch inspection only at product changeover, and PS-07 had run SF-P101 continuously for eleven weeks.",
        capa="CAPA-{capa}: replace punches U3 and U8; revise SF-EN-002 to require punch inspection every 250,000 compressions per punch and to trend tip wear (change control CC-2024-019, SF-EN-002 version 4 effective 2024-07-01).",
        _eff="Effective — no tooling-wear hardness failures on CMP-02 in the six-month review after SF-EN-002 version 4.",
    ),
    dict(
        _key="lc_superseded_2024", date_reported=date(2024, 11, 19), area="Packaging", equipment="BPL-01", product="SF-P118",
        category="Personnel — training or qualification", classification="Major",
        description=f"Line clearance on BPL-01 was performed by {emp('OP-108')} using the version 3 checklist; the version 4 check of the foil-roll changeover area was not done. QA found two loose strips of the previous batch at the foil station.",
        root_cause_category="Personnel — trained on superseded SOP revision",
        root_cause="SF-PR-001 version 4 became effective on 2024-11-01. The operator's training on version 4 had been assigned but not completed, and the shift supervisor did not check the training matrix before assigning the task.",
        capa="CAPA-{capa}: complete version 4 training for all packaging operators; supervisors to confirm training status for revised SOPs at shift allocation.",
        _eff="Effective — no packaging line clearance failures in the 90-day review.",
    ),
    dict(
        _key="hard_high_2025", _mode="t_hardness_high_lod", date_reported=date(2025, 3, 18), area="Compression", equipment="CMP-02", product="SF-P205",
        category="Process — in-process control result outside limit", classification="Major",
        description="Hardness above the 18.0 kP upper limit at the 10:00 IPC on CMP-02 (maximum 19.4 kP; 3 of 10 above). Disintegration 11 min, within limit.",
        root_cause_category="Process — granule property variation",
        root_cause="Dried granule LOD 1.96% was at the upper end of the 1.0–2.0% limit for SF-P205 after a shortened drying cycle; the moister granule compressed harder at the set force.",
        capa="CAPA-{capa}: add an LOD alert limit of 1.7% for SF-P205 in SF-PR-002 at which drying is extended; IPC to report LOD to the compression supervisor before start.",
        _eff="Effective — no hardness-high deviations for SF-P205 in the 90-day review.",
    ),
    dict(
        _key="drying_superseded_2025", date_reported=date(2025, 9, 24), area="Granulation", equipment="FBD-01", product="SF-P205",
        category="Personnel — training or qualification", classification="Major",
        description=f"{emp('OP-142')} ended drying of SF-P205 granules on the fixed 45-minute time from SF-PR-002 version 3. Version 4 (effective 2025-09-01) requires an LOD end-point. LOD at the next check was 2.3% against 1.0–2.0%; granules re-dried.",
        root_cause_category="Personnel — trained on superseded SOP revision",
        root_cause="The operator had not completed training on SF-PR-002 version 4. The training matrix showed the gap, but supervisors were not required to check it when allocating work.",
        capa="CAPA-{capa}: complete training; add to SF-QA-006 that supervisors check the training matrix for every SOP revised in the last 60 days when allocating tasks.",
        _eff="Not effective — a further case of work to a superseded SOP revision occurred in January 2026 ({ref:cleaning_superseded_2026}).",
    ),
    dict(
        _key="capping_probe_2025", _mode="t_capping", date_reported=date(2025, 10, 14), area="Compression", equipment="CMP-01", product="SF-P118",
        category="Process — in-process control result outside limit", classification="Major",
        description="Capping in 6 tablets during friability testing at the 11:00 IPC on CMP-01; friability 1.4% against NMT 1.0%.",
        root_cause_category="Equipment — calibration",
        root_cause="Granules were over-dried (LOD 0.9% against 1.5–3.0%). The FBD-01 inlet temperature probe read 5 °C low, so the dryer ran hotter than set. As-found calibration out of tolerance.",
        capa="CAPA-{capa}: recalibrate the probe; move FBD-01 probe calibration from six-monthly to quarterly in the calibration schedule.",
        _eff="Effective — probe within tolerance at the next two quarterly calibrations; no capping deviations.",
    ),
    dict(
        _key="cleaning_superseded_2026", date_reported=date(2026, 1, 8), area="Compression", equipment="CMP-01", product="SF-P242",
        category="Personnel — training or qualification", classification="Major",
        description=f"{emp('OP-131')} cleaned CMP-01 at product changeover to SF-EN-001 version 3; the version 4 step to dismantle and clean the feed frame was not done. QA found residue of the previous product in the feed frame.",
        root_cause_category="Personnel — trained on superseded SOP revision",
        root_cause="SF-EN-001 version 4 became effective on 2025-12-01; the operator's training was assigned but overdue. The supervisor check introduced by the earlier CAPA ({ref:drying_superseded_2025}) relied on a printed matrix that had not been refreshed.",
        capa="CAPA-{capa}: complete training; training system to block assignment of a task under a revised SOP until training is recorded; QA to review overdue SOP training weekly.",
        _eff="Not effective — recurred in June 2026 ({ref:lc_superseded_2026}); the system block was not yet implemented.",
    ),
    dict(
        _key="speed_change_2026", date_reported=date(2026, 4, 9), area="Compression", equipment="CMP-02", product="SF-P205",
        category="Process — in-process control result outside limit", classification="Major",
        description="At the 16:00 IPC on CMP-02, hardness of 5 of 10 tablets was below the 12.0 kP lower limit (mean 11.6 kP). At 15:20 the operator had raised the turret speed from 32 to 40 rpm to make up time after a stoppage; no IPC check was made after the change.",
        root_cause_category="Method — SOP inadequate",
        root_cause="SF-PR-003 version 4 let operators change turret speed anywhere in the press range without approval or a post-change check. The higher speed shortened dwell time under the compression rollers and lowered hardness.",
        capa="CAPA-{capa}: revise SF-PR-003 so that a turret speed change of more than 10% from the BMR set speed needs shift supervisor approval recorded in the BMR and an immediate IPC check of weight, hardness and thickness (change control CC-2026-044); train all compression operators.",
        _eff="Pending — effectiveness check due 2026-12-15, 90 days after SF-PR-003 version 5 became effective on 2026-09-15.",
    ),
    dict(
        _key="lc_superseded_2026", date_reported=date(2026, 6, 23), area="Packaging", equipment="BPL-01", product="SF-P101",
        category="Personnel — training or qualification", classification="Major",
        description=f"{emp('OP-156')} performed line clearance on BPL-01 to SF-PR-001 version 4. Version 5 (effective 2026-06-01) added a check of the reject bin and the coding head; a carton of the previous batch was found in the reject bin by QA.",
        root_cause_category="Personnel — trained on superseded SOP revision",
        root_cause="Training on SF-PR-001 version 5 was overdue for the operator. The task-assignment block proposed under the January 2026 CAPA ({ref:cleaning_superseded_2026}) was still awaiting the training-system change.",
        capa="CAPA-{capa}: complete training; QA to publish a weekly overdue-training list to supervisors until the training-system block is live; escalate the system change through change control.",
        _eff="Pending — effectiveness check due 2026-12-31 after the training-system block goes live.",
    ),
    dict(
        _key="ps07_wear_ok_2026", date_reported=date(2026, 8, 5), area="Compression", equipment="CMP-02", product="SF-P101",
        category="Process — in-process control result outside alert limit", classification="Minor",
        description="Hardness at the 09:00 check on CMP-02 was 6.4 kP mean, inside the 6.0–10.0 kP limit but below the 6.5 kP alert level. Two following checks were 6.8 and 7.1 kP after the operator increased main compression force within the BMR range.",
        root_cause_category="Process — normal variation",
        root_cause="Granule LOD 1.15%, low in range; hardness recovered with a force adjustment within the validated range. PS-07 wear at the last inspection was within limit.",
        capa=no_capa("adjustment recorded; event added to the CMP-02 hardness trend for review with tooling inspections"),
    ),
]


# --------------------------------------------------------------------------
# Assembly
# --------------------------------------------------------------------------

def _random_dates(rng: random.Random, n: int) -> list[date]:
    span = (END - START).days
    return sorted(START + timedelta(days=rng.randint(0, span)) for _ in range(n))


def build_deviations(rng: random.Random) -> list[dict]:
    n_random = N_DEVIATIONS - len(PLANTED)
    weights = [w for _, w in TEMPLATES]
    rows: list[dict] = []
    for d in _random_dates(rng, n_random):
        while True:
            fn = rng.choices([t for t, _ in TEMPLATES], weights=weights)[0]
            row = fn(rng, d)
            row["_mode"] = fn.__name__
            months = row.pop("_months", None)
            if months is None or d.month in months:
                break
        row["date_reported"] = d
        rows.append(row)
    rows.extend({k: v for k, v in p.items()} for p in PLANTED)
    rows.sort(key=lambda r: (r["date_reported"], r.get("_key", "")))

    # Deviation and CAPA numbers run per year with gaps (the register is an
    # extract for the tablet block; other numbers belong to other areas).
    dev_seq: dict[int, int] = {}
    capa_seq: dict[int, int] = {}
    keys: dict[str, str] = {}
    for r in rows:
        y = r["date_reported"].year
        dev_seq[y] = dev_seq.get(y, 0) + rng.randint(1, 3)
        r["deviation_id"] = f"DEV-{y}-{dev_seq[y]:04d}"
        if "{capa}" in r["capa"]:
            capa_seq[y] = capa_seq.get(y, 0) + rng.randint(1, 2)
            r["capa"] = r["capa"].replace("{capa}", f"{y}-{capa_seq[y]:04d}")
        r["batch"] = batch_for(r["date_reported"], rng)
        if "_key" in r:
            keys[r["_key"]] = r["deviation_id"]

    for r in rows:
        d = r["date_reported"]
        if r["capa"].startswith("None"):
            eff = "Not applicable — no CAPA raised."
        elif "_key" in r:
            eff = r["_eff"]
        elif (AS_OF - d).days < 100:
            eff = f"Pending — effectiveness check due {(d + timedelta(days=90)).isoformat()}."
        else:
            eff = r["_eff"]
        for k, v in keys.items():
            eff = eff.replace(f"{{ref:{k}}}", v)
            r["root_cause"] = r["root_cause"].replace(f"{{ref:{k}}}", v)
        r["effectiveness_result"] = eff

    # An "Effective" verdict cannot stand if the same equipment had the same failure
    # mode (same template, or a planted row tagged with it) within the 90-day review.
    for i, r in enumerate(rows):
        if not r["effectiveness_result"].startswith("Effective") or r["equipment"] == "—":
            continue
        d = r["date_reported"]
        for later in rows[i + 1:]:
            if (later["date_reported"] - d).days > 90:
                break
            if later["equipment"] == r["equipment"] and later.get("_mode") == r.get("_mode"):
                r["effectiveness_result"] = (
                    f"Not effective — recurrence on {r['equipment']} within the 90-day review ({later['deviation_id']}); CAPA reopened."
                )
                break

    for r in rows:
        r["product"] = f"{r['product']} {PRODUCTS[r['product']]['name']}"
        r["date_reported"] = r["date_reported"].isoformat()
    return rows


DEVIATION_FIELDS = (
    "deviation_id", "date_reported", "area", "equipment", "batch", "product", "category", "classification",
    "description", "root_cause_category", "root_cause", "capa", "effectiveness_result",
)


def build_equipment_log(rng: random.Random, deviations: list[dict]) -> list[dict]:
    events: list[tuple[date, str, str, str, str, str]] = []

    def every(start: date, days: int, jitter: int = 4):
        d = start
        while d <= END + timedelta(days=10):
            yield d
            d = d + timedelta(days=days + rng.randint(-jitter, jitter))

    for eid, name, area, kind, freq in EQUIPMENT:
        if kind == "Instrument":
            period = 30 if "monthly" in freq.split(";")[0] else 91
            # recalibrate 1–5 days before the due date, never after it
            for d in every(date(2024, 1, 2) + timedelta(days=rng.randint(0, 20)), period - 3, 2):
                due = d + timedelta(days=period)
                events.append((d, eid, "Calibration", f"Calibrated against certified references; as found and as left within tolerance. Next due {due.isoformat()}.", "EN-35", ""))
        elif kind in ("Process equipment", "Utility", "Facility"):
            for d in every(date(2024, 1, 5) + timedelta(days=rng.randint(0, 30)), 91, 6):
                events.append((d, eid, "Preventive maintenance", "Quarterly PM completed per checklist; no abnormality found.", "EN-31", ""))

    # Tooling inspections. PS-07 is written by hand to match the demo story.
    ps07 = [(date(2024, 7, 10), 252_000), (date(2024, 11, 6), 502_000), (date(2025, 3, 5), 752_000),
            (date(2025, 6, 25), 1_002_000), (date(2025, 10, 15), 1_252_000), (date(2026, 3, 4), 1_502_000)]
    for d, n in ps07:
        events.append((d, "PS-07", "Tooling inspection",
                       f"Inspection at {n:,} compressions per punch: maximum tip wear {rng.choice([0.01, 0.015, 0.02])} mm (limit 0.05 mm); no chipping; set accepted. Next inspection due at {n + 250_000:,}.",
                       "EN-31", ""))
    events.append((date(2026, 10, 29), "PS-07", "Tooling inspection",
                   "Inspection at 1,752,000 compressions per punch: upper punches U4, U11 and U19 show tip edge wear of 0.03 mm (limit 0.05 mm); all other punches 0.02 mm or less; no chipping. Set accepted — monitor U4, U11, U19 at next inspection. Next inspection due at 2,002,000.",
                   "EN-31", ""))
    for ps in ("PS-04", "PS-09", "PS-11"):
        n = 2_000
        for d in every(date(2024, 2, 1) + timedelta(days=rng.randint(0, 40)), 120, 15):
            n += 250_000
            events.append((d, ps, "Tooling inspection",
                           f"Inspection at {n:,} compressions per punch: maximum tip wear {rng.choice([0.01, 0.015, 0.02, 0.025, 0.03])} mm (limit 0.05 mm); set accepted. Next inspection due at {n + 250_000:,}.",
                           "EN-31", ""))

    # Breakdowns and out-of-tolerance findings that deviations refer to.
    for r in deviations:
        eq = r["equipment"]
        if eq in ("—", "") or not any(eq == e[0] for e in EQUIPMENT):
            continue
        d = date.fromisoformat(r["date_reported"])
        if r["root_cause_category"] == "Equipment — malfunction or breakdown":
            events.append((d, eq, "Breakdown", f"Breakdown attended: {r['root_cause']}", "EN-31", r["deviation_id"]))
        elif r["root_cause_category"] == "Equipment — calibration":
            target = "FBD-01" if "FBD-01" in r["root_cause"] else eq
            events.append((d, target, "Calibration — out of tolerance as found",
                           f"As-found out of tolerance; adjusted and recalibrated. {r['root_cause']}", "EN-35", r["deviation_id"]))
        elif r["root_cause_category"] == "Equipment — tooling wear":
            ps = next((e for e in ("PS-04", "PS-07", "PS-09", "PS-11") if e in r["root_cause"]), None)
            if ps:
                events.append((d, ps, "Tooling inspection — unscheduled", f"Post-deviation inspection: {r['root_cause']}", "EN-31", r["deviation_id"]))

    # Demo story events around batch SF-24117 (compression on 2026-11-26).
    events += [
        (date(2026, 11, 2), "CMP-02", "Preventive maintenance", "Quarterly PM completed: force-feeder paddles, compression roller bearings and turret speed encoder checked; no abnormality found.", "EN-31", ""),
        (date(2026, 11, 26), "CMP-02", "Breakdown", "Force-feeder jam from granule bridging in the hopper, 12:25–13:05. Hopper cleared and feeder restarted; no parts replaced.", "EN-31", "BMR SF-24117 step 6.4"),
    ]
    # The hand-written CMP-02 PM of 2026-11-02 replaces the routine one generated near it.
    events = [e for e in events if not (e[1] == "CMP-02" and e[2] == "Preventive maintenance"
                                        and date(2026, 10, 1) <= e[0] <= date(2026, 11, 30) and e[0] != date(2026, 11, 2))]
    events = [e for e in events if e[0] <= AS_OF]
    events.sort(key=lambda e: (e[0], e[1], e[2]))
    return [
        dict(log_id=f"EL-{i:05d}", date=d.isoformat(), equipment_id=eq, event_type=et, details=det, performed_by=by, reference=ref)
        for i, (d, eq, et, det, by, ref) in enumerate(events, start=1)
    ]


def build_training(rng: random.Random, deviations: list[dict]) -> list[dict]:
    by_key = {p["_key"]: p for p in PLANTED}
    dev_id = {}
    for r in deviations:
        for k, p in by_key.items():
            if r["date_reported"] == p["date_reported"].isoformat() and r["description"] == p["description"]:
                dev_id[k] = r["deviation_id"]
    # (employee, sop, version) -> (trained_on, remarks) for the planted gaps
    late = {
        ("OP-108", "SF-PR-001", 4): (date(2024, 11, 22), f"Completed after deviation {dev_id['lc_superseded_2024']}."),
        ("OP-142", "SF-PR-002", 4): (date(2025, 9, 26), f"Completed after deviation {dev_id['drying_superseded_2025']}."),
        ("OP-131", "SF-EN-001", 4): (date(2026, 1, 9), f"Completed after deviation {dev_id['cleaning_superseded_2026']}."),
        ("OP-156", "SF-PR-001", 5): (date(2026, 6, 25), f"Completed after deviation {dev_id['lc_superseded_2026']}."),
    }
    rows: list[dict] = []
    for eid, name, role, joined, sops in EMPLOYEES:
        for sop in sops:
            versions = SOP_VERSIONS[sop]
            # induction training on the version current at joining, then each later revision
            current = [v for v in versions if v[1] <= joined]
            todo = ([current[-1]] if current else []) + [v for v in versions if v[1] > joined]
            for ver, eff in todo:
                induction = eff <= joined
                assigned = joined if induction else eff - timedelta(days=rng.randint(10, 25))
                due = (joined + timedelta(days=14)) if induction else eff
                if (eid, sop, ver) in late:
                    trained, remarks = late[(eid, sop, ver)]
                    status = "Completed (late)"
                elif (eid, sop, ver) == ("OP-117", "SF-PR-003", 5):
                    trained, remarks, status = None, "Assigned 2026-09-10; not completed. Reminder sent 2026-10-20.", "Overdue"
                    assigned, due = date(2026, 9, 10), date(2026, 10, 15)
                else:
                    trained = assigned + timedelta(days=rng.randint(1, max(1, (due - assigned).days - 1)))
                    remarks, status = "", "Completed"
                method = "Induction — classroom and on-the-job" if induction else rng.choice(
                    ["Classroom with assessment", "Read and understand", "Classroom with practical demonstration"])
                assessment = "" if trained is None else (
                    f"Passed ({rng.randint(80, 100)}%)" if "assessment" in method or "Induction" in method or "practical" in method else "Acknowledged")
                rows.append(dict(
                    employee_id=eid, name=name, role=role, sop_id=sop, sop_version=str(ver),
                    assigned_on=assigned.isoformat(), due_by=due.isoformat(),
                    trained_on=trained.isoformat() if trained else "", method=method, assessment=assessment,
                    status=status, remarks=remarks,
                ))
    rows.sort(key=lambda r: (r["employee_id"], r["sop_id"], int(r["sop_version"])))
    for i, r in enumerate(rows, start=1):
        r["record_id"] = f"TR-{i:04d}"
    return rows


TRAINING_FIELDS = ("record_id", "employee_id", "name", "role", "sop_id", "sop_version", "assigned_on", "due_by",
                   "trained_on", "method", "assessment", "status", "remarks")
EQUIPMENT_FIELDS = ("equipment_id", "name", "area", "type", "calibration_or_maintenance")
LOG_FIELDS = ("log_id", "date", "equipment_id", "event_type", "details", "performed_by", "reference")


def _csv(rows: list[dict], fields: tuple[str, ...]) -> str:
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(fields), lineterminator="\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def generate() -> dict[str, str]:
    rng = random.Random(SEED)
    devs = build_deviations(rng)
    return {
        "past_deviations.csv": _csv(devs, DEVIATION_FIELDS),
        "equipment.csv": _csv([dict(zip(EQUIPMENT_FIELDS, e)) for e in EQUIPMENT], EQUIPMENT_FIELDS),
        "equipment_log.csv": _csv(build_equipment_log(rng, devs), LOG_FIELDS),
        "training_records.csv": _csv(build_training(rng, devs), TRAINING_FIELDS),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="fail if committed files differ from a fresh generation")
    args = ap.parse_args()
    files = generate()
    if args.check:
        stale = [n for n, text in files.items() if not (OUT / n).exists() or (OUT / n).read_text(encoding="utf-8") != text]
        if stale:
            print("Out of date with the generator: " + ", ".join(stale), file=sys.stderr)
            return 1
        print("Synthetic records match the generator.")
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    for n, text in files.items():
        (OUT / n).write_text(text, encoding="utf-8")
        print(f"wrote {OUT / n}  ({text.count(chr(10)) - 1} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
