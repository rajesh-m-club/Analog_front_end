# AFE-PRD-001 — Wideband Precision Differential Analog Front End

**Rev 1 Architecture (Option B + Task 04 ECO + Unified Switch-Selectable Schematic) — Simulation-Verified Engineering Release**

---

## A. Project Overview

**AFE-PRD-001** is a low-noise, wideband, precision differential Analog Front End (AFE) designed for benchtop and modular electronic measurement instruments. It bridges microvolt-to-millivolt differential signals sitting on large common-mode interference to downstream digitization stages while preserving high DC precision, flat passband response, high common-mode rejection, and unconditional capacitive-load stability.

### Engineering Problem & Design Objectives

Measuring small differential voltages ($\pm 100\;\mu\text{V}$ to $\pm 10\;\text{mV}$) across a nominal $100\;\Omega$ balanced source ($50\;\Omega$ per lead) in the presence of $\pm 0.5\;\text{V}$ common-mode disturbances from DC to $1\;\text{MHz}$ introduces four tightly coupled analog design conflicts:

1. **Thermal & Amplifier Noise vs. High Input Impedance:** Sub-$3\;\text{nV}/\sqrt{\text{Hz}}$ input-referred noise requires bipolar low-noise input stages (`OPA211`), whereas `OPA211` input bias currents ($\sim 60\;\text{nA}$) and parasitic pin/RFI capacitances interact directly with high source impedances and constrain HF common-mode impedance.
2. **CMRR vs. Passband Bandwidth:** Rejecting $1\;\text{MHz}$ common-mode interferers ($\ge 60\;\text{dB}$) requires symmetric input protection/filtering, matched subtractor networks (`LT5400-6` / $0.005\%$ foil), matched compensation capacitors (`1%` C0G), and sub-Ohm reference-buffer output impedance up to $1\;\text{MHz}$.
3. **Gain Switching Without Relay Contact Error:** Switching gain across $10\;\text{V/V}$, $100\;\text{V/V}$, and $1000\;\text{V/V}$ (`±0.1%` accuracy) cannot tolerate reed-relay $R_{\text{on}}$ temperature drift directly inside the signal path.
4. **Wideband Capacitive-Load Stability:** Driving coaxial cables and load capacitances from $10\;\text{pF}$ to $1\;\text{nF}$ without load-dependent divider attenuation or closed-loop peaking requires dedicated isolated output buffering (`OPA828`) rather than unbuffered direct `OPA211` drive.

> **Verification Boundary:** All electrical results in this repository are **SPICE-simulated** (`ngspice-46` + Qucs-S 26.1.1), **Monte-Carlo-verified**, **analytically derived**, or **datasheet-supported**. **`HARDWARE-VERIFIED = NONE`** — PCB layout has not yet been routed or fabricated, and physical silicon measurements (`REQ-16` THD and `REQ-20` $0\text{–}50\;^\circ\text{C}$ silicon drift) remain **NOT VERIFIED** pending prototype hardware testing.

---

## B. System Specifications (`AFE-PRD-001 Rev 0.2` vs. Proposed `Rev 0.3` Updates)

Target specifications below come strictly from [`requirements/AFE_PRD_001_Rev_0_2.md`](requirements/AFE_PRD_001_Rev_0_2.md) and formal change requests [`requirements/AFE_PRD_001_Change_Requests_CR001_CR002.md`](requirements/AFE_PRD_001_Change_Requests_CR001_CR002.md):

| Requirement ID | Parameter | PRD Rev 0.2 Target | Condition / Mode Scope | Compliance Status |
|---|---|---|---|---|
| **REQ-01 / 02 / 03** | Differential Input Ranges | `±10 mV` (`G10`), `±1 mV` (`G100`), `±100 µV` (`G1000`) -> `±100 mV` nominal (`±1 V` FS; `±10 V` extended) | Overload recovery `< 5 µs` (`G1000`) | **PASS** (Simulated linear swing to `±10 V` on `±14.5 V` rails; overload model-based) |
| **REQ-04** | Per-Input Impedance (`Zin,dm`, `Zin,cm`) | `≥ 10 MΩ` per input (DC across measurement BW) |Bare & `50 pF` guarded triax coax | **FAIL at HF (Physics)** -> **`CR-001`** (`≥10 MΩ` CM `DC–1 kHz`; `C_CM ≤ 5 pF` bare -> `45.37 kΩ @ 1 MHz`) |
| **REQ-05** | Input Common-Mode Range | `±0.5 V` DC + AC | Triaxial active guard active | **PASS** (Simulated + Datasheet) |
| **REQ-06 / 07 / 08** | Voltage Gains | `10 V/V`, `100 V/V`, `1000 V/V` (`±0.1%`) | Matched feedback / Kelvin taps | **PASS** (`9.99883`, `99.97512`, `999.28374` in unified schematic; `G1000` 1-pt LUT trim) |
| **REQ-09** | Post-Cal Gain Error (`0–50 °C`) | `≤ 0.1%` across `0–50 °C` | Kelvin steering + `≤ 5 ppm/°C` film | **CONDITIONAL PASS** (Analytical/MC; `0–50 °C` hardware soak pending) |
| **REQ-10 / 11 / 12** | `-3 dB` & `±0.5 dB` Bandwidth | `≥ 1 MHz` (`G10`), `≥ 500 kHz` (`G100`), `≥ 100 kHz` (`G1000`) | `10 pF – 1 nF` || `50 Ω – 100 kΩ` | **PASS** (`G10`: `3.17 / 1.26 MHz`; `G100`: `2.82 / 1.12 MHz`; `G1000`: `0.796 / 0.299 MHz`) |
| **REQ-13** | Input Noise Density (`1 kHz`) | `≤ 5.0 nV/√Hz` RTI | Nominal `Rs = 100 Ω` (`50 Ω/lead`); sweep to `10 kΩ` | **PASS (`Rs ≤ 1 kΩ`)** / **FAIL at `Rs = 10 kΩ` (Thermal Floor)** -> **`CR-002`** |
| **REQ-14** | Integrated Input Noise | `≤ 10.0 µVrms` RTI (`0.1 Hz – 1 MHz`) | `Rs = 100 Ω` balanced differential | **PASS** (`2.66 / 2.44 / 2.27 µVrms` unified; `2.72 / 2.44 / 2.28 µVrms` standalone) |
| **REQ-15** | Calibrated RTI Offset | `≤ 50 µV` RTI | Bipolar `16-bit` DAC (`AD5542A`) | **CONDITIONAL PASS** (`100% ≤ 1.4 µV` at `25 °C`; periodic auto-zero recommended for `0–50 °C`) |
| **REQ-16** | Total Harmonic Distortion | `≤ 0.1%` at FS, `10 kHz` | Silicon Class-AB + relay nonlinearity | **NOT VERIFIED** (`HARDWARE-VERIFIED = NONE`) |
| **REQ-17 / 18 / 19** | CMRR (`DC / 20 kHz / 1 MHz`) | `≥ 100 dB` (DC), `≥ 80 dB` (`20 kHz`), `≥ 60 dB` (`1 MHz`) | Realistic resistor/cap mismatch MC | **PASS** (w/ Task 04 `REF_BUF` ECO: `G10` `1 MHz` MC yield `99.8%`, `N=500`) |
| **REQ-20** | Operating Temperature | `0 °C – 50 °C` characterization | Silicon `Ib(T)`, `GBW(T)`, `CMRR(T)` | **NOT VERIFIED** (`ngspice` `.LIB` freezes AC/GBW with `TEMP`; `±20%` GBW corner audited instead) |

---

## C. System Architecture (`Option B + Task 04 Rev 1`)

The finalized architecture (**Option B**) pairs a three-op-amp precision bipolar instrumentation core (`U1`, `U2`, `U3 = OPA211`) with a dedicated dual-feedback JFET composite output buffer (`U4 = OPA828`) across **all three gain modes**, powered by split **`±14.5 V`** (`LT3045 / LT3094`) analog rails and an isolated **`+5.0 V`** calibration/relay domain.

```
                      ±14.5 V Analog Rails (LT3045 / LT3094 + Star RC Dampers)
                                           │
  INP/INN (50Ω/lead)                       ▼
   ──► [ESD + 10Ω/22pF RFI + TMUX6112 Zero-Cal]
            │
            ├──► [U1, U2 OPA211 Kelvin-Tap INA (G1 = 20 or 100)] ──► [Active Guard X_GUARD OPA211] ──► SHLD (Triax)
            │           ▲ (SIL05 relays on INV1/2 only)
            │
            └──► [U3 OPA211 Switched Subtractor (G2 = 0.5, 5, or 10)] ──► [U4 OPA828 Dual-FB Buffer + 15Ω Iso] ──► VOUT
                        ▲
                        └── REF_BUF (Task 04 22µF + 4.7Ω/1kΩ/47nF ECO) ◄── [AD5542A 16-bit DAC + ADR4525B (+5V) + OPA189]
```

Two schematic representations exist in [`design/schematics/`](design/schematics/):
- **Unified Switch-Selectable Top-Level Schematic:** [`design/schematics/AFE_PRD_001_Rev1_Total.sch`](design/schematics/AFE_PRD_001_Rev1_Total.sch) with seven modular hierarchical sheets in [`design/schematics/subsystems/`](design/schematics/subsystems/).
- **Standalone Gain-Mode Test Schematics:** [`phase14_task04_final_optionB_G10.sch`](design/schematics/phase14_task04_final_optionB_G10.sch), [`G100.sch`](design/schematics/phase14_task04_final_optionB_G100.sch), and [`G1000.sch`](design/schematics/phase14_task04_final_optionB_G1000.sch) with embedded single-click `F2` plots.

![Unified Rev 1 Schematic](results/plots/unified/AFE_PRD_001_Rev1_Total_schematic.png)

*(Earlier investigated designs—`OPA828`/`OPA210` input pairs, `THS4551` FDA, `INA849`, Phase 13 `22 Ω` direct-drive `G10/G100`, unbuffered `G1000_Ref`, and `±12 V` / unbypassed-`OPA189` baselines—were systematically evaluated and rejected based on `1 kHz` noise, capacitive-load stability, `±10 V` headroom, or `1 MHz` `G10` CMRR failure.)*

---

## D. Gain Modes

All values below are verified directly against [`design/design_configuration/AFE_PRD_001_Rev1_OptionB_Configuration.md`](design/design_configuration/AFE_PRD_001_Rev1_OptionB_Configuration.md) and [`results/tables/unified/unified_12test_summary.csv`](results/tables/unified/unified_12test_summary.csv):

| Mode | Stage 1 Gain (`G1`) | Stage 1 Ladder (`OPA211`) | Stage 2 Gain (`G2`, `U3 OPA211`) | Stage 2 Network & Comp (`Cf1=Cf2`) | Stage 3 Buffer (`U4 OPA828`) | Total Ideal Gain | Unified Sim Gain | PRD `-3 dB` Target | Schematic Location |
|---|---|---|---|---|---|---|---|---|---|
| **G10** | `20 V/V` | `R1 = 499 Ω`, `R_G,eff = 52.5263 Ω` (outer tap) | `0.5 V/V` | `2 kΩ : 1 kΩ` (`0.005%` foil), `18 pF` (`1%` C0G) | `1.5 kΩ \|\| 22 pF` + `15 Ω` `R_out_iso` | `10.00 V/V` (`20 dB`) | `9.99883 V/V` (`-0.0117%`) | `≥ 1.0 MHz` | [`G10.sch`](design/schematics/phase14_task04_final_optionB_G10.sch) / [`Total.sch`](design/schematics/AFE_PRD_001_Rev1_Total.sch) |
| **G100** | `20 V/V` | `R1 = 499 Ω`, `R_G,eff = 52.5263 Ω` (outer tap) | `5.0 V/V` | `1 kΩ : 5 kΩ` (`LT5400-6`), `4.7 pF` (`1%` C0G) | `1.5 kΩ \|\| 22 pF` + `15 Ω` `R_out_iso` | `100.0 V/V` (`40 dB`) | `99.97512 V/V` (`-0.0249%`) | `≥ 500 kHz` | [`G100.sch`](design/schematics/phase14_task04_final_optionB_G100.sch) / [`Total.sch`](design/schematics/AFE_PRD_001_Rev1_Total.sch) |
| **G1000** | `100 V/V` | `R1+Rtap = 520.0105 Ω`, `RG3 = 10.5053 Ω` (inner tap) | `10.0 V/V` | `500 Ω : 5 kΩ` (`2× LT5400-6`), `4.7 pF` (`1%` C0G) | `1.5 kΩ \|\| 22 pF` + `15 Ω` `R_out_iso` | `1000 V/V` (`60 dB`) | `999.28374 V/V` (`-0.0716%`) | `≥ 100 kHz` | [`G1000.sch`](design/schematics/phase14_task04_final_optionB_G1000.sch) / [`Total.sch`](design/schematics/AFE_PRD_001_Rev1_Total.sch) |

---

## E. Analog Engineering Design Considerations

- **Op-Amp Selection & Noise (`OPA211` vs. `OPA828`):** JFET inputs (`OPA828`, `4.0 nV/√Hz`) violate the `≤ 5.0 nV/√Hz` RTI noise ceiling at `Rs = 100 Ω` (`5.82–6.05 nV/√Hz`), whereas bipolar `OPA211` (`1.1 nV/√Hz`) achieves `2.30–2.80 nV/√Hz` RTI including `50 Ω/lead` source thermal noise (`1.287 nV/√Hz`), protection resistors (`20 Ω` total), and feedback resistors.
- **Kelvin Feedback-Tap Gain Steering:** `SIL05` reed relays switch exclusively at high-impedance `U1/U2` inverting feedback pins (`INV1/2`) rather than in series with gain resistor `R_G`, eliminating reed contact resistance (`~80 mΩ`) and thermal EMF from the closed-loop gain equation.
- **Multiloop Capacitive-Load Compensation (`U3 + U4`):** Simply adding output resistance to `U3` degraded `G10` `250 pF` phase margin to `15.41°` in Phase 14 Task 01, while keeping `U4` omitted in `G1000_Ref` dropped `1 nF` worst-case GBW corner phase margin to `45.52°` (`41.90°` in Task 03). Placing `U4 OPA828` with pole-zero matched pre-filter and dual-feedback (`R_u4_pre·C_u4_pre = R_u4_fb·C_u4_fb = 33 ns`, `R_out_iso = 15 Ω`) decouples the output capacitor from `U3` and achieves zero peaking across `10 pF – 1 nF` || `50 Ω – 100 kΩ`.
- **`1 MHz` `G10` CMRR & `REF_BUF` ECO (`Task 04`):** Audit of Task 03 revealed that `G10` `1 MHz` Monte Carlo CMRR failed at `58.71 dB` (`25.8%` yield) because `U_CAL OPA189`'s open-loop/closed-loop output impedance rose to `~12 Ω` at `1 MHz`, unbalancing Stage 2's `G2 = 0.5` non-inverting reference divider (`Rf2 = 1 kΩ`). Adding `R_cal_iso = 4.7 Ω`, `R_cal_fb = 1 kΩ`, `C_cal_fb = 47 nF`, and `22 µF || 100 nF` decoupling lifts `G10` `1 MHz` MC yield (`N = 500`) to **`99.8%`**.
- **Power Headroom (`±14.5 V` vs. `±12 V` & `±15 V`):** `±12 V` rails comfortably satisfy PRD nominal `±1 V` FS output (`±8.0 V` linear limit), whereas `OPA828` positive ICMR (`V+ - 3.5 V`) clips near `+8.87 V` if extended `±10 V` output swing is required. Adopting **`±14.5 V`** (`LT3045 / LT3094`) clears `±10 V` (`+10.30 V / -11.28 V` @ `-5%` rail / `600 Ω`) while keeping nominal `+ 2%` divider tolerance safely below the `LT3045` `15.0 V` abs-max output rating.

---

## F. Simulation Methodology

- **EDA Tools:** **Qucs-S 26.1.1** schematic capture and netlist export (`qucs-s -n --ngspice`), **ngspice-46** (KLU sparse solver) with `.spiceinit` (`set ngbehavior=psa`).
- **Proprietary Vendor Model Handling:** Per Texas Instruments / ADI copyright (`All rights reserved`), proprietary `.LIB` models (`OPAX211.LIB`, `OPAX828.LIB`, `OPAX189.LIB`, `LT5400.lib`) are **not** redistributed here. Setup instructions and the required `ngspice` noise patch (`T_ABS=-273.15` -> `NOISY=0` on `R_NOISELESS`) are automated in [`design/component_models/VENDOR_MODELS_SETUP.md`](design/component_models/VENDOR_MODELS_SETUP.md) and [`patch_vendor_models.py`](design/component_models/patch_vendor_models.py). Open behavioral models (`bipolar_cal_dac.lib`, `AFE_SWITCHES.lib`) are included.
- **Verification Scope:**
  - **Task 03 / Task 04 Multiloop Audits:** 2-port Middlebrook return-ratio matrix (`det[I + L(s)]`, eigenvalues `λ1/λ2`, sensitivity peak `||S||∞`), `N = 500 / 1000` CMRR and tolerance Monte Carlo, true `±20%` GBW (`C_C5` scaling) + `±5%` supply corners, `LT3045/LT3094` thermal & PDN PSRR noise injection.
  - **Unified 12-Test Verification Matrix:** Automated via [`scripts/task04/verify_unified_total_all12.py`](scripts/task04/verify_unified_total_all12.py) across `DC OP`, `DC transfer`, `AC BW/flatness`, `Gain`, `CM gain`, `CMRR(f)`, `Noise`, `Transient step/sine`, `Swing/clipping`, `Middlebrook Tian PM + 10 pF–1 nF envelope`, `Calibration DAC + TMUX6112 zero-cal`, and `Power rails`.

---

## G. Simulation Results Summary

### Unified Top-Level Schematic (`AFE_PRD_001_Rev1_Total.sch`) vs. Standalone Task 04 Netlists (`SPICE-SIMULATED`)

| Metric (`Rs = 100 Ω`, `2 kΩ \|\| 50 pF` nom.) | G10 (Unified) | G100 (Unified) | G1000 (Unified) | Evidence Type |
|---|---|---|---|---|
| **DC Gain / Error** | `9.99883 V/V` (`-0.0117%`) | `99.97512 V/V` (`-0.0249%`) | `999.28374 V/V` (`-0.0716%`) | SPICE Simulated |
| **Standalone Option B Gain** | `9.99944 V/V` | `99.99324 V/V` | `999.54507 V/V` | SPICE Simulated |
| **`-3 dB` / `±0.5 dB` Bandwidth** | `3.169 / 1.261 MHz` | `2.824 / 1.124 MHz` | `0.796 / 0.299 MHz` | SPICE Simulated |
| **AC Peaking (`10 pF–1 nF` Envelope)** | `≤ 0.013 dB` | `≤ 0.001 dB` | `0.000 dB` | SPICE Simulated |
| **Input Noise @ `1 kHz` (`RTI`)** | `2.795 nV/√Hz` | `2.464 nV/√Hz` | `2.298 nV/√Hz` | SPICE Simulated |
| **Integrated Noise (`1 Hz–1 MHz` RTI)** | `2.664 µVrms` | `2.440 µVrms` | `2.274 µVrms` | SPICE Simulated |
| **Det. CMRR (`DC / 20 kHz / 1 MHz`)** | `139.1 / 98.3 / 95.8 dB` | `144.9 / 124.7 / 97.4 dB` | `158.7 / 144.3 / 107.7 dB` | SPICE Simulated |
| **MC CMRR Worst (`DC / 20k / 1M`)** | `109.0 / 101.3 dB` (Foil); `99.8%` (`1M`) | `113.4 / 103.2 / 59.6 dB` (`99.9%`) | `132.1 / 102.8 / 62.8 dB` (`100%`) | Monte Carlo (`N=500–1000`) |
| **Step `0.1%` Settling / Overshoot** | `0.308 µs` / `0.00%` | `0.330 µs` / `0.00%` | `1.435 µs` / `0.00%` | SPICE Simulated |
| **MIMO Min Eigenvalue PM (`10 pF–1 nF`)** | `≥ 56.88°` (`0` CW enc.) | `≥ 56.43°` (`±20%` GBW WC) | `≥ 56.43°` (`±20%` GBW WC) | SPICE + MIMO Matrix |
| **Output Swing (`-5% ±13.78 V`, `600 Ω`)** | `[-11.276, +10.303] V` | `[-11.276, +10.299] V` | `[-11.276, +10.300] V` | SPICE Simulated |

| Bode Gain & Phase Overlay (Unified vs. Standalone) | CMRR vs. Frequency & Input-Referred Noise |
|---|---|
| ![Unified Bode](results/plots/unified/unified_vs_task04_bode_overlay.png) | ![CMRR and Noise](results/plots/unified/unified_cmrr_and_noise_overlay.png) |

| Step Settling & Swing Headroom | Multiloop Nyquist Stability vs. `C_load` |
|---|---|
| ![Transient and Swing](results/plots/unified/unified_transient_step_and_swing.png) | ![Multiloop Stability](results/plots/task03/task03_stability_vs_cload.png) |

---

## H. Design Limitations & Unverified Items

- **Physical Deviations (`CR-001` & `CR-002`):** High-frequency input impedance (`≥ 10 MΩ @ 1 MHz`) and `10 kΩ`-source total noise (`≤ 5.0 nV/√Hz`) violate laws of physics (`15.9 fF` max cap ceiling; `12.872 nV/√Hz` `300 K` Johnson thermal floor) and require PRD approval of [`CR-001`/`CR-002`](requirements/AFE_PRD_001_Change_Requests_CR001_CR002.md).
- **`NOT VERIFIED` in SPICE (`HARDWARE-VERIFIED = NONE`):**
  - `REQ-16` **THD (`≤ 0.1%`):** Vendor Green-Williams-Lis macromodels omit Class-AB output stage nonlinearity, thermal feedback, and resistor voltage-coefficient distortion.
  - `REQ-20` **`0–50 °C` Silicon Temperature Behavior:** Vendor `.LIB` files vary only linear `Vos(T)` while freezing `Ib`, `GBW`, `Aol`, and `CMRR` across `.TEMP`.
  - **Prototype PCB & Lab Bench Measurements:** Full layout extraction, electromagnetic coupling, thermal chamber characterization, and hardware calibration LUT validation remain pending.

---

## I. Repository Navigation

| Directory / File | Contents |
|---|---|
| [`docs/`](docs/) | Dedicated deep-dive documentation: [`PROJECT_OVERVIEW.md`](docs/PROJECT_OVERVIEW.md), [`ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`DESIGN_DECISIONS.md`](docs/DESIGN_DECISIONS.md), [`VERIFICATION_RESULTS.md`](docs/VERIFICATION_RESULTS.md), [`FUTURE_WORK.md`](docs/FUTURE_WORK.md) |
| [`design/schematics/`](design/schematics/) | Unified Rev 1 schematic ([`AFE_PRD_001_Rev1_Total.sch`](design/schematics/AFE_PRD_001_Rev1_Total.sch)), 7 hierarchical `subsystems/`, standalone `G10/G100/G1000` sheets, `lib/` wrappers |
| [`design/netlists/`](design/netlists/) | Final `±14.5 V` netlists ([`final_optionB_14p5V/`](design/netlists/final_optionB_14p5V/)) + historical `task02_baseline/` used by Task 02/03 reproduction scripts |
| [`design/component_models/`](design/component_models/) | Open behavioral models (`bipolar_cal_dac.lib`, `AFE_SWITCHES.lib`), download instructions ([`VENDOR_MODELS_SETUP.md`](design/component_models/VENDOR_MODELS_SETUP.md)), and noise-patch script |
| [`design/bom/`](design/bom/) | Complete component-level Rev 1 BOM ([`AFE_PRD_001_Rev1_BOM.csv`](design/bom/AFE_PRD_001_Rev1_BOM.csv)) |
| [`requirements/`](requirements/) | Frozen PRD ([`AFE_PRD_001_Rev_0_2.md`](requirements/AFE_PRD_001_Rev_0_2.md)) & formal change requests ([`AFE_PRD_001_Change_Requests_CR001_CR002.md`](requirements/AFE_PRD_001_Change_Requests_CR001_CR002.md)) |
| [`engineering_analysis/`](engineering_analysis/) | First-principles analytical derivations (`three_opamp_ina`, `noise`, `bandwidth`, `cmrr`, `component_sensitivity`) |
| [`pcb/`](pcb/) | 10-zone PCB layout constraints, Rev 1 `±14.5 V` + `U4` addendum, critical net classification, review checklist |
| [`reports/`](reports/) | Engineering closure reports ([`reports/final/`](reports/final/)), Phase 14 Tasks 01–03 audit reports |
| [`results/`](results/) | Verified CSV data tables (`unified/`, `task04/`, `task03/`, `task02/`, `task01_reconciliation/`) and plots (`unified/`, `task01–03/`) |
| [`scripts/`](scripts/) | Reproducible Python automation suites (`task02/`, `task03/`, `task04/`) for verification and plotting |
| [`documentation/learning_guide/`](documentation/learning_guide/) | Complete beginner-to-advanced engineering textbook PDF & 12 architectural figures |
| [`REPOSITORY_AUDIT_REPORT.md`](REPOSITORY_AUDIT_REPORT.md) | Complete pre-release audit, cleanup log, and security verification record |

---

## J. Future Work

1. **Formal PRD Sign-Off:** Approve `CR-001` (HF input impedance) and `CR-002` (`Rs ≤ 100 Ω` / `1 kΩ` noise boundary) prior to production release.
2. **Rev 1 4-Layer PCB Layout:** Execute the 10-zone floorplan and guard cutouts specified in [`pcb/pcb_design_constraints.md`](pcb/pcb_design_constraints.md) and [`pcb/Rev1_OptionB_14p5V_PCB_Addendum.md`](pcb/Rev1_OptionB_14p5V_PCB_Addendum.md).
3. **Bench Hardware Validation:** Measure `REQ-16` THD (audio/precision analyzer to `100 kHz`), `REQ-20` thermal soak (`0 °C / 25 °C / 50 °C`), guarded triax `Zin(f)`, coaxial `1 MHz` CMRR, `LT3045/LT3094` thermal imaging, and `10 pF – 1 nF` VNA closed-loop flatness.
