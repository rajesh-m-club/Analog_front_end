# AFE-PRD-001 — Resume & Portfolio Descriptions

> **Integrity Notice:** Every statement below strictly reflects **simulation, analytical derivation, Statistical Monte Carlo modeling, and design-review architecture work**. No fabricated hardware, PCB assembly, or lab measurements are claimed (`HARDWARE-VERIFIED = NONE`).

---

## Version 1 — Concise Resume Bullet Block (2–3 Bullets)

- **Designed and verified a 3-mode (`G = 10/100/1000`) precision differential analog front end (`≤ 2.73 nV/√Hz` RTI, `1.25 MHz` ±0.5 dB BW at `G = 10`) in Qucs-S / `ngspice`**, replacing series-switch gain paths with Kelvin feedback-tap steering and `AD5542A` bipolar offset nulling (`≤ 1.4 µV` @ 25 °C).
- **Resolved capacitive-load instability and `G = 10` `1 MHz` CMRR bottlenecks via 2-port MIMO Nyquist/eigenvalue auditing and sensitivity ablation**: engineered a pole-zero-matched `OPA828` dual-feedback output buffer (`≥ 56.4°` min eigenvalue PM across `10 pF–1 nF` & `±20%` GBW corners) and traced `58.3 dB` `1 MHz` CMRR to `OPA189` reference-buffer `Z_out(f)`, recovering `99.8%` (`≥ 60 dB`) Monte Carlo yield.
- **Engineered a low-noise `±14.5 V` / `+5.0 V` split `LT3045/LT3094` power-distribution subsystem** through system PSRR and SPICE power-current audits, eliminating an `OPA828` `+8.5 V` unity-gain ICMR clip while containing SMPS ripple `< 0.09 µV` RTI (`-141 dBc`) and junction temperatures `≤ 58 °C`.

---

## Version 2 — Detailed Technical Project Block (For Analog / Instrumentation Engineering CV)

**Wideband Precision Differential Analog Front End (`AFE-PRD-001`) — Independent Simulation, Multiloop Audit & Prototype Design Freeze**  
*Tools: `ngspice`, Qucs-S, Python (SciPy/NumPy), TI/ADI SPICE Macromodels (`OPA211`, `OPA828`, `OPA189`, `AD5542A`, `ADR4525B`, `LT5400`, `LT3045/LT3094`)*

- **Low-Noise Differential Front End & Kelvin Gain Switching:** Architected a 3-op-amp instrumentation core (`OPA211`, `0.005%` foil / `LT5400-6` networks) with active triax guarding (`64.4°` PM, `44.7 MΩ` CM @ `1 kHz`) and Kelvin feedback-tap gain steering (`-0.0056%` to `-0.0455%` gain error, `100%` `N=1,000` yield @ `G=10/100`), cutting `BW_±0.5dB` risk and removing relay `R_on(T)` from the gain loop.
- **MIMO Multiloop Stability & Output Buffer Architecture:** Audited single-loop `L_brk` optimism (`68.5°` claimed vs `41.85°` bidirectional Middlebrook @ `50 pF`), extracted exact 2×2 return-ratio matrices `L(s)` and Bode determinant identities (`≤ 1.63%` cross-check), and froze a unified dual-feedback `OPA828` output stage (`1.5 kΩ || 22 pF` pole-zero match + `15 Ω` in-loop isolation) passing `50 Ω–100 kΩ || 10 pF–1 nF` (`≥ 56.4°` worst-case PM, `0.0 dB` peaking, zero `49.9 Ω` coax divider loss).
- **Root-Cause Verification Audits (SPICE & Statistical):** Exposed and corrected an ineffective `C_C1` GBW macromodel perturbation (`0.0%` shift -> `±20.0%` via true Miller cap `C_C5`), isolated `G = 10` `1 MHz` CMRR failure (`58.34 dB` -> `96.1 dB`, `99.8%` MC yield) via ablation to `XU_CAL` (`OPA189`) `Z_out(1 MHz)`, quantified `-27 dB` negative-rail PSRR asymmetry, and authored physics-grounded PRD Change Requests (`REQ-04` HF `Z_in`, `REQ-13` `10 kΩ` `4kTR` floor) and Rev 1 bench test gates (`THD`, `0–50 °C` chamber soak).

---

## Version 3 — Portfolio / Interview Project Summary

**Project Overview:** *AFE-PRD-001* is a measurement-grade, 3-gain (`10 / 100 / 1000 V/V`) differential analog front end targeting microvolt-to-volt signals up to `> 1 MHz` flatness bandwidth, `≤ 2.75 nV/√Hz` noise floor (`R_s ≤ 100 Ω`), and `≥ 100 dB` DC CMRR.

**Technical Challenge & Approach:** Rather than treating nominal SPICE waveforms as sign-off proof, the project followed a multi-phase **audit-and-correct verification workflow**:
1. **Revealing Hidden Simulation Artifacts:** Independent re-checking uncovered where single-loop voltage breaks mispredicted capacitive instability by `26.7°`, where `.temp` sweeps masked unmodeled silicon `Ib(T)/GBW(T)` physics, where macromodel Miller capacitor selection (`C_C1` vs `C_C5`) failed to scale GBW, and where `OPA211/OPA828` models omitted Class-AB harmonic distortion.
2. **Closed-Loop System Solutions:** Replaced series gain relays with Kelvin feedback-tap steering, designed an `AD5542A` bipolar calibration + `10 kΩ/1 µF` noise filter, added a pole-zero-compensated `OPA828` buffer to guarantee unconditional MIMO stability into `1 nF` coax loads without resistive divider loss, traced a `1 MHz` CMRR deficit to calibration-buffer HF output impedance, and sized an asymmetric-PSRR-aware `±14.5 V / +5.0 V` `LT3045/LT3094` power architecture.
3. **Current Status:** Conditionally frozen at the **pre-PCB prototype gate** (`HARDWARE-VERIFIED = NONE`), backed by full Monte Carlo statistics (`N = 1,000` per mode), traceable Python/ngspice verification suites, formal PRD Change Requests (`CR-001`, `CR-002`), and a Rev 1 bench validation plan (`APx555` THD, `0–50 °C` environmental soak, and VNA stability checks).
