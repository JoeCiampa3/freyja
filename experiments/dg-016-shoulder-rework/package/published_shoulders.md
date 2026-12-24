# Published robot shoulder drives (short survey, 2026-12-23)

Full rows and URLs: `data/published_shoulders.yaml`. `read` = seen in the WebFetch output for the page, which is a small model's extraction, not raw text: check before quoting. Candidates: (1) pitch motor in a shoulder pocket, belt or cable; (2) roll ball screw in a collarbone member, cable pair through the pitch axis; (3) roll actuator in the upper arm; (4) cable-driven ball and socket.

| Robot | Shoulder motors | Power to the joint | Basis |
|---|---|---|---|
| iCub | upper torso | 3-motor coupled cable differential; joint 1 direct | read |
| Barrett WAM | base (memory) | cabled differential | read (differential only) |
| LIMS (Kim 2017) | at shoulder | capstans, tension-amplifying cables | read |
| SAQIEL | root link (all 10) | bare wires via 3D aligners, not through the joint | read |
| Berkeley Blue | shoulder shell, base | 7.1:1 timing belts into differential | read |
| D3-Arm | base (all 6) | cables held on joint-1 axis | read |
| PMC12937844 arm | arm base | tendons via central-axis decoupling module | read |
| NTU 6-DoF arm | base | direct at axis (cables for wrist) | read |
| Reachy 2 | in the shoulder | Orbita2D geared parallel unit | read |
| Anthrob | not stated | 9 tendon muscles | read |
| ECCE1 | not stated | tendon plus elastic cord | read |
| Kengoro | scapula, spine | 13 tendon muscles | read |
| Kenshiro | not stated | 12 shoulder muscles | read (news) |
| Bionic shoulder 2310.18283 | 3 motors in scapula, plus soft actuators | tendons | read |
| DLR David | upper arm and shoulder | floating spring joints | read |
| KIT Dual Arm | at each joint, incl. clavicle | motor + harmonic drive | read |
| Unitree G1 | at joints (memory) | hollow-shaft rotary | read (ROM only) |
| 1X NEO Gamma | not published | "Tendon Drive", shoulder unspecified | read (marketing) |

## Questions
- **B1, cable pair through a joint axis: routing yes, twist data not found.** D3-Arm keeps downstream cables on the joint-1 axis, J1 +-60 deg (https://arxiv.org/html/2502.12963v1). A tendon humanoid arm uses a central-tendon-axis module at the shoulder (https://pmc.ncbi.nlm.nih.gov/articles/PMC12937844/, part read). Neither text gives a twist angle or a twisted-cable life.
- **B2, shoulder roll by ball screw or linear actuator: not found**, so no ROM. A secondary page says rotary units dominate shoulders and linear units suit modest-travel hinges; it names no Optimus shoulder actuator (https://humanoid.guide/linear-vs-rotary-actuators-humanoid-joints/).
- **B3, tendon ball and socket: counts yes, ROM and torque mostly unpublished.** Anthrob 9 muscles, holds 500 g (https://archive.air.in.tum.de/Main/Publications/Jaentsch2013.pdf). ECCE1 9 on the anatomical side (https://archive.air.in.tum.de/Main/Publications/marques2010.pdf). Kengoro 13 (https://arxiv.org/html/2411.06320v1). Kenshiro 12 "in the shoulders" (https://spectrum.ieee.org/kenshiro-robot-gets-new-muscles-and-bones). The 2023 bionic shoulder carries 4 kg, rotator-cuff motors in the scapula, ROM 46 / 105 / 99 % of human flexion / abduction / rotation (https://ar5iv.labs.arxiv.org/html/2310.18283).
- **C, efficiency:** timing belt rated above 95 % (https://ar5iv.labs.arxiv.org/html/1904.03815). Approximate friction coefficients: Bowden 0.09 (unlined steel) and 0.13 (HDPE-lined), fixed sheaves 0.05 to 0.23 (https://conservancy.umn.edu/server/api/core/bitstreams/bd300eb1-efc8-4e89-9d95-e055f94b1aae/content). Capstan exp(-mu x wrap), derived here: 0.87 / 0.75 at 90 / 180 deg for mu 0.09; 0.82 / 0.66 for mu 0.13. No measured figure for bearing pulleys.

## Lessons for the candidates
1. **Pocket pitch motor:** closest is Berkeley Blue (motors pulled back to the shoulder on 15 mm GT3 belts, one 7.1:1 stage, about 20 N.m continuous). It gained about 30 % lower gravity torque and flying inertia; it suffered belt skipping, a thermal limit and 0.89 N.m backdrive torque per stage. Our 10 N.m is inside its envelope; its belt and motor size may not fit our pocket (not checked).
2. **Collarbone screw, cable through pitch axis:** no published match. Closest are D3-Arm joint 1 and the central-tendon-axis module (rotary motors, not screws). D3-Arm's limit was the cable termination at higher load. Our 233 deg pitch is well past D3's +-60 deg. Arithmetic, not sourced: at a 25 mm roll pulley, 16 N.m needs 640 N net cable force and 128 deg needs 56 mm stroke; a pair 6 mm apart over 60 mm free length lengthens about 0.2 mm at 116 deg twist (both equally, so preload changes rather than roll angle). Twist fatigue and cable-to-cable wear need a bench test.
3. **Upper-arm roll actuator:** G1 (serial hollow-shaft motors, roll -91 to +129 deg) and DLR David (motors in upper arm and shoulder) are the nearest; both rotary, no linear example. The cost is moving mass, which SAQIEL and LIMS remove motors to avoid.
4. **Ball and socket:** 9 to 13 tendons per shoulder; ECCE1's major problem was friction; Anthrob holds 500 g. ROM and torque are rarely published, so 16 N.m over our ranges has no demonstrated precedent here. iCub is the cautionary middle case: coupled cables, all three motors for one joint, pitch only 105 deg against our 233.

## Not found or not reached
- Cable twist angle or life; ball-screw shoulder roll; surgical-wrist and exoskeleton twist data (searched only).
- AMBIDEX, LIMS2 text, Roboy, Clone, Figure, Tesla Optimus shoulder, electric Atlas shoulder, Fourier GR-1, Agility Digit, ARMAR-6: no shoulder mechanism detail obtained.
- WAM joint ranges and torques; Berkeley Blue joint ranges; Anthrob, ECCE1 and Kenshiro motor locations. ResearchGate fetch failed; a Frontiers EPUB came back as binary.
