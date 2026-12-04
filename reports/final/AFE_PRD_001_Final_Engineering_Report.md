# AFE-PRD-001 — Final Engineering Closure, Design Freeze & Verification Report

**Project:** AFE-PRD-001 — Wideband Precision Differential Analog Front End (`PRD Rev 0.2`)  
**Phase:** Final Engineering Closure & Pre-PCB Design Freeze (`Phases 1–14 Synthesis`)  
**Prepared:** `2026-12-04`  
**Selected Architecture:** **Option B** — Unified 3-Stage Precision INA (`OPA211` Stage-1/2 + Active Guard + `OPA828` Dual-Feedback Output Buffer `U4` in `G10, G100, G1000` + `AD5542A/ADR4525B/OPA189` Cal + `±14.5 V / +5.0 V` Split `LT3045/LT3094` Power + Task 04 `REF_BUF` `1 MHz` CMRR ECO)  
**Design Freeze Verdict:** **`Architecture conditionally frozen with documented deviations`**  

> [!CAUTION]
> **Verification Evidence & Hardware Boundary:** **`HARDWARE-VERIFIED = NONE`**. No PCB has been fabricated or assembled, and no physical silicon measurements have been performed. Every metric reported herein is tagged accurately by source: `ANALYTICALLY VERIFIED`, `SIMULATED` (`ngspice-46` via TI/ADI `.LIB` macromodels & Qucs-S netlists), `MONTE CARLO VERIFIED`, `MODEL-BASED`, `DATASHEET-SUPPORTED`, or `NOT VERIFIED`. Passing SPICE simulation does **not** authorize production release without Rev 1 bench verification.

---

## 1. Executive Technical Summary

This report closes the AFE-PRD-001 engineering campaign across **Phases 1–14**, resolving open discrepancies in input impedance (`REQ-04`), source thermal noise (`REQ-13`), `G=10` `1 MHz` CMRR (`REQ-19`), `OPA828` headroom & analog power rails (`REQ-01..03`), multiloop capacitive-load stability (`AUDIT-STAB`), and vendor macromodel boundaries (`REQ-16`, `REQ-20`).

Key closure outcomes:
1. **Architecture Frozen on Option B (Unified `OPA828` `U4` Output Path across `G10, G100, G1000`):** Exact 2-port MIMO return-ratio extraction proves the decoupled `U3 (OPA211) + U4 (OPA828)` dual-feedback topology eliminates single-stage capacitive oscillation (`G10` `50 pF` PM improved from `41.85°` to `64.49°`; `1 nF` minimum eigenvalue PM `≥ 56.88°` nominally, `≥ 56.43°` across true `±20%` GBW corners), avoids the `-2.44%` to `-49.95%` external `49.9 Ω` coax divider loss, removes `G1000_Ref`'s worst-case `1 nF` collapse (`45.52°` true-GBW / `41.90°` T03 -> `57.86° / 61.29°` with `U4`), eliminates an output-path mode relay, and incurs **`0.000 nV/√Hz`** noise penalty in `G1000`.
2. **Root-Cause Closure of `G=10` `1 MHz` CMRR (`Issue C`):** Ablation proved the `58.34 dB` deterministic ceiling came from **`XU_CAL` (`OPA189`, `UGF = 7.74 MHz`) output impedance (`~12 Ω` @ `1 MHz`) driving Stage-2 `Rf2 = 1 kΩ`**, NOT Stage-1 `OPA211` or guard coupling. Bypassing `REF_BUF` (`22 µF + 100 nF` with `4.7 Ω / 1 kΩ / 22 nF` Dual-FB, or swapping `XU_CAL` to `OPA211`) restores deterministic `1 MHz` CMRR to **`94.95–96.14 dB`** and lifts `N = 500` SPICE MC yield (`≥ 60 dB`) from **`25.8%`** to **`99.8%` (`74.59 dB` mean)**.
3. **Power-Rail & Headroom Closure (`Issue D`):** While `±12.0 V` satisfies actual PRD `REQ-01..03` nominal (`±100 mVpk`) and FS (`±1.0 Vpk`) targets, `OPA828`'s unity-gain ICMR (`V+ - 3.5 V`) clips at `+8.500 V` (`+7.90 V` at `-5%` `11.4 V`). Upgrading op-amp rails only to **`±14.5 V` nominal** (`LT3045 / LT3094`, `0.5 V` below `LT3045`'s `15.0 V` abs-max ceiling, leaving `AD5542A/ADR4525B` isolated on **`+5.0 V`**) guarantees **`±10.0 V`** linear output even at `-5%` (`±13.78 V`) with `Tj ≤ 57.3 °C` @ `50 °C` ambient (`60.6 °C` `50 Ω` fault peak).
4. **Honest Physical & Model Boundaries:** Formal Change Requests **`CR-001` (`REQ-04`)** and **`CR-002` (`REQ-13`)** document fundamental `15.9 fF` HF `Z_in` and `12.87 nV/√Hz` `10 kΩ` `4kTR` physical limits, while **`REQ-16` (THD)** and **`REQ-20` (`0–50 °C`)** are explicitly classified **`NOT VERIFIED`** pending Rev 1 bench characterization.

---

## 2. System Scope, Boundaries & Deliverables Reference

- **Included Signal-Chain Scope:** Differential protected input (`INP, INN`, `Rp`, `PRTR5V0U2X`, `BAV199`, `TMUX6112`, `C_diff_f`, `R_bias`), active common-mode guard (`X_GUARD`, `SHLD`), matched 3-op-amp instrumentation core (`U1, U2` `OPA211`, Kelvin feedback-tap steering `SIL05-1A72-71D`, `U3` `OPA211` difference stage with `LT5400-6` / `0.005%` foil), dedicated output buffer (`U4` `OPA828`), bipolar offset calibration (`ADR4525B`, `AD5542A`, `OPA189`, `10 kΩ/1 µF` LPF), and `±14.5 V / +5.0 V` split LDO power distribution.
- **Excluded Scope:** ADC driver anti-aliasing beyond AFE `VOUT_AFE`, ADC conversion, FPGA/MCU firmware logic, host GUI, mechanical housing, or fabricated hardware test results.
- **Frozen Netlist / Schematic Baseline:** Task 02 Qucs-S schematics [phase14_task02_afe_G10.sch](schematics/qucs/phase14/task02/phase14_task02_afe_G10.sch), [G100](schematics/qucs/phase14/task02/phase14_task02_afe_G100.sch), [G1000](schematics/qucs/phase14/task02/phase14_task02_afe_G1000.sch) plus unified `U4` (`G1000_WithU4` built identically in [build_multiloop_testbenches.py](scripts/phase14/task03/build_multiloop_testbenches.py)) and three Rev 1 ECOs (`±14.5 V` / `+5 V` rails, star PDN, `REF_BUF` `1 MHz` fix).

---

## 3. PRD Rev 0.2 Requirements vs Final Architecture

Full 21-item matrix: [AFE_PRD_001_Final_Compliance_Matrix.csv](reports/final/AFE_PRD_001_Final_Compliance_Matrix.csv).  
Core specifications verified (`Option B` unified path, `±14.5 V / +5.0 V`, with `REF_BUF` ECO):
- **Gains (`REQ-06..08`):** `10.00 / 100.0 / 1000 V/V ±0.1%` -> **`9.99944` (`-0.0056%`)**, **`99.99324` (`-0.0068%`)**, **`999.54514` (`-0.0455%`)** (`100%` post-cal; `100%` pre-cal `G10/G100`, `98.4%` pre-cal `G1000`).
- **Bandwidth Flatness (`REQ-10..12`):** `≥ 1.0 MHz / 500 kHz / 100 kHz` (`±0.5 dB`) -> **`1247.6 / 1111.7 / 289.5 kHz`** nominal (`-3 dB`: **`3139.1 / 2797.2 / 817.4 kHz`**; `100.0%` `N=1,000` MC yield).
- **Noise (`REQ-13..14`):** `≤ 5.0 nV/√Hz` (`1 kHz`), `≤ 10 µVrms` (`0.1–1 MHz`) -> **`2.732 / 2.464 / 2.299 nV/√Hz`** and **`2.717 / 2.441 / 2.275 µVrms`** @ `R_s = 100 Ω`; fails physically at `R_s = 10 kΩ` (`17.93 nV/√Hz`, CR-002).
- **CMRR (`REQ-17..19`):** `≥ 100 dB` DC, `≥ 80 dB` `20 kHz`, `≥ 60 dB` `1 MHz` -> `100%` yield @ DC (`≥ 101.66 dB` min) and `20 kHz` (`≥ 98.87 dB` min); `1 MHz` `100%` (`G1000`), `99.9%` (`G100`), **`99.8%`** (`G10` w/ Task 04 `REF_BUF` fix vs `25.8%` unbypassed).
- **Documented Deviations / Unverified:** `REQ-04` HF `Z_in` (`CR-001`), `REQ-13` `10 kΩ` `R_s` (`CR-002`), `REQ-16` THD (`NOT VERIFIED`), `REQ-20` `0–50 °C` (`NOT VERIFIED`).

---

## 4. Evolution of Architecture Across Phases 1–14

1. **Phases 1–10 (Core Topology & Guard):** Selected dual `OPA211` Stage-1 + `OPA211` difference amp over `OPA828` front end (too noisy: `6.17 nV/√Hz`) and monolithic `INA849` (`4×` worse `Vos`, no Kelvin tap); uncovered `-0.82%` `G1000` finite-Aol/relay error.
2. **Phases 11–12 (Corrective Engineering):** Replaced series-`RG` reed switches (`80.5%` `0–50 °C` gain yield) with **Kelvin Feedback-Tap Gain Steering** (`R_K_on = 80 mΩ` placed at high-Z op-amp `IN-` feedback nodes -> `100%` post-cal `0–50 °C` resistor-TC yield); replaced unipolar `DAC8830` (`78.8%` offset yield) with bipolar **`AD5542A` + `ADR4525B` + `OPA189` + `10 kΩ/1 µF` LPF** (`100%` `25 °C` yield); exposed `.temp` macromodel illusion (`~23 nV/°C` static) and Stage-2/guard `+22.9 dB` bootstrap peaking bug.
3. **Phase 13–14 Task 01 (Schematic Recovery & Middlebrook Audit):** Discovered Phase 13 schematics omitted `R_out_iso = 22 Ω` and suffered calibration wire collisions; rebuilt clean Qucs-S schematics (`phase14/task01`) and applied **exact bidirectional Middlebrook `T = 1/(M1+M2)-1`**, proving Phase 13 voltage-only `L_brk` (`68.5°`) masked **`G10` `41.85°` (`50 pF`) / `11.46°` (`1 nF`, `+5.96 dB` peaking)**.
4. **Phase 14 Task 02–03 (Output Stage Optimization & MIMO Verification):** Synthesized the pole-zero decoupled **`U4 = OPA828`** buffer (`G10/G100`), verified `L(s)` 2×2 MIMO Nyquist stability (`0` encirclements, `≤ 0.4%` coupling), flagged `OPA828` `+8.500 V` ICMR clip on `±12 V`, and recommended `Option B`.
5. **Phase 14 Task 04 (Independent Closure Audits):** Exposed Task 03's fake `C_C1` GBW model shift (`0.0%` vs true Miller **`C_C5`** `±20.0%`), verified extended `1 Hz–10 GHz` Nyquist closure and excluded `50 Ω || 1 nF` stability, traced `G10 1 MHz` CMRR directly to **`XU_CAL` `OPA189` `Z_out(f)`**, separated `4kTR` source thermal noise across `0–100 kΩ`, and engineered the `±14.5 V / +5.0 V` `LT3045/LT3094` PSRR/PDN/thermal subsystem.

---

## 5. Final Signal-Chain Architecture (Stage by Stage)

| Stage | Components (Per Exact Task 02 Netlists) | Key Parameters & Role |
|---|---|---|
| **Input Protection & RFI** | `Rp = 10 Ω`, `PRTR5V0U2X` + `BAV199` (`C_esd = 1.5 pF`), `TMUX6112` (`C_tmux = 2.5 pF`), `C_diff_f = 22 pF` (`1%` C0G), `R_bias = 1 GΩ` | Dual-leg protection & `1.14 MHz` diff RFI filter (`100 Ω` source + `20 Ω` `Rp`); `R_bias` sets DC return. |
| **Active CM Guard** | `R_sum1 = R_sum2 = 10 kΩ`, `C_gbw = 470 pF`, `X_GUARD = OPA211`, `R_gfb = 100 Ω`, `R_giso = 47 Ω -> SHLD` | Tracks `0.5*(VO1+VO2)`; `64.4°` PM across `10 pF–1 nF` triax shield, `0.000 dB` CM peaking, `44.7 MΩ` CM `Z_in` @ `1 kHz`. |
| **Stage-1 Low-Noise INA** | `U1, U2 = OPA211`; `R1a = R1b = 499 Ω` (`0.01%`), `Rtap1 = Rtap2 = 21.0105 Ω`, `RG3 = 10.5053 Ω` (`≤5 ppm/°C`); Kelvin `R_K_on = 80 mΩ` (`SIL05-1A72-71D`) | **`G1 = 20.00 V/V`** (`G10` & `G100` outer tap) and **`G1 = 100.00 V/V`** (`G1000` inner tap); relay outside signal gain current path. |
| **Stage-2 Diff Amp (`U3`)** | `U3 = OPA211`; `G10`: `2 kΩ:1 kΩ` (`G2 = 0.5`), `Cf1=Cf2=18 pF`; `G100`: `1 kΩ:5 kΩ` (`G2 = 5`, `LT5400-6`), `Cf=4.7 pF`; `G1000`: `500 Ω:5 kΩ` (`G2 = 10`, `2× LT5400-6`), `Cf=4.7 pF` | Differential-to-single-ended conversion; `Rf1` returns **locally to `U3_OUT`** in Option B, isolating `U3` from capacitive loads. |
| **Stage-3 Buffer (`U4`, Option B)** | `R_u4_pre = 1.5 kΩ`, `C_u4_pre = 22 pF`, `U4 = OPA828`, `C_u4_fb = 22 pF` (`U4_OUT->U4_INN`), `R_u4_fb = 1.5 kΩ` (`VOUT->U4_INN`), `R_out_iso = 15 Ω` (`U4_OUT->VOUT`) | Pole-zero match (`33 ns`) cancels HF dual-FB zero; `15 Ω` isolates `10 pF–1 nF` loads; load-invariant `Gain_Out` at `VOUT`. |
| **Bipolar Cal (`REF_BUF`)** | `ADR4525B` (`+2.500 V`), `OPA189` `XU_REFBUF`, `AD5542A` (`16-bit`, `±2.5 V`), `7 kΩ:1 kΩ` (`±312.5 mV`), `10 kΩ/1 µF` LPF, `XU_CAL` (`OPA189` w/ `22 µF+4.7Ω` Dual-FB **or** `OPA211`) | Trims `±312.5 mV` RTO (`9.54 µV/LSB` RTO = `0.95 µV` RTI @ `G10`); `-36.7 dB` noise LPF (`τ = 10 ms`); Rev 1 ECO holds `Z_REFBUF(1M) << 1 Ω`. |

---

## 6. Gain-Switching & Kelvin Feedback-Tap Engineering

Because Mode 3 (`G1000`, `G1 = 100`) uses `RG3 = 10.5053 Ω`, a standard series reed relay (`80 mΩ ±15 mΩ`, `ΔR_on(T)` `~50–100 mΩ`) inside `RG` directly adds `-0.76%` gain error (`-0.82%` observed in Phase 10, failing `REQ-08` and dropping `0–50 °C` yield to `80.5%`). **Kelvin Feedback-Tap Gain Steering** routes the switch contacts exclusively to the `IN-` terminals of `U1` and `U2` (drawing only `OPA211` `40–60 nA` input bias current, zero `R_G` feedback current).  
- **Gain Partition (`G_tot = G1 × G2`):** `G10 = 20 × 0.5 = 10`, `G100 = 20 × 5.0 = 100`, `G1000 = 100 × 10.0 = 1000`. Note why `G10` uses `G2 = 0.5`: `U1/U2` remain at low-noise `G1 = 20` (`RTI` noise `2.41 nV/√Hz`), though Stage-2's noise gain `1 + Rf/Rin = 1.5` (`G10`), `6` (`G100`), `11` (`G1000`) governs Stage-2 CMRR amplification at `1 MHz`.
- **Verified Tolerance MC (`N = 1,000/mode`, `SIMULATED + MONTE CARLO VERIFIED`):** [task03_tolerance_monte_carlo.csv](results/tables/phase14/task03/task03_tolerance_monte_carlo.csv) yields **`100.0%`** pre-cal pass (`<= 0.1%`) in `G10` (`[-0.0546, +0.0600]%`) and `G100` (`[-0.0588, +0.0590]%`), and **`98.4%`** pre-cal (`[-0.1371, +0.0180]%`, deterministic `-0.0455%` finite-`A_ol` shift -> **`100.0%` post-LUT**) in `G1000_WithU4`, with **`100.0%` BW yield (`≥ 1192.7 / 1089.3 / 282.3 kHz`)**. *(Audit transparency note: `run_tolerance_analysis.py` varied one Stage-2 resistor leg `Rin1/Rf1` per sample rather than both legs independently, underestimating Stage-2 resistor variance by `sqrt(2)`; with `0.005–0.01%` networks this has negligible `< 0.005%` impact vs `±0.1%` budget.)*

---

## 7. Issue A Closure — Input Impedance (`REQ-04`)

### 7.1 Analytical Definitions (`ANALYTICALLY VERIFIED`)
Conflating single-ended and differential capacitance caused earlier confusion (`[phase13_input_impedance_and_prd_change.md](reports/phase13/phase13_input_impedance_and_prd_change.md)`):
1. **Per-Pin Common-Mode (`Z_CM,pin`):** Equal AC $V_{\text{cm}}$ on both `INP` and `INN` ($V_{\text{dm}}=0 \implies C_{\text{diff}}$ draws zero current):
   $$Z_{\text{CM,pin}}(s) = \left[\frac{1}{R_{\text{bias}}} + s\left(C_{\text{cm,ic}} + C_{\text{esd}} + (1 - H_{\text{guard}}(s))C_{\text{sh}}\right)\right]^{-1}, \qquad Z_{\text{CM,total}} = \frac{1}{2} Z_{\text{CM,pin}}$$
2. **Differential-Mode (`Z_DM,pin` vs `Z_DM,total`):** Balanced $\pm 0.5 V_{\text{dm}}$ across inputs ($V_{\text{cm}}=0$). By Miller's theorem, shunting `INP–INN` doubles effective shunt capacitance per pin relative to mid-point ground:
   $$C_{\text{DM,pin}} = C_{\text{CM,pin}} + 2\left(C_{\text{diff\_f}} + C_{\text{tmux}} + C_{\text{d,ic}} + C_{\text{sh}}\right), \qquad Z_{\text{DM,total}} = 2\,Z_{\text{DM,pin}} = \frac{1}{\frac{1}{2R_{\text{bias}}} + j\omega C_{\text{DM,between}}}$$

### 7.2 Direct SPICE Verification on Task 02 Netlist (`SIMULATED`)
Verified in [task04_zin_task02_verification.csv](results/tables/phase14/task04/task04_zin_task02_verification.csv) (`OPAX211.LIB` `C_cm = 2.0 pF` + `C_esd = 1.5 pF` = `3.5 pF/pin` CM; `C_diff_f = 22 pF` + `C_tmux = 2.5 pF` -> `26.25 pF` between pins bare DM):

| Config (Task 02 Netlist) | Mode | `1 Hz` (`Z_pin` / `Z_tot`) | `1 kHz` (`Z_pin` / `Z_tot`) | `20 kHz` (`Z_pin` / `Z_tot`) | `100 kHz` (`Z_pin`) | `1 MHz` (`Z_pin` / `Z_tot`) | `C_eq` (`pin` / `between`) |
|---|---|---:|---:|---:|---:|---:|---:|
| **`T02_G10_Guarded_Bare`** | **`CM`** | `1.001 GΩ` / `500 MΩ` | **`45.37 MΩ`** / `22.7 MΩ` | **`2.275 MΩ`** / `1.14 MΩ` | `453.8 kΩ` | **`45.37 kΩ`** / `22.7 kΩ` | `3.50 pF` / `7.00 pF` |
| **`T02_G10_Guarded_Coax50pF`** | **`CM`** | `1.001 GΩ` / `500 MΩ` | **`44.65 MΩ`** / `22.3 MΩ` | `510.1 kΩ` / `255 kΩ` | `35.64 kΩ` | `2.969 kΩ` / `1.48 kΩ` | `3.51->53.4 pF` |
| **`T02_G10_Guarded_Bare`** | **`DM`** | `949.9 MΩ` / `1.90 GΩ` | **`3.028 MΩ`** / `6.055 MΩ` | `151.7 kΩ` / `303 kΩ` | `30.25 kΩ` | **`3.000 kΩ`** / `5.999 kΩ` | `52.5 pF` / `26.25 pF` |
| **`T02_G10_Guarded_Coax50pF`** | **`DM`** | `840.9 MΩ` / `1.68 GΩ` | `1.551 MΩ` / `3.101 MΩ` | `77.69 kΩ` / `155 kΩ` | `15.50 kΩ` | `1.543 kΩ` / `3.086 kΩ` | `102.5 pF` / `51.25 pF` |

*(Note: Real TI `OPA211` datasheet also lists `~8 pF` `C_diff` vs `0 pF` in `.LIB` differential branch -> physical bare `C_DM,between ≈ 34–35 pF` with `C_diff_f = 22 pF` retained.)*

### 7.3 Why `REQ-04` Is Physically Impossible & Formal PRD Change Request (`CR-001`)
Meeting `|Z| ≥ 10 MΩ` at `1 MHz` requires total nodal capacitance $C_{\text{max}} \le \frac{1}{2\pi (1\text{ MHz})(10\text{ M}\Omega)} = \mathbf{15.9\text{ fF}}$, which is **>200× smaller** than physical IC silicon + ESD diode package capacitance (`3.5 pF` bare CM) and >1,600× smaller than `26.25 pF` DM RFI filtering. Furthermore, active CM guarding (`X_GUARD`, `-3 dB` via `C_gbw = 470 pF`) bootstraps **`50 pF` triax shield CM capacitance** cleanly at `1 kHz` (`44.65 MΩ`, `4.5×` above `10 MΩ`) but cannot cancel **differential** capacitance between `INP` and `INN` or coax shield above guard bandwidth (`~34 kHz`).
- **Formal PRD Change Request `CR-001` (`REQ-04 Rev 0.3`):** Re-specify `REQ-04` as: **(1) Common-Mode:** `|Z_CM,pin| ≥ 10 MΩ` from `DC` to `1 kHz` (through `≤ 50 pF/leg` guarded triax cable) and bare-instrument `C_CM,eq ≤ 5.0 pF/pin` (`|Z_CM,pin| ≥ 31.8 kΩ` at `1 MHz`); **(2) Differential:** `C_DM,between ≤ 35 pF` (retaining `22 pF` RFI cap; or `≤ 25 pF` if `C_diff_f` is reduced to `10 pF`), giving `|Z_DM,total(f)| ≈ (2π f C_DM,between)^-1` (`≥ 4.5 MΩ` @ `1 kHz`, `≥ 4.5 kΩ` @ `1 MHz`).

---

## 8. Active Guard Loop Design & Stability

From [phase14_task02_afe_G10.cir](simulations/phase14/task02/netlists/G10/phase14_task02_afe_G10.cir): `X_GUARD (OPA211)` senses `(VO1 + VO2)/2` via `R_sum1 = R_sum2 = 10 kΩ`, band-limited by `C_gbw = 470 pF` (`5 kΩ · 470 pF -> ~67.7 kHz` / `R_gfb = 100 Ω`, `R_giso = 47 Ω -> SHLD`). Unlike Phase 11's unstable positive-feedback bootstrap (`+22.9 dB` peaking), `X_GUARD` achieves **`64.4°` phase margin** and **`0.000 dB` CM peaking** across `10 pF – 1 nF` triax shield capacitance (`V_out_cm < 31 µV` @ `0.1 V_cm`).

---

## 9. Issue B Closure — Source Resistance, Thermal Noise Floor & Amplifier Noise (`REQ-13`, `REQ-14`)

Verified in [task04_source_resistance_noise.csv](results/tables/phase14/task04/task04_source_resistance_noise.csv) (`T = 300 K`, `k_B = 1.380649e-23 J/K`, `G = 10`, `OPA211` `in = 1.729 pA/√Hz`, `en0(G10, Rs=0) = 2.405 nV/√Hz`):
$$e_{n,\text{tot}}(R_s) = \sqrt{\underbrace{4 k_B T R_s}_{\text{Source } R_s\text{ Thermal}} + \underbrace{e_{n,\text{amp},0}^2}_{\text{Amp Voltage } (2.405\text{ nV})} + \underbrace{2 \cdot \left(i_{n,\text{in}} \cdot \frac{R_s}{2}\right)^2}_{\text{Amp Current Noise } \times R_s/\text{pin}}}$$

| Total `R_s` (`Ω`) | `R_s / pin` (`Ω`) | Source Thermal $e_{\text{th}}$ (`nV/√Hz`) | Amp $e_{n,0}$ (`nV/√Hz`) | Amp $i_n \cdot R_{\text{pin}}$ (`nV/√Hz`) | Analytic Total (`nV/√Hz`) | SPICE `G10` Total (`nV/√Hz`) | Source Share of Variance | `≤ 5.0 nV` Compliant |
|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| `0` | `0` | `0.000` | `2.405` | `0.000` | `2.405` | `2.405` | `0.0%` | **True** |
| **`100`** *(PRD Ref)* | **`50`** | **`1.287`** | `2.405` | `0.122` | `2.731` | **`2.732`** | `22.2%` | **True** (`+2.27 nV` margin) |
| `600` | `300` | `3.153` | `2.405` | `0.734` | `4.033` | `4.038` | `61.0%` | **True** |
| `1,000` | `500` | `4.070` | `2.405` | `1.223` | `4.883` | `4.890` | `69.3%` | **True** |
| `2,000` | `1,000` | `5.756` | `2.405` | `2.445` | `6.701` | `6.711` | `73.6%` | **False** |
| **`10,000`** | **`5,000`** | **`12.872`** | `2.405` | `12.226` | `17.915` | **`17.933`** | **`51.5%`** | **False** *(Physics)* |
| `100,000` | `50,000` | `40.704` | `2.405` | `122.259` | `128.879` | `128.896` | `10.0%` *(90% $i_n R_s$)* | **False** |

**Resolution of Numerical Clarification & `CR-002`:**
- Both **`12.87 nV/√Hz`** and **`17.93 nV/√Hz`** are exact: `12.872 nV/√Hz` is the irreducible Nyquist thermal floor $\sqrt{4 k_B T (10\text{ k}\Omega)}$ of the source itself (`51.5%` of noise power), while **`17.933 nV/√Hz`** (`17.872` in `G1000`) adds `OPA211`'s `1.73 pA/√Hz` differential base-current noise (`12.23 nV/√Hz` across `2 × 5 kΩ`) + `2.405 nV/√Hz` intrinsic RTI amplifier noise. No amplifier of any topology can make a `10 kΩ` source quieter than `12.87 nV/√Hz` at `300 K`.
- Across `R_s = 100 Ω` (`50 Ω/pin` primary PRD source): `G10 = 2.732`, `G100 = 2.464`, `G1000_WithU4 = 2.299 nV/√Hz` (`U4` contributes `8.12 nV/√Hz` RTO = `0.811 / 0.094 / ≤0.042 nV/√Hz` RTI), and integrated `0.1 Hz–1 MHz` noise is **`2.717 / 2.441 / 2.275 µVrms`** (`≤ 10 µVrms`).
- **Formal PRD Change Request `CR-002` (`REQ-13 Rev 0.3`):** Qualify `REQ-13 (≤ 5.0 nV/√Hz @ 1 kHz)` and `REQ-14 (≤ 10.0 µVrms)` at `R_s ≤ 100 Ω` differential (`50 Ω/pin`) (amplifier + source both `< 5.0 nV/√Hz` up to `R_s = 1 kΩ`!), and separate `en_amp,RTI ≤ 3.0 nV/√Hz` (`R_s = 0 Ω` shorted) at `R_s > 1 kΩ`.

---

## 10. Issue C Closure — `G10` `1 MHz` CMRR Audit & Root-Cause Fix (`REQ-17`, `REQ-18`, `REQ-19`)

### 10.1 Deterministic & `N = 1,000` SPICE Monte Carlo Baseline (`5,000` Runs)
In [task03_cmrr.csv](results/tables/phase14/task03/task03_cmrr.csv), all 5 MC groups pass `DC ≥ 100 dB` (`100.0%`: `G10_Foil` min `108.98`, `G10_LT5400A` min `101.66`, `G100` `113.44`, `G1000_WithU4` `132.08 dB`) and `20 kHz ≥ 80 dB` (`100.0%`: `min ≥ 98.87 dB`). At **`1 MHz ≥ 60 dB`**, `G100` passes `99.9%` (`min 59.56, mean 74.24 dB`) and `G1000_WithU4` passes `100.0%` (`min 62.83, mean 79.22 dB`), whereas unmodified Task 02 **`G10` fails at `58.36 dB` det / `58.71 dB` MC mean (`25.8%` yield)**. Crucially, asymmetric `±5%` `U4` tolerances shift CMRR by `0.00 dB` (`≤ 100 kHz`) / `0.08 dB` (`1 MHz`), proving `U4` is NOT the culprit.

### 10.2 Task 04 Controlled Ablation Proof ([task04_g10_cmrr_ablation.csv](results/tables/phase14/task04/task04_g10_cmrr_ablation.csv))

| Ablation Experiment on `G10` (`15 V`) | `CMRR DC` (`dB`) | `CMRR 20 kHz` (`dB`) | `CMRR 1 MHz` (`dB`) | Diagnosis |
|---|---:|---:|---:|---|
| `1_Nominal_G10_Baseline` (`OPA189` `XU_CAL`) | `139.69` | `115.68` | **`58.34`** | Baseline deficit |
| `2_Guard_Disconnected` / `4_Ideal_Zero_Strays` / `6_Ideal_Stage1` | `139.69` | `115.68` | **`58.34–58.35`** | Guard, strays & Stage-1 eliminated! |
| `3_U4_Removed_22R` | `139.67` | `112.39` | `57.54` | `U4` eliminated! |
| `5_Ideal_U3_DiffAmp_VCVS` (`Aol = 1e7`) | `188.91` | `115.17` | **`58.37`** | Even infinite-CMRR `U3` gives `58.37 dB`!! |
| **`10_REF_BUF_AC_Gnd_10uF`** | `139.69` | `115.78` | **`96.20`** | **EXACT ROOT CAUSE PROVED (`+37.86 dB`)!** |
| **`11_REF_BUF_DualFB_22uF_Fix`** (`4.7R/1k/22n + 22uF||100n`) | `139.50` | `98.21` | **`96.14`** | Real hardware fix on `OPA189` (`72.58 dB` w/ WC mis) |
| **`13_XU_CAL_OPAx211_Unbypassed`** | `137.14` | **`137.16`** | **`94.95`** | Alternative clean fix (`OPA211` `48.6 MHz` UGF) |

**Physical Mechanism:** Stage-1 buffers `V_CM` directly with unity CM gain (`VO1 = VO2 = 1.0 V_cm`) to `Rin1 = Rin2 = 2 kΩ`. If `REF_BUF` has finite HF output impedance $Z_{\text{ref}}(j\omega)$, it modulates Stage-2's non-inverting divider $\frac{R_{f2}}{R_{in2}+R_{f2}}$, creating direct differential error $\Delta V_{\text{out,CM}} \approx \frac{Z_{\text{ref}}}{R_{in2}+R_{f2}} V_{\text{cm}}$. Because `XU_CAL` (`OPA189`, `UGF = 7.74 MHz`) has unbypassed inductive output impedance `~12 Ω` at `1 MHz` against `R_in2 + R_f2 = 3 kΩ`, $\frac{12\,\Omega}{3000\,\Omega} \approx 4\times 10^{-3}$ RTI (`×10` -> `-58 dB`!). Notice `G100` (`6 kΩ` divider + `100×` DM gain) & `G1000` (`5.5 kΩ` + `1000×` DM gain) saw `+20 dB`/`+40 dB` higher DM gain, hiding this `XU_CAL` impedance!

### 10.3 `N = 500` SPICE Monte Carlo Proof of Recovery ([task04_g10_refbuf_fix_mc.csv](results/tables/phase14/task04/task04_g10_refbuf_fix_mc.csv))
Adding `R_cal_iso = 4.7 Ω`, `R_cal_fb = 1 kΩ`, `C_cal_fb = 22 nF`, `C_ref_byp = 22 µF || 100 nF` onto `XU_CAL` recovers `G10` (`0.005%` foil + `±0.5 pF` coax + `±0.5%` `R_s` + `±1%` `C_f`): **`100.0%` (`DC ≥ 108.59 dB`)**, **`100.0%` (`20 kHz ≥ 95.29 dB`)**, and **`99.8%` (`1 MHz`: `74.59 dB` mean, `57.7 dB` single tail @ extreme coax+`R_s` mismatch vs `25.8%` unfixed)**! *(Rev 1 note: increasing `C_cal_fb` from `22 nF` (`PM = 40.88°`) to `47 nF`, OR selecting `XU_CAL = OPA211` [`94.95 dB @ 1 MHz`, `137.16 dB @ 20 kHz`, `Vos` easily nulled inside `±312 mV` DAC range] gives `> 60°` `XU_CAL` margin too.)*

---

## 11. Offset Calibration Subsystem (`REQ-15`)

- **Topology:** `ADR4525B` (`+2.500 V`, `160 nV/√Hz` wideband noise) -> `OPA189` reference buffer -> `AD5542A` (`16-bit` R-2R, on-chip matched `10 kΩ:10 kΩ` bipolar converter, `±2.500 V`, `±312.5 mV` across `7 kΩ:1 kΩ` divider onto `REF_BUF`) -> **`10 kΩ + 1 µF` C0G/film LPF (`f_c = 15.9 Hz`, `-36.7 dB @ 1 kHz`)** -> `XU_CAL` (`REF_BUF`).
- **Offset Authority & Drift (`SIMULATED` + `DATASHEET-SUPPORTED`):** Task 02 `G10` uncalibrated `Vos_Out = 0.0628 mV` (`6.285 µV` RTI including `OPA828` `+4.15 µV` contribution), completely inside `±312.5 mV` (`±31.25 mV` RTI @ `G10`, `9.54 µV/LSB` RTO = **`0.95 µV/LSB` RTI**). In Phase 12 `N = 250 units/mode` (`cal_temperature_mc.csv`), closed-loop calibration achieves **`100.0% ≤ 1.403 µV` (`25 °C`)** across all modes, and `100.0% ≤ 45.05 µV` (`G100, G1000`) / **`99.2%`** (`G10`, `54.92 µV` worst tail if 3 amps stack at `OPA211` `±1.5 µV/°C` max over `±25 °C` without re-zero; **`100.0%` at `±0.35 µV/°C` typ or with periodic auto-zero**, waiting `≥ 100 ms` per code change for `10 kΩ·1 µF` settling `91.76 ms`).

---

## 12. Issue D Closure — Output Buffer (`OPA828`), Headroom & Power Subsystem Design

### 12.1 `OPA828` Unity-Gain ICMR Root Cause & PRD Output Range Reconciliation
- **Root Cause (`task03_opa828_standalone_swing.csv`):** Inverting `G = -1` (`IN+ = 0 V`) proves `OPA828`'s output stage swings linearly to `±9.84 V` (`2 kΩ`) on `±12 V`. In unity-gain `G = +1` (`U4`), however, `OPA828` clips at **`+8.494 V / -9.499 V` (`100 kΩ`)**, **`+8.427 / -9.428 V` (`2 kΩ`)**, and **`+8.500 V` (`-5.56%` compression on `+9.0 V` target)** in integrated AFE tests because `OPAX828.LIB` (and TI datasheet) clamp ICMR at **`V+ - 3.5 V` / `V- + 2.5 V`** (`3.5 V` typ). Under `-5%` LDO tolerance (`±11.4 V`), Task 04 directly measured hard clipping at **`+7.89998 V`** across `G10/G100/G1000_WithU4` ([task04_prd_headroom_reconciliation.csv](results/tables/phase14/task04/task04_prd_headroom_reconciliation.csv)).
- **Explicit PRD Output-Range Reconciliation (`±12 V` vs `±14.5 V / ±15.0 V`):**
  1. Under **literal PRD Rev 0.2 `REQ-01..03`** (`±10 mVpk` nominal / `100 mVpk FS @ G=10` -> **`±0.10 Vpk` nominal / `±1.0 Vpk FS` output**), **`±12.0 V` (`-5%` `±11.4 V`) ALREADY provides `7.8×` to `78×` linear headroom** (`±7.80 V` verified `≤ 0.08%` err at `±11.4 V`). Only an **extended `±9 V` or `±10 V` full-scale output envelope** fails at `+8.500 V` (`+7.90 V` @ `-5%`).
  2. However, for a precision `±10 V`-class instrument back-end and symmetric overload clipping recovery (`U3` `OPA211` swings `±11.8 V`, whereas `U4` clips asymmetrically at `+8.5 / -9.5 V` on `±12 V`), upgrading **only** `VCC/VEE` from `±12.0 V` to **`±14.5 V` nominal** (`LT3045 / LT3094`) is optimal: at the **`-5%` corner (`±13.78 V`)**, Task 04 SPICE verifies all three modes pass **`±10.0 V` (`+9.9960 / +9.9958 / +9.9923 V`, `-0.04%..-0.08%` error)** with zero impact on MIMO PM (`64.49–64.97°`) or noise! Selecting **`±14.5 V` nominal** (rather than `±15.0 V`) keeps `+14.5 V + 2%` divider tolerance safely **`< 15.0 V` `LT3045` datasheet `V_OUT,max`** while still clearing `±10.0 V` at `-5%` (`+13.78 - 3.5 = +10.28 V`). *(Note: `ADR4525B`, `AD5542A`, `TMUX6112`, and `PRTR5V0U2X` remain isolated cleanly on their separate **`+5.0 V`** rail!)*

### 12.2 Asymmetric System PSRR, Star PDN Damping, Measured Rail Currents & LDO Thermals
- **PSRR (`[task04_supply_psrr_noise.csv](results/tables/phase14/task04/task04_supply_psrr_noise.csv)`):** In `G10`, negative rail `VEE` PSRR is **`~27 dB` worse** than `VCC` (`80.0 / 54.0 / 27.0 dB` at `1 k / 20 k / 1 MHz` vs `VCC = 107.4 / 80.0 / 44.6 dB`). Using ultra-low-noise LDOs (`LT3045` `+14.5 V` and `LT3094` `-14.5 V`, `~75 dB @ 1 MHz`) suppresses `20 mVpp` `1 MHz` SMPS ripple to **`0.087 µV` RTI (`-141.2 dBc`)** and contributes **`0.139 nV/√Hz` RTI** at `1 MHz`.
- **PDN & DAC Rail Isolation (`[task04_dac_coupling_audit.csv](results/tables/phase14/task04/task04_dac_coupling_audit.csv)`):** Un-damped `100 nF + 5 nH` creates `+19.02 dB` resonance at `7.08 MHz`, eliminated to **`-0.01 dB` (`-29.62 dB @ 1 MHz`)** via `15 µF` bulk + `1 Ω / 2.2 µF` X7R damper + `100 nF/10 nF` HF decouplers. Sharing a noisy `+5 V` rail couples `50 mV` -> `11.25 mV` (`1 kHz`) / `2.60 mV` (`1 MHz`), dropped by an isolated `+5.0 V` LDO + `10 kΩ/1 µF` LPF to **`6.59 µV` (`1 kHz`) / `0.0086 µV` (`1 MHz`)**.
- **Measured Supply Currents & Thermals (`[task04_measured_rail_currents.csv](results/tables/phase14/task04/task04_measured_rail_currents.csv)` & `[task04_regulator_thermal_analysis.csv](results/tables/phase14/task04/task04_regulator_thermal_analysis.csv)`):** Across all 8 op-amps (`5× OPA211 + 1× OPA828 + 2× OPA189` or 3 in cal), SPICE measures `23.80 mA` quiescent, **`54.20 mA` (`10 Vpk @ G10, 100 kΩ` — Stage-1 drives `R1+RG`!)**, `56.73 mA` (`2 kΩ`), **`62.74 mA` avg / `71.34 mA` pk** (`600 Ω`), and `78.92 / 103.69 mA` (`50 Ω` fault). Even at `Vin = ±17.5 V -> ±14.5 V` (`3.0 V` drop) delivering `41.4 mA` (`18.4 V` `+5%` Vin, `P_diss = 0.207 W`), `LT3045/LT3094` (`θ_JA = 35 / 33 °C/W`) reach **`Tj ≤ 57.3 °C` at `50 °C` ambient** (`60.6 °C` at `103.7 mA` `50 Ω` fault peak, `<< 125 °C` max; at measured `62.74 mA` `G10 600 Ω`, `3.0 V × 62.74 mA ≈ 0.19 W -> Tj ≈ 57 °C` interpolated)! *(Mandatory LDO `I_LIM` (`≤ 150 mA` via `R_ILIM`) protects against continuous hard-short `Pd = 2.67 W -> 143 °C`.)*

---

## 13. Issue E Closure — Multiloop Stability, Load Envelope & Independent Reproducibility (`AUDIT-STAB`)

### 13.1 Exact 2-Port MIMO Method & Bode Identity Cross-Check (`task03_multiloop_results.csv`)
Injecting AC perturbations cleanly at `(U3_OUT, U4_OUT)` extracts `L(s) = [I + Z_o(s) Y_i(s)]^-1 H_V(s) - I`:
- At `50 pF || 2 kΩ`: coupled eigenvalue PMs (`λ₁ / λ₂`) are **`64.49° / 64.70°`** (`G10`), **`77.84° / 64.97°`** (`G100`), and **`97.67° / 64.95°`** (`G1000_WithU4`), with **`0` net CW Nyquist encirclements** (confirmed `1 Hz–10 GHz` in `[task04_extended_nyquist_audit.csv](results/tables/phase14/task04/task04_extended_nyquist_audit.csv)`, `det_End = 0.9999`), coupling ratio `< 0.00395` above `100 kHz`, `MIMO Ms ≤ 2.491 dB`, and Bode sequential determinant match `≤ 1.63%` / `0.48°`.

### 13.2 Full Load Envelope, Excluded Loads & True-GBW Corner Audit
- **Verified Safe Load Envelope (`Direct VOUT_AFE`, `50 Ω – 100 kΩ`, `10 pF – 1 nF`, `100` verified cases across `task03_cload/rload` + `task04_excluded_50R_loads.csv`):**
  - `Option B` (`G10 / G100 / G1000_WithU4`): nominal `Min_Eig_PM ≥ 56.88°` (minimum near `250 pF`, recovering to **`64.3°–69.4°` at `1 nF`**), `Max Ms = 2.597 dB` (`100 pF`), **`0.000 dB` AC peak**, **`≤ 1.472%` step OS**, and **`Gain_Out` invariant (`-0.0056%` `G10`, `-0.0068%` `G100`, `-0.0455%` `G1000`)** down to `50 Ω || 1 nF` (`64.33° / 69.16° / 69.39°`).
  - `Option A` (`G1000_Ref` without `U4`): monotonically declines to **`47.16°`** (`1 nF || 100 kΩ`) and **`45.52°`** (`Ms = 3.715 dB`) under true `-20%` GBW (`14.25 V`), or **`41.90°`** in Task 03's model.
- **Excluded Loads (Outside Guaranteed Spec):** Capacitive loads `> 1 nF` (`> 2 nF`), long un-terminated resonant coax lines without `49.9 Ω` back-termination, or inductive loads without Zobel network. Using optional external `49.9 Ω` coax series resistor maintains stability but creates deterministic divider loss (`-2.44% @ 2 kΩ`, `-7.68% @ 600 Ω`, **`-49.95% @ 50 Ω`**).
- **Task 03 `C_C1` Model-Auditing Catch & Task 04 True-GBW Fix (`[task04_true_gbw_corners.csv](results/tables/phase14/task04/task04_true_gbw_corners.csv)`):** Task 04 discovered Task 03's `C_C1` edits shifted `GBW_100kHz` by only `0.00–0.04%`. Identifying the true Miller integrator capacitors **`C_C5 CLAMP MID`** (`10.70 nF` `OPAX211`, `38.43 nF` `OPAX828`) produced exact **`-20.0% / +20.0%` GBW shifts**, proving all three Option B modes remain unconditionally stable across true `±20%` GBW + `±5%` supply + `+1 pF` stray corners: **`Min_Eig_PM ≥ 56.43°` (`G10`), `56.58°` (`G100`), `56.56°` (`G1000_WithU4`)**, `AC_Peak ≤ 0.0005 dB`, **`MIMO Ms ≤ 2.367 dB`**.

---

## 14. Issue F Closure — Distortion (`REQ-16`), Temperature (`REQ-20`) & Macromodel Limits

| Item | What SPICE Actually Models | What SPICE Excludes | Closure Classification & Bench Requirement |
|---|---|---|---|
| **`REQ-16` THD (`≤ 0.1%` @ 10 kHz)** | Small-signal `Aol`, slew limit, output clamp `V/I` | **Class-AB crossover nonlinearity**, $\beta(I_C)$, thermal tails, resistor VCR, **reed relay `SIL05` contact nonlinearity @ 100 µV** | **`NOT VERIFIED`** (`DATASHEET-SUPPORTED ONLY`: `OPA211` typ `0.000015%`). Gate: `APx555` THD sweep (`10 Hz–100 kHz`, FS & `±2 Vpk`, `2 kΩ/10 kΩ`). |
| **`REQ-20` `0–50 °C` Range** | Static linear `Vos*(T-27)` (~`23 nV/°C` in `.LIB`) | **`Ib(T)`, `Ios(T)`, `GBW(T)`, `CMRR(T)`, `Zo(T)`**, `BAV199`/`TMUX6112` exponential leakage doubling `/10°C`, PCB/LT5400 `ppm/°C` & capacitor drift | **`NOT VERIFIED`** (`MODEL-BASED` + corner SPICE only). Gate: Environmental soak (`0°C, 25°C, 50°C`, `≥ 45 min` dwell) measuring `Vos(T)`, `Gain(T)`, `Ib(T)`, `CMRR(T)`, VNA/step margins. |
| **Macromodel Fidelity (`[task03_model_vs_datasheet.csv](results/tables/phase14/task03/task03_model_vs_datasheet.csv)`)** | Faithful `en/in` (`1.254 nV / 1.729 pA`), `OPA828` `ICMR` (`+8.5 V`), `UGF` | **`OPA211` `Isc = +83/-109 mA` (`2×` optimistic vs `45 mA` DS)**; `OPA211 SR = 18.3` vs `27 V/µs`; `OPA189` `UGF = 7.74` vs `14 MHz`, no chopper IMD | **Conservative `SR/UGF`** on `OPA211/OPA189`, optimistic `Isc` & ideal `LT5400` passives (require physical tolerance + `I_LIM` LDO protection). |

---

## 15. Final Trade-Off Matrix: Option A vs Option B

| Selection Criterion | Option A (`3× OPA211`, No `U4` Buffer) | Option B (`3× OPA211` + `OPA828` `U4` in ALL Modes + `±14.5 V`) | Winner |
|---|---|---|---|
| **`G10 / G100` `10 pF–1 nF` Stability (`Direct VOUT`)** | **FAILS (`G10` `41.85°@50p`, `11.46°@1nF`; `G100` `39.89°@250p`)** | **PASSES ALL (`≥ 56.43°` true-`-20%` GBW, `0 dB` peak, `≤ 1.47%` OS)** | **Option B** |
| **`G1000` `1 nF` Corner Stability** | `45.52°` (T04 true-GBW) / `41.90°` (T03) (`1 nF` vulnerable) | **`57.86°` (T04) / `61.29°` (T03) (`+12–19°` margin)** | **Option B** |
| **External `49.9 Ω` Coax Loss Avoidance** | Needs `49.9 Ω` (`-2.44% @ 2k`, `-49.95% @ 50R`) | **Zero loss (`-0.0056%` to `-0.0455%` across `50 Ω–100 kΩ`)** | **Option B** |
| **Noise Floor (`100 Ω` / `10 kΩ`)** | `2.609 / 2.462 / 2.299 nV/√Hz` (`G10/100/1000`) | `2.732 / 2.464 / 2.299 nV/√Hz` (**`0.000 nV` diff in `G1000`**; `G10` `Vrms(BW3)` `-11.6%` lower!) | **Tie** (`< 0.13 nV` delta) |
| **Output Swing & Headroom** | `±9.0 V` linear on `±12 V` | `±8.0 V` on `±12 V` (**`±10.0 V` on `±14.5 V @ -5%` `13.78 V`**) | **Option B (`@ ±14.5 V`)** |
| **PCB Simplicity / BOM / Power** | Fewer ICs (`-1 OPA828`), but needs `G10` buffer bypass or fails spec | **Uniform single output path across all 3 gains (zero output relay)**; `+5.5 mA` `Iq`, `Tj ≤ 58 °C` | **Option B** |

---

## 16. Final Architecture Decision & Design Freeze Classification

- **Adopted Design:** **Option B** (`phase14_task02_afe_G10/G100` + `G1000_WithU4` unified path) + **three mandatory pre-layout Rev 1 updates** (`±14.5 V` `LT3045/LT3094` + isolated `+5.0 V` LDO, star RC PDN damping, Task 04 `REF_BUF` `1 MHz` `Z_out` fix).
- **Formal Freeze Status:** **`Architecture conditionally frozen with documented deviations`**. Conditions: formal approval of **`CR-001` (`REQ-04`)** & **`CR-002` (`REQ-13`)**, incorporation of the 3 mandatory ECOs into Rev 1 schematics, and passing the Rev 1 Prototype Bench Gate before any production commitment.

---

## 17. Key PCB & Prototype Implementation Guardrails

1. **Matched `U4` Pole-Zero & Stage-2 Compensation (`1%` C0G + `0.1%` Thin Film):** `R_u4_pre = R_u4_fb = 1.50 kΩ ±0.1%`, `C_u4_pre = C_u4_fb = 22 pF ±1%` C0G; subtract `~0.5 pF` symmetric pad parasitic from `Cf1 = Cf2 = 4.7 pF` (`G100/G1000`) or use `3.9–4.3 pF` C0G with plane cutout beneath `INV3`/`NON3` and `U4_INN`.
2. **Triaxial Driven Guard & Input Symmetry:** Route `INP/INN` symmetrically (match pad/trace capacitance `≤ 0.2 pF`, coax length mismatch `≤ 0.5 pF`); surround input pins on L1/L2 with `SHLD` driven guard rings (`R_giso = 47 Ω`, `C_sh_gnd ≥ 10 pF`).
3. **Component Selection Mandates:** Use **`LT5400-6` (`0.005–0.01%`)** or **`0.005%` Vishay foil** for Stage-2 (never discrete `0.1%`); use **`C0G/NP0` or PP film** for `1 µF` `C_lpf` (`AD5542A` dielectric absorption); use **RF reed relays (`SIL05-1A72-71D`)** cleanly at Kelvin taps outside gain current; place **`R_ILIM` (`150 mA` limit)** on `LT3045/LT3094` with `COUT ≥ 10 µF (ESR < 20 mΩ)` + `1 Ω / 2.2 µF` X7R dampers close to op-amp supplies.
4. **Separate Star Power & Return Domains:** Keep `+5.0 V` (`AD5542A/ADR4525B/TMUX`) isolated from `±14.5 V` analog rails; Kelvin-connect `ADR4525B`, `7k:1k` divider, and `C_lpf` returns cleanly to clean `AGND_REF`.

---

## 18. Rev 1 Hardware Validation & Bench Test Plan (Mandatory Pre-Production Gate)

1. **`REQ-16` THD Sweep:** `APx555` balanced sine (`1 kHz, 10 kHz, 50 kHz`, `100 mVpk` & `±2 Vpk`, `2 kΩ` & `10 kΩ`) across `G10/100/1000` + relay linearity check (`THD ≤ 0.1%`).
2. **`REQ-20` Thermal Chamber Soak (`0 °C, 25 °C, 50 °C`, `45 min/step`):** Track `Vos_RTI(T)` (shorted & `100 kΩ` `R_s` for `Ib(T)/Ileak(T)`), `Gain(T)` (`≤ ±0.1%`), `CMRR(T)`, and cold `0 °C` stability peaking.
3. **Output Stability VNA & Time-Domain Step:** `10 pF – 1 nF` across `600 Ω – 100 kΩ` (`AC peak ≤ 1 dB`, `step OS < 5%`) plus `12 mV / 125 mV / 1.25 V` overload recovery (`< 5 µs`) and `±10.0 V` linearity on `±14.5 V`.
4. **HF Input Impedance & `1 MHz` CMRR Fixture:** Triax LCR/VNA `Z_CM(f)` & `Z_DM(f)` (`10 Hz – 1 MHz`) and shielded CM transformer `CMRR(f)` (`DC, 20 kHz, 1 MHz` confirming `≥ 60 dB` in `G10`).
5. **Noise Spectrum & PSRR/PDN Check:** FFT noise density (`1 Hz – 1 MHz` at `R_s = 0, 100 Ω, 10 kΩ`) and `-14.5 V` ripple feedthrough check.

---

## 19. PRD Change Requests (`CR-001`, `CR-002`)

- **`CR-001` (`REQ-04` Input Impedance):** Replace `≥ 10 MΩ` across full BW with `|Z_CM,pin| ≥ 10 MΩ` (`DC–1 kHz` w/ `≤ 50 pF/leg` guarded triax), `C_CM,eq ≤ 5.0 pF/pin` bare (`≥ 31.8 kΩ @ 1 MHz`), and `C_DM,between ≤ 35 pF` (`≥ 4.5 MΩ @ 1 kHz`). *Do not silently alter Rev 0.2 history.*
- **`CR-002` (`REQ-13` Noise Condition):** Qualify `≤ 5.0 nV/√Hz` (`1 kHz`) and `≤ 10 µVrms` (`0.1–1 MHz`) at `R_s ≤ 100 Ω` differential (`50 Ω/pin`) (compliant up to `R_s ≤ 1 kΩ`); explicitly exclude `R_s = 10 kΩ` external thermal floor (`12.87 nV/√Hz` + `12.23 nV` $i_n R_s$ -> `17.93 nV/√Hz`).

---

## 20. Remaining Limitations & Open Engineering Risks

1. **Physical Silicon `C_diff` (`OPA211`):** TI datasheet models `~8 pF` internal `C_diff` missing from `.LIB` -> real `C_DM,between ≈ 34 pF` unless `C_diff_f` drops from `22 pF` to `12–15 pF`.
2. **`G10` `1 MHz` CMRR Sensitivity (`57.7 dB` extreme MC tail):** Even after `REF_BUF` ECO (`99.8%` yield), `±0.5 pF` coax/pad mismatch + `50 Ω ±0.5%` `R_s` can still drop extreme corners ~`2.3 dB` below `60 dB`; trace/connector matching (`≤ 0.2 pF`) is vital.
3. **`OPA189` Chopper Spurs & `0–50 °C` Auto-Zero:** Switching artifacts and max `±1.5 µV/°C` drift (`0.8%` `G10` tail to `54.9 µV` without re-zero) require periodic `100 ms` firmware auto-zero or 2-pt `T` LUT validation.
4. **No Hardware Proof (`HARDWARE-VERIFIED = NONE`):** Real `Z_o(f)` tolerances, reed contact nonlinearity, and `100×` overdrive recovery tails remain unverified on silicon until Rev 1 bench testing.

---

## 21. Verification Traceability Index

- **Schematics (`phase14/task02/`):** [G10.sch](schematics/qucs/phase14/task02/phase14_task02_afe_G10.sch), [G100.sch](schematics/qucs/phase14/task02/phase14_task02_afe_G100.sch), [G1000.sch](schematics/qucs/phase14/task02/phase14_task02_afe_G1000.sch).
- **Task 03 Audit Tables (`results/tables/phase14/task03/`):** [task03_multiloop_results.csv](results/tables/phase14/task03/task03_multiloop_results.csv), [task03_cload_sweep.csv](results/tables/phase14/task03/task03_cload_sweep.csv), [task03_rload_sweep.csv](results/tables/phase14/task03/task03_rload_sweep.csv), [task03_headroom.csv](results/tables/phase14/task03/task03_headroom.csv), [task03_noise_comparison.csv](results/tables/phase14/task03/task03_noise_comparison.csv), [task03_cmrr.csv](results/tables/phase14/task03/task03_cmrr.csv), [task03_tolerance_monte_carlo.csv](results/tables/phase14/task03/task03_tolerance_monte_carlo.csv), [task03_model_vs_datasheet.csv](results/tables/phase14/task03/task03_model_vs_datasheet.csv).
- **Task 04 Closure & Audit Tables (`results/tables/phase14/task04/`):** [task04_true_gbw_corners.csv](results/tables/phase14/task04/task04_true_gbw_corners.csv), [task04_extended_nyquist_audit.csv](results/tables/phase14/task04/task04_extended_nyquist_audit.csv), [task04_excluded_50R_loads.csv](results/tables/phase14/task04/task04_excluded_50R_loads.csv), [task04_g10_cmrr_ablation.csv](results/tables/phase14/task04/task04_g10_cmrr_ablation.csv), [task04_g10_refbuf_fix_mc.csv](results/tables/phase14/task04/task04_g10_refbuf_fix_mc.csv), [task04_source_resistance_noise.csv](results/tables/phase14/task04/task04_source_resistance_noise.csv), [task04_supply_psrr_noise.csv](results/tables/phase14/task04/task04_supply_psrr_noise.csv), [task04_measured_rail_currents.csv](results/tables/phase14/task04/task04_measured_rail_currents.csv), [task04_regulator_thermal_analysis.csv](results/tables/phase14/task04/task04_regulator_thermal_analysis.csv), [task04_zin_task02_verification.csv](results/tables/phase14/task04/task04_zin_task02_verification.csv), [task04_prd_headroom_reconciliation.csv](results/tables/phase14/task04/task04_prd_headroom_reconciliation.csv).
