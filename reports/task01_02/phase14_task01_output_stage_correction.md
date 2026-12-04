# AFE-PRD-001 — Phase 14 Task 01: Rev 1 Output-Stage Topology Correction & Independent Verification

**Project:** AFE-PRD-001 Wideband Precision Differential Analog Front End  
**Revision:** Rev 1.1 (`phase14_rev1_afe_G10 / G100 / G1000`)  
**Scope:** Independent audit, schematic recovery, correction, netlist export, and complete verification of the Stage-2 `22 Ω` in-loop dual-feedback output isolation topology and external `49.9 Ω` coax isolation resistor.  
**Historical Preservation:** All Phase 1–13 schematics, netlists, scripts, tables, and reports were preserved untouched. All Phase 14 deliverables reside strictly in `schematics/qucs/phase14/`, `simulations/phase14/task01/`, `scripts/phase14/`, `results/tables/phase14/`, `results/plots/phase14/`, and `reports/phase14/`.

---

## 1. Executive Summary & Honest Verdict

An independent inspection of the Phase 13 Rev 1 Qucs-S schematics (`phase13_rev1_afe_G10.sch`, `G100.sch`, `G1000.sch`) confirmed that they **did not** implement the output-isolation topology claimed in the Phase 13 stability report: `XU3` connected directly to `VOUT`, `Rf1` and `Cf1` both returned to `VOUT`, `R_out_iso = 22 Ω` was absent, and `Cf1/Cf2` remained `15 pF / 2.2 pF / 0 pF` rather than the Phase 13 tested `15 pF / 4.7 pF / 4.7 pF`. Additionally, Qucs-S schematic re-export exposed a latent Phase 12/13 wire-routing collision in the `AD5542A` calibration buffer block (`U_REFBUF` colliding with `VEE` and `GND`; `U_CAL` colliding with `VEE`), which caused Qucs-S CLI netlist export to non-deterministically short `VREF_BUF` to `VEE` and `0`.

The exact Phase 13 tested `22 Ω` in-loop dual-feedback topology was recovered verbatim from `scripts/phase13/phase13_audit3_4_5_cal_pcb_noise_cmrr.py`, `simulations/phase13/audit345/oiso_G10_50.cir`, and `results/tables/phase13/output_isolation_mitigation.csv`, implemented in the three new Phase 14 schematics (`schematics/qucs/phase14/`), exported via `qucs-s.exe -n --ngspice`, and verified across DC operating point, AC bandwidth/peaking, bidirectional Middlebrook loop gain, transient step (`tr = 5 ns`), noise, calibration headroom (`±312.5 mV`), `1 MHz` CMRR asymmetry, full `C_load` sweep (`10..1000 pF`), and full `R_load` sweep (`50..100 kΩ`).

### Honest Engineering Verdict by Gain Mode

> [!WARNING]
> **Critical Correction to Phase 13 Claims:** Applying exact bidirectional Middlebrook injection (`1/(M1 + M2) - 1`) on the integrated AFE proves that Phase 13's isolated `L_brk` voltage-only loop break (`68.5° → 90.6°` across `50–1000 pF`) artificially inflated `PM` by ignoring op-amp output impedance (`Z_o`) loading against `22 Ω || C_load`. Furthermore, the `22 Ω` dual-feedback topology **alone** cannot stabilize `G=10` or `G=100` across `10–1000 pF`; **external `49.9 Ω` coax isolation outside the feedback loop is required** for wideband capacitive immunity, while `VOUT_COAX` suffers a resistive divider gain drop of `R_load / (R_load + 49.9 Ω)`.

| Mode | Gain (`V/V`) | `Cf1=Cf2` | Config 1: `22 Ω` In-Loop Alone (`@ 2 kΩ \|\| 50 pF`) | Config 1 `C_load` Pass (`PM ≥ 45°`, Peak ≤ 1 dB) | Config 2: `22 Ω + 49.9 Ω` Coax `C_load` Pass | Overall Mode Verdict |
|---|---:|---:|---|---|---|---|
| **G10** | 10 | 15.0 pF | `Gain = 9.9994 V/V`, `BW = 4.437 MHz`, `PM = 41.85°` (**< 45°**), `Peak = 0.0 dB`, `OS = 0.032%` | **10 pF only** (`58.03°`). Fails `50–1000 pF` (`PM = 41.85° → 11.46°`, `+5.96 dB / 18.48% OS` @ 1 nF) | `10, 50, 75, 250, 500, 1000 pF` (`45.36°–58.37°`). **Minor dip to `44.78°` at 100 pF** (`0.0 dB`, `0.042% OS`) | **PARTIAL** (fails strict `45°` PM @ 50 pF without `49.9 Ω`; `49.9 Ω` coax recovers `47.52° @ 50 pF`, slight `0.22°` dip below `45°` @ 100 pF, `-2.44%` @ `VOUT_COAX`) |
| **G100** | 100 | 4.7 pF | `Gain = 99.993 V/V`, `BW = 3.523 MHz`, `PM = 67.41°`, `Peak = 0.0 dB`, `OS = 0.001%` | **10–100 pF** (`76.67° → 56.70°`). Fails `250–1000 pF` (`PM = 39.89° → 32.71°`, `+1.66 dB / 18.42% OS` @ 1 nF) | **All `10–1000 pF`** (`61.62°–76.78°`, `0.0 dB` peak, `≤ 0.438% OS` @ `VOUT_COAX`) | **PARTIAL** (**PASS** at baseline `50 pF` and **PASS** `10–1000 pF` with `49.9 Ω` coax; **FAIL** `250–1000 pF` with `22 Ω` alone) |
| **G1000** | 1000 | 4.7 pF | `Gain = 999.54 V/V`, `BW = 817.38 kHz`, `PM = 90.95°`, `Peak = 0.0 dB`, `OS = 0.000%` | **All `10–1000 pF`** (`97.28° → 48.14°`, `0.0 dB` peak, `0.000% OS`) | **All `10–1000 pF`** (`82.31°–97.35°`, `0.0 dB` peak, `0.000% OS`) | **PASS** (meets stability, peaking, and gain specs across `10–1000 pF` in both Config 1 & Config 2; `-2.48%` divider drop @ `VOUT_COAX` if `49.9 Ω` used with `2 kΩ` load) |

---

## 2. Deliverable 1 & 2 — Topology Recovery, Schematic Audit, and Netlist Corrections

### 2.1 Side-by-Side Output Stage Comparison

| Circuit Feature | Phase 13 Uploaded Schematics (`phase13_rev1_afe_*.sch`) | Phase 13 Tested Standalone Stage-2 (`oiso_*.cir` & Script 3) | Phase 14 Corrected Schematics (`phase14_rev1_afe_*.sch`) |
|---|---|---|---|
| **XU3 Output Pin Node** | `VOUT` (direct connection) | `vo_cl` (distinct op-amp pin) | `U3_OUT` (distinct op-amp pin) |
| **`R_out_iso` (`22 Ω`)** | **Absent** (`0 Ω` short) | `R_iso_cl vo_cl out_ext 22` | `R_out_iso U3_OUT VOUT 22` |
| **Global DC Feedback `Rf1`** | `INV3 ↔ VOUT` (`1k / 5k / 5k`) | `out_ext ↔ inv_cl` (`1k / 5k / 5k`) | `INV3 ↔ VOUT` (`1k / 5k / 5k`, senses post-22 Ω node) |
| **Local HF Feedback `Cf1`** | `INV3 ↔ VOUT` (`G10, G100`; absent `G1000`) | `vo_cl ↔ inv_cl` (pre-22 Ω pin) | `INV3 ↔ U3_OUT` (pre-22 Ω pin, local HF loop) |
| **Non-Inverting Match `Cf2`** | `NON3 ↔ REF_BUF` (`G10, G100`; absent `G1000`) | `non_cl ↔ ref_buf` | `NON3 ↔ REF_BUF` (explicitly populated in all 3 modes) |
| **Compensation Values (`Cf1 = Cf2`)** | `15 pF` (`G10`), `2.2 pF` (`G100`), `0 pF` (`G1000`) | `15 pF` (`G10`), `4.7 pF` (`G100`), `4.7 pF` (`G1000`) | `15 pF` (`G10`), `4.7 pF` (`G100`), `4.7 pF` (`G1000`) |
| **Stage-1 Gain Ladder & Stage-2 R's** | `499 / 21.0105 / 10.5053 Ω`, `2k:1k / 1k:5k / 500:5k` | N/A (isolated Stage-2) | **Preserved verbatim** |
| **Cal Buffer Schematic Routing** | Latent wire overlaps at `VEE (230,-10)/(920,10)` & `GND (360,-30)` | Ideal test bench | **Cleaned in Phase 14 `.sch`** (offset loops to `y=20/25`, verified `VREF_BUF` & `REF_BUF`) |

### 2.2 Recovered Exact Phase 14 Qucs-S Exported SPICE Netlist Snippets

All three Phase 14 schematics export cleanly via `qucs-s.exe -n --ngspice` with zero floating `_net*` nodes, clean `±12 V` rails, intact `U_REFBUF`/`U_CAL` nodes (`VREF_BUF` / `REF_BUF`), and zero ngspice convergence/abort errors (`scripts/phase14/phase14_build_schematics.py`):

- **`phase14_rev1_afe_G10.cir`:** `Cf2 NON3 REF_BUF 15P`, `Cf1 INV3 U3_OUT 15P`, `Rf1 INV3 VOUT 1K`, `XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap`, `R_out_iso U3_OUT VOUT 22`, `Rload 0 VOUT 2K`, `Cload 0 VOUT 50P`
- **`phase14_rev1_afe_G100.cir`:** `Cf2 NON3 REF_BUF 4.7P`, `Cf1 INV3 U3_OUT 4.7P`, `Rf1 INV3 VOUT 5K`, `XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap`, `R_out_iso U3_OUT VOUT 22`, `Rload 0 VOUT 2K`, `Cload 0 VOUT 50P`
- **`phase14_rev1_afe_G1000.cir`:** `Cf2 NON3 REF_BUF 4.7P`, `Cf1 INV3 U3_OUT 4.7P`, `Rf1 INV3 VOUT 5K`, `XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap`, `R_out_iso U3_OUT VOUT 22`, `Rload 0 VOUT 2K`, `Cload 0 VOUT 50P`

---

## 3. Deliverable 3 — Loop Analysis, `Cf` Selection, `1 MHz CMRR`, and `22 Ω` vs `49.9 Ω` Separation

### 3.1 Why Integrated G10 PM Differs From Phase 13 (`L_brk` Method Artifact + Stage-1 Loading)

Testing both loop-injection methods directly (`phase14_g10_pm_reconciliation.csv`) reveals why Phase 13 reported `PM = 68.5° → 90.6°` for `G10` even when `C_load = 1000 pF` exhibited **`+14.01 dB`** AC peaking:

| `C_load` | Phase 13 Isolated Stage-2 (`L_brk` V-only) | Isolated Stage-2 Exact Bidir MB | Phase 14 Integrated AFE Exact Bidir MB | Closed-Loop AC Peak (Phase 14) |
|---:|---:|---:|---:|---:|
| **50 pF** | `68.50°` (`24.22 MHz`) | `45.39°` (`22.09 MHz`) | **`41.85°`** (`22.40 MHz`) | `0.000 dB` (`0.032%` OS) |
| **500 pF** | `79.48°` (`18.65 MHz`) | `12.40°` (`11.73 MHz`) | **`11.46°`** (`11.80 MHz`) | `+1.508 dB` (`7.462%` OS) |
| **1000 pF** | `90.59°` (`20.29 MHz`) | `16.67°` (`8.92 MHz`) | **`16.37°`** (`8.96 MHz`) | `+5.961 dB` (`18.482%` OS) |

1. **Voltage-only `L_brk` error (`23°–74°` optimism):** Inside `OPAX211`, the open-loop output impedance `Z_o` is comparable to `22 Ω || (1 / jω C_load)` at `10–25 MHz`. Breaking only with voltage (`T_v`) omits the current-ratio term `T_i` and fails completely once `C_load` loads `U3_OUT`. Exact bidirectional Middlebrook (`T = 1/(M1 + M2) - 1` with radian phase unwrapping) removes the error and agrees quantitatively with closed-loop peaking and transient ringing.
2. **Stage-1 source impedance loading (`-3.5°`):** Real `XU1/XU2` output impedance rising at `10–22 MHz` reduces integrated `G10` `PM` by an extra `3.5°` relative to an ideal `0 Ω` Stage-1 source (`45.39° → 41.85°` @ 50 pF).
3. **Why baseline `50 pF` closed-loop AC stays flat despite `PM = 41.85°`:** Stage-1's `-3 dB` rolloff (`4.44 MHz`) attenuates fast edges before they reach Stage-2's `22.4 MHz` resonance (`G10`), masking low `PM` until `C_load ≥ 500 pF` pulls the resonant peak down into the `8.5–11.6 MHz` range.

### 3.2 `Cf1/Cf2` Effect on Bandwidth and Ideal-Resistor `1 MHz CMRR` Asymmetry

In the dual-feedback topology, `Rf1` connects to post-22 Ω `VOUT` while `Cf1` connects to pre-22 Ω `U3_OUT`, whereas `Rf2` and `Cf2` both connect to `REF_BUF`. Measuring common-mode feedthrough with ideal resistors isolates this topological asymmetry (`phase14_cmrr_asymmetry_check.csv`):

| Mode | `Cf1=Cf2` | `P13 CMRR 1 kHz` | `P14 CMRR 1 kHz` | `P13 CMRR 20 kHz` | `P14 CMRR 20 kHz` | `P13 CMRR 1 MHz` | `P14 CMRR 1 MHz` | `Δ 1 MHz` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **G10** | 15.0 pF | 139.67 dB | 137.29 dB | 115.72 dB | 113.14 dB | 58.23 dB | **57.66 dB** | **-0.57 dB** |
| **G100** | 4.7 pF | 144.28 dB | 144.16 dB | 148.08 dB | 134.45 dB | 83.70 dB | **82.51 dB** | **-1.19 dB** |
| **G1000** | 4.7 pF | 158.26 dB | 158.19 dB | 164.38 dB | 150.88 dB | 102.52 dB | **100.89 dB** | **-1.63 dB** |

- Changing `G1000` `Cf` from `0 pF → 4.7 pF` creates a Stage-2 feedback pole at `1/(2π·5 kΩ·4.7 pF) = 6.77 MHz`, well above Stage-1's `817 kHz` `-3 dB` pole, preserving full bandwidth. Changing `G100` `Cf` from `2.2 pF → 4.7 pF` sets the Stage-2 pole at `6.77 MHz`, leaving combined `-3 dB` bandwidth at **`3.523 MHz`** (`±0.5 dB` flatness = `1.400 MHz`).
- The `22 Ω` split introduces at most **`-0.57 to -1.63 dB`** ideal-resistor CMRR loss at `1 MHz` (well below real-world `0.01%` resistor-mismatch limits).

---

## 4. Deliverable 4 — Output Voltage Measurement Reference Point (`VOUT_AFE` vs `VOUT_COAX`)

1. **Internal AFE Port (`VOUT_AFE` / schematic node `VOUT`):** Node after `R_out_iso = 22 Ω` where global feedback `Rf1` senses voltage. Because `R_out_iso` is inside the DC feedback loop, `VOUT_AFE` maintains **exact DC closed-loop gain (`-0.0058%` to `-0.046%` error across `50 Ω – 100 kΩ` loads)**.
2. **External Coax-Isolated Port (`VOUT_COAX`, Config 2 only):** Node after an external **`R_coax_term = 49.9 Ω`** resistor placed *outside* the feedback loop (`VOUT_AFE → 49.9 Ω → VOUT_COAX → R_load || C_load`). Because `49.9 Ω` is outside the loop, **`VOUT_COAX` acts as a resistive voltage divider**:

$$V_{\text{OUT\_COAX}} = V_{\text{OUT\_AFE}} \cdot \frac{R_{\text{load}}}{R_{\text{load}} + 49.9\ \Omega}$$

- **High-Z ADC / Scope input (`100 kΩ` / `1 MΩ`):** Attenuation is **`-0.056%`** (`100 kΩ`) or `~0.005%` (`1 MΩ`), negligible for instrumentation use.
- **Medium resistive load (`2 kΩ` standard):** Attenuation is **`-2.44%`** (`9.7560 V/V` on G10; `97.559 V/V` on G100; `975.21 V/V` on G1000).
- **Heavy / matched coax load (`600 Ω` / `50 Ω`):** Attenuation reaches **`-7.68%` (`600 Ω`)** and **`-49.95%` (`50 Ω`, `-6.0 dB` back-terminated coax)**.

---

## 5. Deliverable 5 — Complete Verification Results

### 5.1 Baseline Metrics (`R_load = 2 kΩ || C_load = 50 pF`, `±12 V` Analog Rails)

*(No `-180°` phase crossover occurred up to `200 MHz` in any mode; minimum loop phase in G10 @ 50 pF was `-138.39°` at `25.17 MHz`, recovering via the `Cf1` zero.)*

| Mode | Config / Node | `DC Gain` (`V/V`) | `Gain Err` (%) | `BW -3dB` (kHz) | `BW ±0.5dB` (kHz) | `AC Peak` (dB) | `UGF` (MHz) | `PM` (`°`) | `Step OS` (%) | `t_r (10–90%)` (ns) | `Settle 0.01%` (µs) | `en (1kHz)` (nV/√Hz) | `Cal Range` (mV) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **G10** | `22R` Alone (`VOUT_AFE`) | 9.99942 | -0.0058 | 4436.90 | 1763.43 | 0.000 | 22.400 | **41.85** | 0.032 | 79.62 | 2.367 | 2.609 | -312.48 / +312.52 |
| **G10** | `22R+49.9R` (`VOUT_AFE`) | 9.99942 | -0.0058 | 4436.90 | 1763.43 | 0.000 | 21.747 | **47.52** | 0.033 | 79.81 | 2.367 | 2.609 | -312.48 / +312.52 |
| **G10** | `22R+49.9R` (`VOUT_COAX`) | **9.75600** | **-2.4400** | 4269.55 | 1763.43 | 0.000 | 21.747 | **47.52** | 0.032 | 80.07 | 2.369 | 2.609 | — |
| **G100** | `22R` Alone (`VOUT_AFE`) | 99.99275 | -0.0073 | 3522.89 | 1400.16 | 0.000 | 12.869 | **67.41** | 0.001 | 97.65 | 0.467 | 2.462 | -312.47 / +312.53 |
| **G100** | `22R+49.9R` (`VOUT_AFE`) | 99.99276 | -0.0072 | 3522.89 | 1400.16 | 0.000 | 12.537 | **68.96** | 0.002 | 97.83 | 0.467 | 2.462 | -312.47 / +312.53 |
| **G100** | `22R+49.9R` (`VOUT_COAX`) | **97.55867** | **-2.4413** | 3522.89 | 1400.16 | 0.000 | 12.537 | **68.96** | 0.001 | 98.03 | 0.469 | 2.462 | — |
| **G1000** | `22R` Alone (`VOUT_AFE`) | 999.53754 | -0.0462 | 817.38 | 289.48 | 0.000 | 9.938 | **90.95** | 0.000 | 432.09 | 1.812 | 2.299 | -312.37 / +312.62 |
| **G1000** | `22R+49.9R` (`VOUT_AFE`) | 999.53769 | -0.0462 | 817.38 | 289.48 | 0.000 | 9.707 | **91.77** | 0.000 | 432.09 | 1.812 | 2.299 | -312.37 / +312.62 |
| **G1000** | `22R+49.9R` (`VOUT_COAX`) | **975.20629** | **-2.4794** | 817.38 | 289.48 | 0.000 | 9.707 | **91.77** | 0.000 | 432.13 | 1.814 | 2.299 | — |

### 5.2 Capacitive Load Sweep (`R_load = 2 kΩ`, `C_load = 10..1000 pF`): `22 Ω` Alone vs `22 Ω + 49.9 Ω` Coax

| Mode | `C_load` (pF) | `22R` Alone `PM` (`°`) | `22R` Alone `Peak` (dB) | `22R` Alone `OS` (%) | `22R` Stable | `22R+49.9R` `PM` (`°`) | `22R+49.9R` `Peak` AFE / COAX (dB) | `22R+49.9R` `OS` AFE / COAX (%) | `22R+49.9R` `BW3` COAX (kHz) | `22R+49.9R` Stable |
|---|---:|---:|---:|---:|:---:|---:|---|---|---:|:---:|
| **G10** | 10 | 58.03 | 0.000 | 0.024 | True | 58.37 | 0.000 / 0.000 | 0.024 / 0.024 | 4269.55 | True |
| **G10** | 50 | **41.85** | 0.000 | 0.032 | **False** | 47.52 | 0.000 / 0.000 | 0.033 / 0.032 | 4269.55 | True |
| **G10** | 75 | **34.89** | 0.000 | 0.040 | **False** | 45.36 | 0.000 / 0.000 | 0.039 / 0.037 | 4436.90 | True |
| **G10** | 100 | **29.67** | 0.000 | 0.058 | **False** | **44.78** | 0.000 / 0.000 | 0.045 / 0.042 | 4436.90 | **False** |
| **G10** | 250 | **15.41** | 0.000 | 1.539 | **False** | 48.89 | 0.000 / 0.000 | 0.119 / 0.083 | 4269.55 | True |
| **G10** | 500 | **11.46** | **+1.508** | **7.462** | **False** | 54.23 | 0.000 / 0.000 | 0.671 / 0.128 | 3804.46 | True |
| **G10** | 1000 | **16.37** | **+5.961** | **18.482** | **False** | 57.89 | 0.000 / 0.000 | 1.963 / 0.000 | 2691.67 | True |
| **G100** | 10 | 76.67 | 0.000 | 0.000 | True | 76.78 | 0.000 / 0.000 | 0.000 / 0.000 | 3522.89 | True |
| **G100** | 50 | 67.41 | 0.000 | 0.001 | True | 68.96 | 0.000 / 0.000 | 0.002 / 0.001 | 3522.89 | True |
| **G100** | 75 | 61.74 | 0.000 | 0.004 | True | 65.53 | 0.000 / 0.000 | 0.004 / 0.004 | 3522.89 | True |
| **G100** | 100 | 56.70 | 0.000 | 0.006 | True | 63.34 | 0.000 / 0.000 | 0.008 / 0.008 | 3660.97 | True |
| **G100** | 250 | **39.89** | 0.000 | 0.118 | **False** | 61.62 | 0.000 / 0.000 | 0.075 / 0.058 | 3660.97 | True |
| **G100** | 500 | **32.94** | 0.000 | 2.056 | **False** | 65.78 | 0.000 / 0.000 | 1.047 / 0.438 | 3390.02 | True |
| **G100** | 1000 | **32.71** | **+1.662** | **18.415** | **False** | 70.57 | 0.000 / 0.000 | 3.305 / 0.413 | 2590.15 | True |
| **G1000** | 10 | 97.28 | 0.000 | 0.000 | True | 97.35 | 0.000 / 0.000 | 0.000 / 0.000 | 817.38 | True |
| **G1000** | 50 | 90.95 | 0.000 | 0.000 | True | 91.77 | 0.000 / 0.000 | 0.000 / 0.000 | 817.38 | True |
| **G1000** | 75 | 86.62 | 0.000 | 0.000 | True | 88.79 | 0.000 / 0.000 | 0.000 / 0.000 | 817.38 | True |
| **G1000** | 100 | 82.38 | 0.000 | 0.000 | True | 86.53 | 0.000 / 0.000 | 0.000 / 0.000 | 817.38 | True |
| **G1000** | 250 | 65.41 | 0.000 | 0.000 | True | 82.31 | 0.000 / 0.000 | 0.000 / 0.000 | 817.38 | True |
| **G1000** | 500 | 55.22 | 0.000 | 0.000 | True | 83.96 | 0.000 / 0.000 | 0.000 / 0.000 | 817.38 | True |
| **G1000** | 1000 | 48.14 | 0.000 | 0.000 | True | 88.06 | 0.000 / 0.000 | 0.000 / 0.000 | 817.38 | True |

### 5.3 Resistive Load Sweep (`C_load = 50 pF`, `R_load = 50 Ω .. 100 kΩ`)

Full 42-row data is saved in [phase14_rload_sweep.csv](results/tables/phase14/phase14_rload_sweep.csv). Representative load regulation summary (`G10` shown; `G100/G1000` follow identical `R_load / (R_load + 49.9)` divider ratios with `-0.007%` / `-0.047%` baseline feedback loop error):

| `R_load` (Ω) | `22R` Alone `@VOUT_AFE` Gain (`V/V`) | `22R` Alone `Err` (%) | `22R+49.9R` `@VOUT_AFE` Gain (`V/V`) | `22R+49.9R` `@VOUT_AFE` `PM` (`°`) | `22R+49.9R` `@VOUT_COAX` Gain (`V/V`) | `22R+49.9R` `@VOUT_COAX` `Err` (%) |
|---:|---:|---:|---:|---:|---:|---:|
| **50** *(coax)* | — | — | 9.99926 | 60.01 | **5.00464** | **-49.9536%** |
| **600** | 9.99940 | -0.0060% | 9.99940 | 49.74 | **9.23164** | **-7.6836%** |
| **2,000** | 9.99942 | -0.0058% | 9.99942 | 47.52 | **9.75600** | **-2.4400%** |
| **10,000** | 9.99942 | -0.0058% | 9.99942 | 46.65 | **9.94977** | **-0.5023%** |
| **100,000** | 9.99942 | -0.0058% | 9.99942 | 46.44 | **9.99444** | **-0.0556%** |

### 5.4 Verification Plots

![Phase 14 Loop Margins vs Cload](results/plots/phase14/phase14_loop_margins_vs_cload.png)
![Phase 14 Step and AC Comparison](results/plots/phase14/phase14_step_and_ac_comparison.png)
![Phase 14 Rload and PM Reconciliation](results/plots/phase14/phase14_rload_and_pm_reconciliation.png)

---

## 6. Artifact Index

- **Phase 14 Schematics:**
  - [phase14_rev1_afe_G10.sch](schematics/qucs/phase14/phase14_rev1_afe_G10.sch)
  - [phase14_rev1_afe_G100.sch](schematics/qucs/phase14/phase14_rev1_afe_G100.sch)
  - [phase14_rev1_afe_G1000.sch](schematics/qucs/phase14/phase14_rev1_afe_G1000.sch)
- **Qucs-S Exported Netlists:**
  - [phase14_rev1_afe_G10.cir](simulations/phase14/task01/G10/phase14_rev1_afe_G10.cir)
  - [phase14_rev1_afe_G100.cir](simulations/phase14/task01/G100/phase14_rev1_afe_G100.cir)
  - [phase14_rev1_afe_G1000.cir](simulations/phase14/task01/G1000/phase14_rev1_afe_G1000.cir)
- **Verification Scripts:**
  - [phase14_build_schematics.py](scripts/phase14/phase14_build_schematics.py)
  - [phase14_verify_all.py](scripts/phase14/phase14_verify_all.py)
  - [phase14_suite_d_and_diagnose.py](scripts/phase14/phase14_suite_d_and_diagnose.py)
  - [phase14_plots.py](scripts/phase14/phase14_plots.py)
- **Verification Data Tables:**
  - [phase14_baseline_metrics.csv](results/tables/phase14/phase14_baseline_metrics.csv)
  - [phase14_cload_sweep.csv](results/tables/phase14/phase14_cload_sweep.csv)
  - [phase14_rload_sweep.csv](results/tables/phase14/phase14_rload_sweep.csv)
  - [phase14_coax_isolation_comparison.csv](results/tables/phase14/phase14_coax_isolation_comparison.csv)
  - [phase14_cmrr_asymmetry_check.csv](results/tables/phase14/phase14_cmrr_asymmetry_check.csv)
  - [phase14_vs_phase13_oiso_comparison.csv](results/tables/phase14/phase14_vs_phase13_oiso_comparison.csv)
  - [phase14_g10_pm_reconciliation.csv](results/tables/phase14/phase14_g10_pm_reconciliation.csv)
  - [phase14_mode_verdicts.csv](results/tables/phase14/phase14_mode_verdicts.csv)
