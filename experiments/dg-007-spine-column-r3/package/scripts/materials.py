"""dg-007 materials and shop capability (topic owner: materials worker).

Regenerates package/data/materials.json deterministically:
    python experiments/dg-007-spine-column-r3/package/scripts/materials.py

Every input number below carries a source id (see SOURCES) and a tag:
  primary        read in full (repo records only this round: decisions/0021, 0022, 0024, data/design_rules/rules.yaml,
                 Joe's review section 4)
  fetch-summary  read through the summarising WebFetch tool (curl was refused by the proxy for every maker host tried)
  carried        taken from round 2's package/sources (themselves fetch-summary), not re-read this round
  derived        arithmetic on tagged inputs, done here
  [design]       a choice, stated with its reason
  unsourced      recalled, not checked
Units: MPa, mm, N, kN as the key names say.
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "data", "materials.json")

KGF = 9.80665  # N per kgf, exact by definition
PSI = 0.00689476  # MPa per psi, exact to 6 digits

# ----------------------------------------------------------------------------------------------------------------------
# Sources. "how" is how the text was read.
SOURCES = {
    "DG3": {"what": "DuPont, Delrin acetal resin Design Guide, Module III (undated); Table 2 p.6 (compressive), p.7 (500AF), "
                    "Table 9 p.37 (friction); creep curves Figs 11-14 pp.22-23 are graphical only",
            "url": "https://www-eng.lbl.gov/~shuman/NEXT/CURRENT_DESIGN/TP/MATERIALS/delrin_props.pdf",
            "how": "fetch-summary (curl refused: host not allowed); first 100000 of 120000 characters read by the tool"},
    "MC-POMC": {"what": "Mitsubishi Chemical Advanced Materials, Acetron GP FG / Ertacetal C FG POM-C product datasheet, "
                        "issued 28/09/2026",
                "url": "https://www.mcam.com/mam/61336/GEP-Ertacetal™ C FG POM-C_en_US.pdf",
                "how": "fetch-summary (curl refused)"},
    "MC-ETX": {"what": "Mitsubishi Chemical Advanced Materials, Ertalyte TX FG PET-P product datasheet, issued 28/09/2026",
               "url": "https://www.mcam.com/mam/54379/GEP-Ertalyte™ TX FG PET-P_en_US.pdf",
               "how": "fetch-summary (curl refused)"},
    "MC-PEEK": {"what": "Mitsubishi Chemical Advanced Materials, Ketron Sterra HPV PEEK (bearing grade) datasheet, "
                        "issued 20/10/2026",
                "url": "https://www.mcam.com/mam/54314/AEP-Ketron™ Sterra™ HPV PEEK_en_US.pdf",
                "how": "fetch-summary"},
    "MC-UHMW": {"what": "Mitsubishi Chemical Advanced Materials, TIVAR 1000 colors UHMW-PE datasheet, issued 04/12/2024",
                "url": "https://mcam.com/mam/51243/Bronymec-PE-TIVAR® 1000 UHMW-PE colors_en_US.pdf",
                "how": "fetch-summary"},
    "BASF-H4320": {"what": "BASF, Ultraform H4320 AT R01 (POM copolymer, high viscosity) product information 09/2026",
                   "url": "https://download.basf.com/p1/8a8082587fd4b608017fd65db3bb5ac0/en/ULTRAFORM%25C2%25AE_H4320_AT_R01",
                   "how": "fetch-summary"},
    "IGUS-J": {"what": "igus, iglidur J material data page (diagram 02 caption, friction table)",
               "url": "https://www.igus.eu/info/plain-bearings-iglidur-j-material-data",
               "how": "fetch-summary"},
    "GGB-DU": {"what": "GGB, DU data sheet, metal-polymer plain bearings, revision 003, December 2022",
               "url": "https://ggbearings.com/sites/default/files/2024-12/GGB-DU-Metal-Polymer-Anti-Friction-Plain-Bearings-Datasheet.pdf",
               "how": "fetch-summary"},
    "ASM-6061": {"what": "Aerospace Specification Metals, Aluminum 6061-T6 / 6061-T651 sheet (values 'AA; Typical', "
                         "page says Aluminum Association data are not for design)",
                 "url": "https://www.aerospacemetals.com/wp-content/uploads/2023/06/Aluminum-6061-T6-6061-T651.pdf",
                 "how": "fetch-summary"},
    "NIST-LIU": {"what": "Liu, Mechanics and Mechanisms of Fracture (ASM 2005), Appendix 7, Table A7.1 (7075-T651, credit "
                         "Scarich and Pretz 1985) and Table A7.3 (6061-T6, credit Childree 1998)",
                 "url": "https://materialsdata.nist.gov/bitstream/handle/11115/177/Mecnanical%20Properties%20Data.pdf?sequence=3",
                 "how": "fetch-summary"},
    "LANGMAN": {"what": "Langman Ropes, stainless steel wire rope 7x19, AISI 316, 1570 N/mm2 (breaking force in kg)",
                "url": "https://www.langmanropes.com/product/stainless-steel-wire-rope-7x19/",
                "how": "fetch-summary"},
    "XIAN2024": {"what": "Xian G, Qi X, Guo R, Tian J, Xiao H, Li C. Friction behaviors and wear mechanisms of carbon fiber "
                         "reinforced composites for bridge cable. Polymers 16 (2024). CFRP vs Q235 steel ball, not self-mated",
                 "url": "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11644159/",
                 "how": "fetch-summary"},
    "R2-MAT": {"what": "round 2 experiments/dg-006-spine-column-r2/package/sources/materials.md (Gallagher U1, S3i W2, "
                       "galvanised W1, PETG P1/P6); itself fetch-summary",
               "url": "experiments/dg-006-spine-column-r2/package/sources/materials.md",
               "how": "carried"},
    "R2-TGT": {"what": "round 2 package/data/targets.json blocks cable, r2.sourced", "url":
               "experiments/dg-006-spine-column-r2/package/data/targets.json", "how": "carried"},
    "ADR0021": {"what": "decisions/0021-process-plan.md", "url": "decisions/0021-process-plan.md", "how": "primary (repo record)"},
    "ADR0022": {"what": "decisions/0022-dmc2-qualification-protocol.md", "url": "decisions/0022-dmc2-qualification-protocol.md",
                "how": "primary (repo record)"},
    "ADR0024": {"what": "decisions/0024-provisional-design-rules.md and data/design_rules/rules.yaml",
                "url": "decisions/0024-provisional-design-rules.md", "how": "primary (repo record)"},
    "JOE-R1-S4": {"what": "joe-review-of-round-1.md section 4 (Joe's shop), round2 folder of the project files",
                  "url": "project files: spine-design/round2/joe-review-of-round-1.md, section 4", "how": "primary (read in full)"},
    "RECALL": {"what": "recalled from general engineering knowledge, not checked this round", "url": None, "how": "unsourced"},
}


def P(value, unit, conditions, source, tag):
    return {"value": value, "unit": unit, "conditions": conditions, "source": source, "tag": tag}


def r4(x):
    if x is None or isinstance(x, (bool, str)):
        return x
    if x == 0:
        return 0.0
    return float(f"{x:.4g}")


# ----------------------------------------------------------------------------------------------------------------------
# Load case for the pivot cup (from the lead's brief; round 2 leadcheck).
P_STAND_MPA = 9.6   # mean projected pressure standing, years
P_PEAK_MPA = 14.0   # peak
SPRING_ALLOW = {"36pct": 0.36, "58pct": 0.58}  # squeeze rise with posterior springs (lead's brief)
R_SPHERE_MM = 12.0

# POM creep knockdown from the only numeric creep modulus reached (BASF Ultraform H4320, POM-C, ISO 899-1, strain <= 0.5 %).
E_CREEP_1H = 1800.0
E_CREEP_1000H = 1300.0
E_TENSILE_H4320 = 2400.0
# [design] extrapolate to 10^4 h with a power law E(t) = E_1h * t^-n through the two published points (log-linear in time is
# the usual creep-modulus form; one decade beyond the data).
N_CREEP = math.log(E_CREEP_1H / E_CREEP_1000H) / math.log(1000.0)
E_CREEP_1E4H = E_CREEP_1000H * (10.0 ** (-N_CREEP))
K_POM = E_CREEP_1E4H / E_TENSILE_H4320  # fraction of short-term stiffness left at 10^4 h

CRITERIA = {
    "long_term": "[design] long-term allowable = the constant stress that gives 1 % total compressive strain at 10^4 h, 23 C. "
                 "Same criterion round 2 used for PETG (C17), chosen for consistency and fixed before any ratio here was "
                 "computed. Basis order: (a) the material's own creep modulus; (b) a maker's published maximum static or "
                 "recommended surface pressure; (c) the material's short-term compressive stress at 1 % strain (ISO 604) "
                 "times the POM creep knockdown K_POM (borrowed: conservative for PET-P and PEEK, which creep less than POM "
                 "[unsourced], unconservative for UHMW-PE, which creeps more [unsourced]).",
    "short_term": "[design] short-term allowable = compressive strength (ASTM D695, or stress at 10 % deflection) / 1.5, the "
                  "G5 rule for prints applied to the cup.",
    "passes": "passes = ratio_at_9_6 <= 1 and ratio_at_14_0 <= 1. The spring-allowance ratios are reported with their own "
              "flags and are not in 'passes'.",
    "pressure_note": "9.6 and 14.0 MPa are mean projected pressures (load / projected area). The peak contact pressure in a "
                     "conforming ball-in-cup is higher than the mean by a factor that depends on clearance; it is not "
                     "sourced here (gap G-peak).",
}


def mats():
    m = {}
    m["pom_c"] = {"name": "POM-C acetal copolymer (Ertacetal C / Acetron GP, milled from rod or plate)", "props": {
        "compressive_stress_1pct_mpa": P(23, "MPa", "ISO 604, cylinder 8x16 mm, 1 mm/min, 23 C", "MC-POMC", "fetch-summary"),
        "compressive_stress_2pct_mpa": P(40, "MPa", "ISO 604", "MC-POMC", "fetch-summary"),
        "compressive_stress_5pct_mpa": P(72, "MPa", "ISO 604", "MC-POMC", "fetch-summary"),
        "compressive_strength_mpa": P(r4(13500 * PSI), "MPa", "ASTM D695, 13,500 psi", "MC-POMC", "fetch-summary"),
        "tensile_strength_mpa": P(66, "MPa", "ISO 527 (yield or break)", "MC-POMC", "fetch-summary"),
        "tensile_modulus_mpa": P(3000, "MPa", "ISO 527, 1 mm/min", "MC-POMC", "fetch-summary"),
        "pv_limit_mpa_m_s": P([0.16, 0.1], "MPa m/s", "cylindrical sleeve bearing at 0.1 / 1 m/s, dry", "MC-POMC", "fetch-summary"),
        "pv_limit_qtm_psi_fpm": P(2700, "psi ft/min", "QTM 55007 at 100 fpm, safety factor 4", "MC-POMC", "fetch-summary"),
        "wear_rate_um_per_km": P(45, "um/km", "ISO 7148-2 pin-on-disk, 3 MPa, 0.33 m/s, steel Ra 0.7-0.9, dry", "MC-POMC", "fetch-summary"),
        "wear_factor_qtm": P(200, "1e-10 in3 min/(ft lbf h)", "QTM 55010 journal, 118 fpm, 42 psi, steel shaft", "MC-POMC", "fetch-summary"),
        "mu_dynamic_steel": P([0.3, 0.45], "-", "ISO 7148-2 vs steel; QTM 55007 thrust washer 0.25", "MC-POMC", "fetch-summary"),
        "water_absorption_sat_pct": P(0.80, "%", "saturation in water, 23 C", "MC-POMC", "fetch-summary"),
        "service_temp_c": P(100, "C", "20 000 h in air", "MC-POMC", "fetch-summary"),
        "tensile_creep_modulus_1h_mpa": P(E_CREEP_1H, "MPa", "BASF Ultraform H4320 (POM-C), ISO 899-1, 23 C", "BASF-H4320", "fetch-summary"),
        "tensile_creep_modulus_1000h_mpa": P(E_CREEP_1000H, "MPa", "ISO 899-1, strain <= 0.5 %, 23 C", "BASF-H4320", "fetch-summary"),
        "tensile_creep_modulus_1e4h_mpa": P(r4(E_CREEP_1E4H), "MPa", "power-law extrapolation one decade past 1000 h", "derived", "derived"),
        "cte_per_k": P(120e-6, "1/K", "ISO 11359, 23-55 C (H4320)", "BASF-H4320", "fetch-summary"),
        "loss_factor": P(None, "-", "not found; recalled 0.01-0.03 at 23 C, 1 Hz", "RECALL", "unsourced"),
    }}
    m["pom_h"] = {"name": "POM-H acetal homopolymer (Delrin 100/150/500)", "props": {
        "compressive_stress_1pct_mpa": P(36, "MPa", "ASTM D695 1 % deflection, 1.3 mm/min, 23 C (Delrin 100 and 500); D695 is "
                                        "not comparable with ISO 604 nominal strain (POM-C ISO 604 gives 23)", "DG3", "fetch-summary"),
        "compressive_stress_10pct_mpa": P(124, "MPa", "ASTM D695 10 % deflection (Delrin 100, 500)", "DG3", "fetch-summary"),
        "tensile_yield_mpa": P([68, 70], "MPa", "Delrin 500P / 100P, ASTM D638", "DG3", "fetch-summary"),
        "tensile_modulus_mpa": P([2900, 3250], "MPa", "Delrin 100P / 500P", "DG3", "fetch-summary"),
        "mu_static_dynamic_steel": P([0.20, 0.35], "-", "thrust washer, dry, 23 C, 2.1 MPa, 3 m/min", "DG3", "fetch-summary"),
        "mu_static_dynamic_self": P([0.30, 0.40], "-", "Delrin 500 on Delrin 500, same test", "DG3", "fetch-summary"),
        "water_absorption_sat_pct": P(0.90, "%", "equilibrium immersion; 0.22 % at 50 % RH", "DG3", "fetch-summary"),
        "moisture_stiffness_note": P(5, "% stiffness change 0 to 100 % RH", "Fig. 7 note", "DG3", "fetch-summary"),
        "creep_curves": P(None, "-", "isochronous total strain vs stress, 1 h to 10^5 h at 23/45/85/100 C exist as Figs 11-14 "
                          "but are graphical; the tool could not read values", "DG3", "fetch-summary"),
        "pv_limit": P(None, "-", "not in the part of the guide read", "DG3", "unsourced"),
    }}
    m["pom_af"] = {"name": "PTFE-filled acetal homopolymer (Delrin 500AF)", "props": {
        "compressive_stress_1pct_mpa": P(31, "MPa", "ASTM D695 1 % deflection", "DG3", "fetch-summary"),
        "mu_static_dynamic_steel": P([0.08, 0.14], "-", "thrust washer, dry, 2.1 MPa, 3 m/min (Delrin AF)", "DG3", "fetch-summary"),
        "compressive_strength_mpa": P(None, "MPa", "not reached", "RECALL", "unsourced"),
    }}
    m["pet_p_tx"] = {"name": "PET-P with solid lubricant (Ertalyte TX)", "props": {
        "compressive_stress_1pct_mpa": P(31, "MPa", "ISO 604", "MC-ETX", "fetch-summary"),
        "compressive_stress_2pct_mpa": P(60, "MPa", "ISO 604", "MC-ETX", "fetch-summary"),
        "compressive_stress_5pct_mpa": P(102, "MPa", "ISO 604", "MC-ETX", "fetch-summary"),
        "compressive_strength_mpa": P(r4(15250 * PSI), "MPa", "ASTM D695, 15,250 psi", "MC-ETX", "fetch-summary"),
        "tensile_strength_mpa": P(76, "MPa", "ISO 527", "MC-ETX", "fetch-summary"),
        "tensile_modulus_mpa": P(3300, "MPa", "ISO 527", "MC-ETX", "fetch-summary"),
        "pv_limit_mpa_m_s": P([0.26, 0.16], "MPa m/s", "sleeve bearing at 0.1 / 1 m/s", "MC-ETX", "fetch-summary"),
        "pv_limit_qtm_psi_fpm": P(6000, "psi ft/min", "QTM 55007, 100 fpm, SF 4", "MC-ETX", "fetch-summary"),
        "wear_rate_um_per_km": P(2, "um/km", "ISO 7148-2, 3 MPa, 0.33 m/s, steel", "MC-ETX", "fetch-summary"),
        "wear_factor_qtm": P(35, "1e-10 in3 min/(ft lbf h)", "QTM 55010", "MC-ETX", "fetch-summary"),
        "mu_dynamic_steel": P([0.15, 0.22], "-", "ISO 7148-2; QTM 55007 0.19", "MC-ETX", "fetch-summary"),
        "water_absorption_sat_pct": P(0.47, "%", "saturation 23 C", "MC-ETX", "fetch-summary"),
        "service_temp_c": P(100, "C", "20 000 h in air", "MC-ETX", "fetch-summary"),
    }}
    m["peek_bearing"] = {"name": "bearing-grade PEEK (Ketron Sterra HPV)", "props": {
        "compressive_stress_1pct_mpa": P(46, "MPa", "ISO 604", "MC-PEEK", "fetch-summary"),
        "compressive_stress_2pct_mpa": P(80, "MPa", "ISO 604", "MC-PEEK", "fetch-summary"),
        "compressive_stress_5pct_mpa": P(120, "MPa", "ISO 604", "MC-PEEK", "fetch-summary"),
        "compressive_strength_mpa": P(r4(20000 * PSI), "MPa", "ASTM D695, 20,000 psi", "MC-PEEK", "fetch-summary"),
        "tensile_modulus_mpa": P(5900, "MPa", "ISO 527", "MC-PEEK", "fetch-summary"),
        "pv_limit_mpa_m_s": P([0.66, 0.42], "MPa m/s", "sleeve bearing at 0.1 / 1 m/s", "MC-PEEK", "fetch-summary"),
        "wear_rate_um_per_km": P(2, "um/km", "ISO 7148-2, 3 MPa, 0.33 m/s, steel", "MC-PEEK", "fetch-summary"),
        "mu_dynamic_steel": P([0.15, 0.25], "-", "ISO 7148-2; QTM 55007 0.21", "MC-PEEK", "fetch-summary"),
        "water_absorption_sat_pct": P(0.35, "%", "saturation 23 C", "MC-PEEK", "fetch-summary"),
        "service_temp_c": P(250, "C", "20 000 h in air", "MC-PEEK", "fetch-summary"),
    }}
    m["uhmw_pe"] = {"name": "UHMW-PE (TIVAR 1000)", "props": {
        "compressive_stress_1pct_mpa": P(6.5, "MPa", "ISO 604", "MC-UHMW", "fetch-summary"),
        "compressive_stress_2pct_mpa": P(10.5, "MPa", "ISO 604", "MC-UHMW", "fetch-summary"),
        "compressive_stress_5pct_mpa": P(17, "MPa", "ISO 604", "MC-UHMW", "fetch-summary"),
        "compressive_strength_mpa": P(r4(3000 * PSI), "MPa", "ASTM D695, 3000 psi", "MC-UHMW", "fetch-summary"),
        "tensile_modulus_mpa": P(750, "MPa", "ISO 527", "MC-UHMW", "fetch-summary"),
        "pv_limit_mpa_m_s": P([0.08, 0.05], "MPa m/s", "sleeve bearing at 0.1 / 1 m/s", "MC-UHMW", "fetch-summary"),
        "wear_rate_um_per_km": P(8, "um/km", "ISO 7148-2, 3 MPa, 0.33 m/s, steel", "MC-UHMW", "fetch-summary"),
        "mu_dynamic_steel": P([0.15, 0.30], "-", "ISO 7148-2; QTM 55007 0.12", "MC-UHMW", "fetch-summary"),
        "service_temp_c": P(80, "C", "20 000 h in air", "MC-UHMW", "fetch-summary"),
    }}
    m["iglidur_j"] = {"name": "igus iglidur J (bar stock availability not confirmed)", "props": {
        "max_recommended_surface_pressure_mpa": P(35, "MPa", "at +20 C; about 20 MPa at +90 C (diagram 02 caption)", "IGUS-J", "fetch-summary"),
        "mu_dry": P([0.06, 0.18], "-", "dry; greased 0.09", "IGUS-J", "fetch-summary"),
        "speed_oscillating_m_s": P(1.1, "m/s", "permanent", "IGUS-J", "fetch-summary"),
        "aluminium_shaft_note": P(None, "-", "wear tested on hard-anodised aluminium (diagram 06) at 1 MPa, 0.3 m/s; values only "
                                  "in a bar chart", "IGUS-J", "fetch-summary"),
    }}
    m["iglidur_g"] = {"name": "igus iglidur G", "props": {
        "max_recommended_surface_pressure_mpa": P(80, "MPa", "at +20 C, recalled", "RECALL", "unsourced")}}
    m["iglidur_z"] = {"name": "igus iglidur Z", "props": {
        "max_recommended_surface_pressure_mpa": P(150, "MPa", "at +20 C, recalled", "RECALL", "unsourced")}}
    m["du_liner"] = {"name": "GGB DU (steel back, porous bronze, PTFE + fillers)", "props": {
        "max_load_static_mpa": P(250, "N/mm2", "static", "GGB-DU", "fetch-summary"),
        "max_load_dynamic_mpa": P(140, "N/mm2", "dynamic", "GGB-DU", "fetch-summary"),
        "pu_limit_dry": P(1.8, "N/mm2 m/s", "dry (tool reports the unit as garbled)", "GGB-DU", "fetch-summary"),
        "mu_dry": P([0.02, 0.25], "-", "depending on conditions", "GGB-DU", "fetch-summary"),
        "counterface_hardness_hb_min": P(200, "HB", "shaft surface hardness > 200 HB; Ra 0.3-0.5 um dry", "GGB-DU", "fetch-summary"),
        "forms": P(None, "-", "bushes, flanged bushes, thrust washers, sliding plates; no spherical form listed", "GGB-DU", "fetch-summary"),
    }}
    m["nylon_66"] = {"name": "nylon 6/6 and MoS2-filled nylon (Nylatron GS class)", "props": {
        "note": P(None, "-", "not reached this round; water uptake up to about 8 % (recalled) makes it a poor choice for a "
                  "dimension-critical seat", "RECALL", "unsourced")}}
    # Metals --------------------------------------------------------------------------------------------------------
    m["al_6061_t6"] = {"name": "aluminium 6061-T6 / T651", "props": {
        "yield_mpa_typical": P(276, "MPa", "AA typical, not for design", "ASM-6061", "fetch-summary"),
        "uts_mpa_typical": P(310, "MPa", "AA typical", "ASM-6061", "fetch-summary"),
        "e_gpa": P(68.9, "GPa", "AA typical, mean of tension and compression", "ASM-6061", "fetch-summary"),
        "fatigue_5e8_mpa": P(96.5, "MPa", "5e8 cycles, fully reversed, R.R. Moore", "ASM-6061", "fetch-summary"),
        "bearing_yield_mpa": P(386, "MPa", "e/D = 2.0", "ASM-6061", "fetch-summary"),
        "bearing_ultimate_mpa": P(607, "MPa", "e/D = 2.0", "ASM-6061", "fetch-summary"),
        "shear_ultimate_mpa": P(207, "MPa", "AA typical", "ASM-6061", "fetch-summary"),
        "hardness_hb": P(95, "HB", "500 kg, 10 mm ball", "ASM-6061", "fetch-summary"),
        "density_g_cm3": P(2.7, "g/cm3", "", "ASM-6061", "fetch-summary"),
        "cte_per_k": P(23.6e-6, "1/K", "20-100 C", "ASM-6061", "fetch-summary"),
        "yield_mpa_min_spec": P(240, "MPa", "specified minimum, plate/extrusion; adr-0008 D6(f) assumes 240 and adr-0021 D3(c) "
                                "says [source needed]", "RECALL", "unsourced"),
        "uts_mpa_min_spec": P(260, "MPa", "specified minimum (recalled 260-290 by product form)", "RECALL", "unsourced"),
    }}
    m["al_7075_t6"] = {"name": "aluminium 7075-T6 / T651", "props": {
        "yield_mpa_typical": P(476, "MPa", "7075-T651, Table A7.1", "NIST-LIU", "fetch-summary"),
        "uts_mpa_typical": P(552, "MPa", "7075-T651", "NIST-LIU", "fetch-summary"),
        "e_gpa": P(71.07, "GPa", "7075-T651", "NIST-LIU", "fetch-summary"),
        "fatigue_5e8_mpa": P(159, "MPa", "5e8 cycles, Kt 1, R -1", "NIST-LIU", "fetch-summary"),
        "shear_ultimate_mpa": P(311, "MPa", "7075-T651", "NIST-LIU", "fetch-summary"),
        "bearing_yield_mpa": P(None, "MPa", "not reached", "RECALL", "unsourced"),
    }}
    m["shaft_steels"] = {"name": "shaft options (17-4PH H1150, 4140 Q&T, 303 annealed)", "props": {
        "ss17_4_h1150_yield_mpa": P(725, "MPa", "recalled minimum", "RECALL", "unsourced"),
        "aisi4140_qt_yield_mpa": P(655, "MPa", "recalled, prehard about 28-32 HRC", "RECALL", "unsourced"),
        "ss303_yield_mpa": P(240, "MPa", "recalled, annealed bar", "RECALL", "unsourced"),
        "note": P(None, "-", "steel shafts are bought (adr-0021 D2a): no in-house turning or hardening", "ADR0021", "primary"),
    }}
    # Convenience keys at materials.<metal>.<prop> (contract with other agents). yield_mpa is the TYPICAL sourced value;
    # yield_mpa_min is the specified minimum a G5 check should use, and it is recalled (unsourced).
    for k in ("al_6061_t6", "al_7075_t6"):
        pr = m[k]["props"]
        m[k]["yield_mpa"] = dict(pr["yield_mpa_typical"])
        m[k]["uts_mpa"] = dict(pr["uts_mpa_typical"])
        m[k]["e_gpa"] = dict(pr["e_gpa"])
        m[k]["fatigue_5e8_mpa"] = dict(pr["fatigue_5e8_mpa"])
        m[k]["bearing_yield_mpa"] = dict(pr["bearing_yield_mpa"])
    m["al_6061_t6"]["yield_mpa_min"] = dict(m["al_6061_t6"]["props"]["yield_mpa_min_spec"])
    m["al_7075_t6"]["yield_mpa_min"] = P(434, "MPa", "recalled specified minimum, 7075-T6 sheet/plate", "RECALL", "unsourced")
    return m


# ----------------------------------------------------------------------------------------------------------------------
def val(m, key, prop):
    p = m[key]["props"].get(prop)
    return None if p is None else p["value"]


def verdict(m):
    rows = []

    def row(material, lt, lt_basis, lt_tag, st, st_basis, st_tag, robust_note=""):
        def ratio(load, allow):
            return None if allow in (None, 0) else r4(load / allow)
        r96 = ratio(P_STAND_MPA, lt)
        r36 = ratio(P_STAND_MPA * (1 + SPRING_ALLOW["36pct"]), lt)
        r58 = ratio(P_STAND_MPA * (1 + SPRING_ALLOW["58pct"]), lt)
        r14 = ratio(P_PEAK_MPA, st)
        r14s36 = ratio(P_PEAK_MPA * (1 + SPRING_ALLOW["36pct"]), st)
        r14s58 = ratio(P_PEAK_MPA * (1 + SPRING_ALLOW["58pct"]), st)
        passes = None if (r96 is None or r14 is None) else bool(r96 <= 1 and r14 <= 1)
        tags = [lt_tag, st_tag]
        weakest = next(t for t in ["unsourced", "borrowed", "fetch-summary", "derived", "primary"] if any(t in x for x in tags))
        creep_strain = None
        if material.startswith("pom_c"):
            creep_strain = r4(100 * P_STAND_MPA / E_CREEP_1E4H)
        rows.append({
            "material": material, "long_term_allow_mpa": r4(lt), "basis": lt_basis, "ratio_at_9_6": r96,
            "ratio_at_spring_36pct": r36, "ratio_at_spring_58pct": r58,
            "passes_spring_36pct": None if r36 is None else bool(r36 <= 1),
            "passes_spring_58pct": None if r58 is None else bool(r58 <= 1),
            "short_term_allow_mpa": r4(st), "short_term_basis": st_basis, "ratio_at_14_0": r14,
            "ratio_at_14_0_spring_36pct": r14s36, "ratio_at_14_0_spring_58pct": r14s58,
            "creep_strain_pct_1e4h_at_9_6": creep_strain, "passes": passes, "tag": weakest,
            "tags": tags, "note": robust_note})

    s1 = lambda k: val(m, k, "compressive_stress_1pct_mpa")
    cs = lambda k: val(m, k, "compressive_strength_mpa")

    row("pom_c (own creep modulus)", E_CREEP_1E4H * 0.01, "(a) BASF H4320 tensile creep modulus extrapolated to 10^4 h x 1 %; "
        "the published modulus is for strain <= 0.5 %, so at 1 % this is unconservative by an unknown amount",
        "fetch-summary+derived", cs("pom_c") / 1.5, "MC-POMC D695 / 1.5", "fetch-summary")
    row("pom_c (ISO 604 x K_POM)", s1("pom_c") * K_POM, "(c) Ertacetal C sigma_1% x K_POM", "fetch-summary+derived",
        cs("pom_c") / 1.5, "MC-POMC D695 / 1.5", "fetch-summary")
    row("pom_h (Delrin, D695 x K_POM)", s1("pom_h") * K_POM, "(c) Delrin sigma at 1 % deflection (D695) x K_POM; D695 reads "
        "higher than ISO 604 (36 vs 23 MPa for acetal), and the knockdown is a copolymer's: weak basis",
        "fetch-summary+borrowed", val(m, "pom_h", "compressive_stress_10pct_mpa") / 1.5, "DG3 stress at 10 % / 1.5",
        "fetch-summary")
    row("pom_af (Delrin AF, D695 x K_POM)", s1("pom_af") * K_POM, "(c) D695 1 % x K_POM", "fetch-summary+borrowed",
        None, "compressive strength not reached", "unsourced")
    row("pet_p_tx (Ertalyte TX)", s1("pet_p_tx") * K_POM, "(c) ISO 604 1 % x K_POM (PET-P creeps less than POM: "
        "conservative, unsourced)", "fetch-summary+borrowed", cs("pet_p_tx") / 1.5, "MC-ETX D695 / 1.5", "fetch-summary")
    row("peek_bearing (Ketron HPV)", s1("peek_bearing") * K_POM, "(c) ISO 604 1 % x K_POM (conservative, unsourced)",
        "fetch-summary+borrowed", cs("peek_bearing") / 1.5, "MC-PEEK D695 / 1.5", "fetch-summary")
    row("uhmw_pe (TIVAR 1000)", s1("uhmw_pe") * K_POM, "(c) ISO 604 1 % x K_POM (UHMW creeps more than POM: unconservative, "
        "so a fail here is robust)", "fetch-summary+borrowed", cs("uhmw_pe") / 1.5, "MC-UHMW D695 / 1.5", "fetch-summary")
    pj = val(m, "iglidur_j", "max_recommended_surface_pressure_mpa")
    row("iglidur_j", pj, "(b) igus max recommended surface pressure at 20 C (a sleeve-bearing rating, not a 10^4 h creep "
        "limit)", "fetch-summary", pj, "same rating used short term", "fetch-summary",
        "bar stock for milling a cup not confirmed; igus rates bearings, not machined parts")
    pg = val(m, "iglidur_g", "max_recommended_surface_pressure_mpa")
    row("iglidur_g", pg, "(b) recalled igus rating", "unsourced", pg, "same", "unsourced")
    pz = val(m, "iglidur_z", "max_recommended_surface_pressure_mpa")
    row("iglidur_z", pz, "(b) recalled igus rating", "unsourced", pz, "same", "unsourced")
    row("du_liner", val(m, "du_liner", "max_load_static_mpa"), "(b) GGB static rating", "fetch-summary",
        val(m, "du_liner", "max_load_dynamic_mpa"), "GGB dynamic rating", "fetch-summary",
        "pressure passes by 26x, but no spherical form is listed and the counterface rule (>200 HB) excludes a bare 6061 "
        "dome (95 HB): a flat DU washer only fits a redesigned flat or conical seat")
    return rows


def wear_pv(m):
    """Sliding at the cup: [design] oscillation amplitude 3 deg each way at 1 Hz (the lead's 'a few deg, about 1 Hz')."""
    amp_deg = 3.0
    f_hz = 1.0
    amp = math.radians(amp_deg)
    slide_per_cycle_mm = 4 * amp * R_SPHERE_MM            # at the cup rim radius R (upper bound of the sliding distance)
    v_mean_m_s = slide_per_cycle_mm * f_hz / 1000.0
    v_peak_m_s = amp * 2 * math.pi * f_hz * R_SPHERE_MM / 1000.0
    out = {"amp_deg": amp_deg, "f_hz": f_hz, "slide_per_cycle_mm": r4(slide_per_cycle_mm), "v_mean_m_s": r4(v_mean_m_s),
           "v_peak_m_s": r4(v_peak_m_s), "tag": "derived; amplitude and frequency [design] from the lead's brief",
           "criterion": "[design] PV at the peak pressure 14.0 MPa and the peak sliding speed must be below the maker's "
                        "limiting PV at 0.1 m/s; wear depth = wear rate (um/km at 3 MPa) x distance x (p / 3 MPa) "
                        "(Archard scaling with pressure, [design] assumption), reported per 10^6 cycles",
           "rows": []}
    pv = P_PEAK_MPA * v_peak_m_s
    for k in ["pom_c", "pet_p_tx", "peek_bearing", "uhmw_pe"]:
        lim = val(m, k, "pv_limit_mpa_m_s")
        wr = val(m, k, "wear_rate_um_per_km")
        dist_km = slide_per_cycle_mm * 1e6 / 1e6  # mm per cycle x 1e6 cycles / 1e6 mm per km
        out["rows"].append({
            "material": k, "pv_mpa_m_s": r4(pv), "pv_limit_0_1_m_s": lim[0], "pv_ratio": r4(pv / lim[0]),
            "wear_um_per_1e6_cycles_at_3mpa": r4(wr * dist_km),
            "wear_um_per_1e6_cycles_at_9_6mpa": r4(wr * dist_km * P_STAND_MPA / 3.0),
            "tag": "derived from fetch-summary (counterface in the test is steel Ra 0.7-0.9 um, not anodised aluminium)"})
    return out


def pads(m):
    """Stop pads at 1.0 to 1.4 kN. Urethane from round 2's Gallagher reading (carried); UHMW from TIVAR 1000."""
    f_n = [1000.0, 1400.0]
    ure = {  # E MPa, static long-term strain, 0.32 Hz strain, compression set D395B
        "80A": (27.6, 0.15, 0.20, 30), "85A": (33.1, 0.15, 0.15, 31), "90A": (35.2, 0.10, 0.15, 27),
        "95A": (69.0, 0.10, 0.10, 25), "60D": (207.0, 0.05, 0.05, None)}
    rows = []
    for h, (e, st, dyn, cset) in ure.items():
        # [design] linear stress = E x strain, shape factor ignored (bonded, low-shape-factor pads stiffen: conservative area)
        s_dyn = e * dyn
        rows.append({"material": f"cast urethane {h}", "e_mpa": e, "allow_strain_static": st, "allow_strain_dyn_0_32hz": dyn,
                     "allow_stress_dyn_mpa": r4(s_dyn), "area_mm2_at_1_4kn": r4(f_n[1] / s_dyn),
                     "area_mm2_at_1_0kn": r4(f_n[0] / s_dyn), "compression_set_pct_d395b": cset,
                     "tag": "carried (round 2 Gallagher guide, fetch-summary) + derived"})
    for k, lab in [("uhmw_pe", "UHMW-PE (TIVAR 1000)")]:
        s2 = val(m, k, "compressive_stress_2pct_mpa")
        rows.append({"material": lab, "allow_stress_dyn_mpa": s2, "basis": "[design] short-term stress at 2 % strain (ISO 604) "
                     "for an impact stop, so cold flow per hit stays small", "area_mm2_at_1_4kn": r4(f_n[1] / s2),
                     "area_mm2_at_1_0kn": r4(f_n[0] / s2), "tag": "fetch-summary + derived"})
    rows.append({"material": "PTFE sheet", "allow_stress_dyn_mpa": None, "note": "not reached this round; PTFE cold-flows "
                 "more than UHMW (recalled): prefer UHMW or filled PTFE", "tag": "unsourced"})
    return {"force_n": f_n, "criterion": "[design] pad area = force / allowable stress; urethane allowable = E x Gallagher's "
            "dynamic (0.32 Hz) strain limit", "rows": rows}


def cf_on_cf():
    return {
        "self_mated_source_found": False,
        "searched": "3 searches and 3 fetches; every CFRP tribology paper reached tests CFRP against steel or metal, not "
                    "CFRP against CFRP; one self-mated candidate (PMC9505286) could not be read by the tool",
        "cfrp_vs_steel": {"mu": [0.03, 0.12], "wear_rate_1e_6_mm3_per_nm": [6.1, 38.9],
                          "conditions": "reciprocating, 6.35 mm Q235 steel ball, 500-2000 g, 60-120 mm/s, along fibres; "
                                        "wear rises with load (15.2 -> 38.9) and temperature (14.2 -> 29.7 at 120 C); "
                                        "mechanisms fibre breakage, fibre pull-out, interface debonding",
                          "source": "XIAN2024", "tag": "fetch-summary"},
        "advice": "Do not let forged CF rub on forged CF. Put a replaceable dissimilar pad (UHMW-PE, PTFE-filled acetal or "
                  "cast urethane) on one face and keep the other face bare and smooth. Reason: broken carbon fibre is hard "
                  "and abrasive, so debris from one face cuts the other (fibre breakage is the high-load mechanism in "
                  "XIAN2024 even against steel); forged CF has random fibre ends at every cut face.",
        "advice_tag": "unsourced (engineering practice, recalled); the mechanism note is fetch-summary",
    }


def cable():
    mbl3 = 478 * KGF / 1000
    mbl4 = 850 * KGF / 1000
    return {"steel_7x19": {"mbl_kn": {"3.0": r4(mbl3), "4.0": r4(mbl4)},
                           "grade": "AISI 316, 1570 N/mm2", "source": "LANGMAN (478 / 850 kg) agrees with S3i 4.69 / 8.34 kN "
                           "carried from round 2", "tag": "fetch-summary (two resellers, same table; no maker PDF read)"},
            "steel_7x19_316_hobson_4mm_kn": {"value": 9.10, "tag": "carried", "source": "R2-MAT W3 (EN 12385)"},
            "galvanised_7x19_1770": {"mbl_kn": {"3.0": 5.77, "4.0": 10.25}, "tag": "carried", "source": "R2-MAT W1"},
            "vectran_12strand": {"mbl_kn": {"3.0": 12.5}, "tag": "carried", "source": "R2-TGT (Ravenox)"},
            "dyneema_12strand_3mm": {"mbl_kn": None, "tag": "unsourced", "note": "not reached"},
            "swage_reduction": {"value": 0.10, "tag": "carried", "source": "R2-MAT W3 Hobson 'typical reduction of 10%'"}}


def scallop(R, r, s, kind):
    """Cusp height of ball-end surfacing on a sphere of radius R with tool radius r and stepover s (arc on the part).
    Geometry, not a source. kind: flat or concave (cup; needs r < R). Convex: scallop_convex."""
    if kind == "flat":
        return r - math.sqrt(r * r - (s / 2) ** 2)
    if kind == "concave":
        c = R - r
        th = s / R
        a = math.cos(th / 2)
        d = c * a + math.sqrt(r * r - c * c * (1 - a * a))  # farthest point the two balls reach along the bisector
        return R - d
    raise ValueError(kind)


def scallop_convex(R, r, s):
    # tool balls centred on radius R + r; the cusp is the point of the two balls closest to the origin on the bisector
    c = R + r
    th = s / R
    a = math.cos(th / 2)
    d = c * a - math.sqrt(r * r - c * c * (1 - a * a))
    return d - R


def scallop_table():
    R = R_SPHERE_MM
    rows = []
    for d_tool in (4.0, 6.0):
        r = d_tool / 2
        for s in (0.1, 0.05, 0.02):
            rows.append({"tool_ball_d_mm": d_tool, "stepover_mm": s,
                         "h_flat_um": r4(1000 * scallop(R, r, s, "flat")),
                         "h_dome_convex_um": r4(1000 * scallop_convex(R, r, s)),
                         "h_cup_concave_um": r4(1000 * scallop(R, r, s, "concave")),
                         "passes_for_dome": None})
    return {"R_sphere_mm": R,
            "formula": "flat: h = r - sqrt(r^2 - (s/2)^2) ~ s^2/(8r). On a sphere radius R, small s: dome (convex) "
                       "h ~ s^2/8 x (1/r + 1/R); cup (concave) h ~ s^2/8 x (1/r - 1/R). Exact: two ball positions whose "
                       "centres lie on radius R +/- r, separated by angle s/R; cusp on the bisector.",
            "tag": "geometry (derived), not a source",
            "tool_note": "Joe's shop lists 4 mm ball mills (JOE-R1-S4, adr-0024 context); a 6 mm ball is not on hand",
            "finish_note": "Ra of a scallop field is roughly h/4 (recalled, unsourced); adr-0024 D2 asks Ra 1.6 um on seats",
            "lapping": "Lapping dome and cup together with fine compound is standard practice for spherical seats "
                       "(unsourced, no maker or paper reached). For a POM cup it is not needed: the cup beds in by creep "
                       "within the 1 % strain allowed; lap or polish only the aluminium dome (then hard anodise).",
            "lapping_tag": "unsourced",
            "rows": rows}


def shop():
    S = "ADR0024"
    return {
        "machines": {
            "mill": {"value": "Shariff DMC2 Mini, 3-axis, spindle to 24,000 rpm, flood coolant; not yet qualified",
                     "source": "ADR0021 State of play; ADR0022 Context; JOE-R1-S4", "tag": "primary"},
            "lathe": {"value": False, "source": "ADR0021 D3(b) 'No lathe, as a soft rule'; D4(b) revisit rule", "tag": "primary"},
            "printer": {"value": "Elegoo Neptune 4 Plus, PLA and PETG today; functional prints need rm.v1-printing-qualified",
                        "source": "ADR0021 D5(b); JOE-R1-S4", "tag": "primary"},
            "casting": {"value": "room-temperature urethane in PLA/PETG moulds, vacuum degassed; heated cures need another "
                        "mould material", "source": "ADR0021 D5(c); JOE-R1-S4 (Moulds)", "tag": "primary"},
            "heat_treatment": {"value": "none qualified; propane forge and an untrusted IR pyrometer only",
                               "source": "JOE-R1-S4", "tag": "primary"},
            "other": {"value": "drill press, arbor press, vacuum pump", "source": "ADR0021; JOE-R1-S4", "tag": "primary"},
            "composites": {"value": "planned; no in-house composite in a functional part until rm.v1-composites-qualified; "
                           "forged CF for non-structural shells and covers only", "source": "ADR0021 D6(b), D6(e)",
                           "tag": "primary"},
            "envelope_mm": {"x": 304.8, "y": 177.8, "z": 139.7, "table_to_spindle": 158.75, "vise_opening": 101.6,
                            "source": "ADR0024 D7(a)", "tag": "primary"},
            "tooling": {"value": "3-flute carbide 1-6 mm (Al), 4-flute coated 1-6 mm (steel), 4 mm ball mills, 4 mm chamfer, "
                        "10 mm insert mill, 3 and 5 mm reamers", "source": "ADR0024 Context; JOE-R1-S4", "tag": "primary"},
        },
        "capability_assumed_now": {  # adr-0024 D2, design may assume until measured
            "position_one_setup_mm": {"value": 0.05, "form": "+/-", "source": S + " D2"},
            "position_between_setups_mm": {"value": 0.1, "form": "+/-", "source": S + " D2"},
            "interpolated_bore_dia_mm": {"value": 0.03, "form": "+/-", "source": S + " D2"},
            "bore_roundness_mm": {"value": 0.02, "source": S + " D2"},
            "reamed_bore": {"value": "H7 at 3 and 5 mm only", "source": S + " D2, D5(b)"},
            "flatness_mm_per_100": {"value": 0.05, "source": S + " D2"},
            "finish_general_ra_um": {"value": 3.2, "source": S + " D2"},
            "finish_seat_ra_um": {"value": 1.6, "source": S + " D2"},
            "general_tolerance": {"value": "ISO 2768-mK: +/-0.2 mm (6-30 mm), +/-0.3 mm (30-120 mm)", "source": S + " D1"},
            "tag": "primary"},
        "qualification_thresholds_adr0022": {  # machine must show these (half the bands) before the bands hold
            "repeatability_mm": {"value": 0.01, "source": "ADR0022 D5"},
            "backlash_after_comp_mm": {"value": 0.02, "source": "ADR0022 D5"},
            "position_mm_over_75": {"value": 0.025, "source": "ADR0022 D5"},
            "position_mm_over_150": {"value": 0.05, "source": "ADR0022 D5"},
            "flatness_mm_per_100": {"value": 0.025, "source": "ADR0022 D6"},
            "finish_face_ra_um": {"value": 3.2, "source": "ADR0022 D6"},
            "finish_pocket_wall_ra_um": {"value": 1.6, "source": "ADR0022 D6"},
            "bore_dia_mm": {"value": 0.015, "form": "+/-", "at": "22 and 42 mm", "source": "ADR0022 D7"},
            "bore_roundness_mm": {"value": 0.01, "source": "ADR0022 D7"},
            "coaxial_one_setup_mm": {"value": 0.02, "source": "ADR0022 D7"},
            "coaxial_across_flip_mm": {"value": 0.05, "source": "ADR0022 D7"},
            "wall_thickness_mm": {"value": 0.05, "form": "+/-", "at": "1.5 and 1.0 mm walls", "source": "ADR0022 D8"},
            "hole_pattern_mm": {"value": 0.025, "source": "ADR0022 D8"},
            "tag": "primary",
            "note": "Today nothing is qualified: T0-T4 are still to run (JOE-R1-S4; ADR0022 Context). Until they pass, a design "
                    "may assume adr-0024 D2's bands but must tag anything tighter under adr-0024 D8."},
        "dfm_rules": {
            "smallest_general_tool_mm": 3, "internal_corner_radius_min_mm": 1.6, "small_tool_depth_max_xD": 2.0,
            "pocket_depth_max_x_tool_d": 4.0, "drill_depth_max_xD": 6.0, "wall_min_mm": 1.5, "wall_min_local_mm": 1.0,
            "undercuts": "none except slot, keyseat or chamfer cutter reach", "setups_max_normal": 3,
            "dowels": "two per interface, 3 or 5 mm, H7 reamed, one hole one slot", "threads": "M2.5-M6 6H, >= 2 x D in "
            "6061; helical insert or through-bolt on load paths", "seats": "clearance + anaerobic retainer; press fits "
            "wait for rm.v1-press-fits", "source": "ADR0024 D3, D5, D6, D7", "tag": "primary"},
        "waits_for_qualification": ["interference or transition fits", "bores tighter than +/-0.03 mm", "coaxial bores "
                                    "across setups", "position tighter than +/-0.05 mm", "any dimension metrology cannot "
                                    "resolve to a tenth of its tolerance"],
        "waits_source": "ADR0024 D8",
        "not_available": ["lathe (soft rule; turned features are milled, bought or outsourced on Joe's ruling, ADR0021 D4)",
                          "heat treatment / hardened steel parts (bought only; nothing in the records qualifies it)",
                          "grinding, lapping equipment, honing (none listed)",
                          "functional printed parts until rm.v1-printing-qualified (ADR0021 D5b)",
                          "in-house composites in functional parts until rm.v1-composites-qualified (ADR0021 D6b)",
                          "CFRP cutting on the DMC2 until a dust plan exists (ADR0021 D7)",
                          "heated urethane cures in PLA/PETG moulds (ADR0021 D5c)",
                          "bore gauging and micrometers to 0.001 mm: to buy under ADR0022 D9 (JOE-R1-S4 lists a 0-1 in "
                          "digital micrometer reading 0.00005 in and a pin set 1.725-6.025 mm on hand)"],
        "metrology_on_hand": "calipers, 0.0001 in dial indicator, spindle magnetic base, 1-2-3 blocks (ADR0022); 0-1 in "
                             "digital micrometer, 1-2 in vernier micrometer, metric pin set 1.725-6.025 mm (JOE-R1-S4)",
        "finding": "adr-0022 D9 lists micrometers as 'to buy' while Joe's review section 4 lists a 0-1 in digital and a 1-2 in "
                   "vernier micrometer on hand; the review is later (2026-12-14). Not a conflict for this goal, noted.",
    }


def gaps():
    return [
        "No primary maker document: the proxy refused curl to every maker host (mcam.com, lbl.gov mirror of Delrin guide); "
        "every maker number is fetch-summary.",
        "POM-H (Delrin) creep: Module III Figs 11-14 hold isochronous curves to 10^5 h but the tool cannot read graphs; the "
        "long-term POM figure rests on a copolymer's (BASF H4320) 1 h and 1000 h tensile creep moduli, extrapolated one decade.",
        "No compressive creep data for any candidate; tensile creep modulus used (compression usually creeps less: unsourced).",
        "Peak contact pressure factor of the conforming dome in cup (G-peak): not sourced; verdicts use mean projected pressure.",
        "Friction and wear on anodised or bare aluminium: not reached for POM, PET-P, PEEK; all maker wear data are on steel.",
        "Greased PV and wear factors: not reached (only iglidur J greased mu 0.09).",
        "iglidur G and Z ratings recalled; iglidur bar stock availability not confirmed.",
        "Forged CF self-mated friction and wear: no source read.",
        "Loss factor of POM and of cast urethane: not reached (round 2 C29, C30 stay unsourced).",
        "Printed PETG / PA12-CF compressive creep: not searched this round (round 2 found none); C17 stays a [design] "
        "criterion on a flexural law.",
        "6061-T6 specified minimum (design allowable) and 7075-T6 bearing yield: recalled only; the 6061 sheet read gives AA "
        "typical values that it says are not for design.",
        "Shaft steels (17-4PH, 4140, 303): recalled only.",
        "Dyneema 12-strand 3 mm: not reached.",
    ]


def counts(obj, acc=None):
    if acc is None:
        acc = {"primary": 0, "fetch-summary": 0, "carried": 0, "derived": 0, "unsourced": 0}
    if isinstance(obj, dict):
        if "tag" in obj and "value" in obj and isinstance(obj["tag"], str):
            t = obj["tag"]
            for k in acc:
                if t.startswith(k):
                    acc[k] += 1
                    break
        for v in obj.values():
            counts(v, acc)
    elif isinstance(obj, list):
        for v in obj:
            counts(v, acc)
    return acc


def rnd(o):
    if isinstance(o, dict):
        return {k: rnd(o[k]) for k in sorted(o)}
    if isinstance(o, list):
        return [rnd(v) for v in o]
    if isinstance(o, float):
        return r4(o)
    return o


def build():
    m = mats()
    vd = verdict(m)
    out = {
        "schema": "dg-007-materials/1",
        "load_case": {"p_stand_mpa": P_STAND_MPA, "p_peak_mpa": P_PEAK_MPA, "spring_allowance": SPRING_ALLOW,
                      "r_sphere_mm": R_SPHERE_MM, "source": "lead's brief (round 2 leadcheck)"},
        "criteria": CRITERIA,
        "k_pom": {"value": r4(K_POM), "n_creep": r4(N_CREEP), "e_creep_1e4h_mpa": r4(E_CREEP_1E4H),
                  "basis": "BASF H4320 tensile creep modulus (1 h 1800, 1000 h 1300 MPa) power-law extrapolated to 10^4 h, "
                           "divided by its tensile modulus 2400 MPa", "tag": "derived from fetch-summary"},
        "materials": m,
        "pivot_cup_verdict": vd,
        "pivot_cup_sliding": wear_pv(m),
        "pads": pads(m),
        "cf_on_cf": cf_on_cf(),
        "cable": cable(),
        "scallop": scallop_table(),
        "shop": shop(),
        "gaps": gaps(),
        "sources": SOURCES,
    }
    out["tag_counts_props"] = counts({k: v["props"] for k, v in m.items()})
    out["tag_counts_all"] = counts({k: ({kk: vv["props"] for kk, vv in v.items()} if k == "materials" else v) for k, v in out.items() if k != "sources"})
    out["tag_counts_note"] = ("counts entries that carry both 'value' and 'tag'; props = material property rows only; "
                              "all = every such entry in this file (shop rows and table rows without 'value' are not counted; the convenience copies of metal keys are not counted)")
    return rnd(out)


def main():
    out = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    for r in out["pivot_cup_verdict"]:
        print(f"{r['material']:38s} LT {r['long_term_allow_mpa']} r9.6 {r['ratio_at_9_6']} r36 {r['ratio_at_spring_36pct']} "
              f"r58 {r['ratio_at_spring_58pct']} ST {r['short_term_allow_mpa']} r14 {r['ratio_at_14_0']} pass {r['passes']} [{r['tag']}]")
    print("K_POM", out["k_pom"])
    print("counts", out["tag_counts_props"], out["tag_counts_all"])
    for r in out["pivot_cup_sliding"]["rows"]:
        print(r)
    for r in out["scallop"]["rows"]:
        print(r)
    for r in out["pads"]["rows"]:
        print(r)


if __name__ == "__main__":
    main()
