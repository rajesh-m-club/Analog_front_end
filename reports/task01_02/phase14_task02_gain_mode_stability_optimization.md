# AFE-PRD-001 — Phase 14 Task 02: Gain-Mode Output Stability Optimization

**Project:** AFE-PRD-001 Wideband Precision Differential Analog Front End  
**Task:** Phase 14 Task 02 — Output Stage Optimization (`G10`, `G100`) & Reference Verification (`G1000`)  
**Workspace:** `AFE-PRD-001`  
**Preservation Status:** All Phase 1–13 files and all Phase 14 Task 01 files were preserved completely untouched. All Task 02 artifacts reside strictly under `phase14/task02/`.  
**Hardware Verification Disclaimer:** `HARDWARE-VERIFIED = NONE`. All metrics below are **SPICE-simulated (`ngspice-46` via Qucs-S netlists)** and **analytically derived**. Passing SPICE does **not** authorize PCB production release without Rev 1.2 bench hardware verification.

---

## 1. Executive Summary & Mode-by-Mode Verdict

Phase 14 Task 01 established via exact bidirectional Middlebrook injection (`1/(M1 + M2) - 1`) that the single-`U3` `22 Ω` in-loop dual-feedback output stage **fails** capacitive load stability without external `49.9 Ω` coax attenuation: `G10` has only **`41.85°` PM at `50 pF`** (`11.46°`, `+5.96 dB`, `18.48% OS` at `1 nF`), and `G100` drops to **`39.89°` at `250 pF`** (`32.71°`, `+1.66 dB`, `18.42% OS` at `1 nF`). Meanwhile, relying on an out-of-loop `49.9 Ω` coax resistor creates a **`-2.44%` to `-49.95%`** load-dependent gain error (`2 kΩ` to `50 Ω`) at the external port.

Systematic candidate evaluation across **Work Packages A (`G10`), B (`G100`), and C (`G1000`)** demonstrates that:
1. **No single-`U3` passive compensation (`Cf1/Cf2`, `R_out_iso`, or resistor scaling `10k:5k`)** or **`OPA211`/`OPA1612` buffer** can simultaneously satisfy `G10`'s strict `PM_50p ≥ 60°`, `Min PM (10 pF–1 nF) ≥ 45°`, `BW_±0.5dB ≥ 1.0 MHz`, and `0%` divider error.
2. **Selected Solution (`G10` & `G100`): Decoupled Dual-Feedback JFET Output Buffer `U4 = OPA828`** following Stage-2 `U3` (`Rf1` returned locally to `U3_OUT`), using a pole-zero-matched input pre-filter (`R_u4_pre = 1.5 kΩ`, `C_u4_pre = 22 pF` to `AGND`), unity-gain dual feedback (`R_u4_fb = 1.5 kΩ` from `VOUT`, `C_u4_fb = 22 pF` from `U4_OUT`), and in-loop `R_out_iso = 15 Ω` (`U4_OUT → VOUT`).
   - Because **`R_u4_pre · C_u4_pre = R_u4_fb · C_u4_fb = 33 ns`** cancels the dual-feedback peaking zero identically while `R_out_iso = 15 Ω` isolates `U4` from `10 pF – 1 nF`, both `G10` (`U3 Cf = 18 pF`) and `G100` (`U3 Cf = 4.7 pF`) achieve **zero AC peaking (`0.000 dB`)**, **nominal `PM = 64.28° / 64.92°` (`≥ 60°`)**, **minimum `PM = 56.95° / 56.98°` (`≥ 45°`) across `10 pF – 1 nF` AND `600 Ω – 100 kΩ` WITH NO EXTERNAL `49.9 Ω` RESISTOR**, and **`≤ 0.0068%` load-independent DC gain error at `VOUT`**!
3. **Reference `G1000` (Work Package C):** Retained Task 01 `G1000` (`U3` only, `Cf = 4.7 pF`, `R_out_iso = 22 Ω`) passes every acceptance criterion (`90.95° @ 50 pF`, `48.14° @ 1 nF`, `817.38 kHz`, `2.299 nV/√Hz`). Moreover, testing **`G1000_WithU4`** proves leaving the shared `OPA828` buffer permanently inline across all three modes preserves exact `817.38 kHz` `-3 dB` BW and `2.299 nV/√Hz` noise while **improving `1 nF` minimum PM from `48.14°` to `56.99°`**!

### Mode-by-Mode Acceptance Summary (Strict Direct `VOUT` Load Envelope: `10 pF – 1 nF`, `600 Ω – 100 kΩ`)

| Mode / Architecture | `Nom PM (50p)` (`≥60°`) | `Min PM (10p–1n)` (`≥45°`) | `Max Peak` (`≤1 dB`) | `Max Step OS` | `BW -3dB / ±0.5dB` (kHz) | `Max Gain Err (600Ω–100kΩ)` (`≤0.1%`) | `en @1kHz` (`≤5 nV`) | `OL Rec (1mV)` | Verdict |
|---|---:|---:|---:|---:|---|---:|---:|---:| :---: |
| **`G10` Task 02** (`U3 Cf=18p + U4 OPA828`) | **64.28°** | **56.95°** | **0.000 dB** | 1.395% | **3139.1 / 1247.6** *(≥1000)* | **0.0056%** *(VOUT_AFE)* | **2.732 nV/√Hz** | 3.202 µs | **PASS** |
| **`G100` Task 02** (`U3 Cf=4.7p + U4 OPA828`) | **64.92°** | **56.98°** | **0.000 dB** | 0.101% | **2797.2 / 1111.7** *(≥500)* | **0.0068%** *(VOUT_AFE)* | **2.464 nV/√Hz** | 1.194 µs | **PASS** |
| **`G1000_Ref` Task 02** *(Retained T01 `22R`)* | **90.95°** | **48.14°** | **0.000 dB** | 0.000% | **817.4 / 289.5** *(≥100)* | **0.0476%** *(VOUT_AFE)* | **2.299 nV/√Hz** | 1.837 µs | **PASS** |
| **`G1000_WithU4`** *(WP-C inline check)* | **64.92°** | **56.99°** | **0.000 dB** | 0.000% | **817.4 / 289.5** *(≥100)* | **0.0455%** *(VOUT_AFE)* | **2.299 nV/√Hz** | 1.914 µs | **PASS** |

---

## 2. Deliverable 1 — New Schematics & Exported Netlists (`phase14/task02/`)

All three schematics were generated from Task 01 schematics cleanly, exported via `qucs-s.exe -n --ngspice`, programmatically asserted for zero floating `_net*` nodes and valid node connectivity, and verified natively in `ngspice-46`:

- **G10:** [phase14_task02_afe_G10.sch](schematics/qucs/phase14/task02/phase14_task02_afe_G10.sch) → [phase14_task02_afe_G10.cir](simulations/phase14/task02/netlists/G10/phase14_task02_afe_G10.cir) (`Cf1/Cf2 = 18 pF`, `Rf1 INV3 U3_OUT 1K`, `R_u4_pre U3_OUT U4_INP 1.5K`, `C_u4_pre 0 U4_INP 22P`, `XU4 U4_INP U4_INN VCC VEE U4_OUT OPAx828_wrap`, `C_u4_fb U4_INN U4_OUT 22P`, `R_u4_fb U4_INN VOUT 1.5K`, `R_out_iso U4_OUT VOUT 15`)
- **G100:** [phase14_task02_afe_G100.sch](schematics/qucs/phase14/task02/phase14_task02_afe_G100.sch) → [phase14_task02_afe_G100.cir](simulations/phase14/task02/netlists/G100/phase14_task02_afe_G100.cir) (`Cf1/Cf2 = 4.7 pF`, `Rf1 INV3 U3_OUT 5K`, shared `U4 = OPAx828` buffer block identical to G10)
- **G1000 (Reference):** [phase14_task02_afe_G1000.sch](schematics/qucs/phase14/task02/phase14_task02_afe_G1000.sch) → [phase14_task02_afe_G1000.cir](simulations/phase14/task02/netlists/G1000/phase14_task02_afe_G1000.cir) (Retained Task 01 `U3` dual-FB `500:5k`, `Cf1=Cf2=4.7 pF`, `R_out_iso=22 Ω`)

---

## 3. Deliverable 2 — Candidate Trade-Off & Selection Analysis

All screening data is saved in [candidate_screening.csv](results/tables/phase14/task02/candidate_screening.csv) and [candidate_fine_tuning.csv](results/tables/phase14/task02/candidate_fine_tuning.csv).

### 3.1 Work Package A (`G10`) Candidates

| Candidate | `PM @ 50p` | `PM @ 250p` | `PM @ 1nF` | `Min PM (10p–1n)` | `BW -3dB / ±0.5dB` (kHz) | `Max Peak / OS%` | `en (1kHz)` | Engineering Outcome |
|---|---:|---:|---:|---:|---|---|---:|---|
| `G10_T01_Ref` (`2k:1k, Cf=15p, R=22R`) | 41.86° | 15.40° | 16.42° | **11.49°** | 4332 / 1802 | +6.03 dB / 18.48% | 2.609 | **FAIL** (`PM < 60° / 45°`, peaking) |
| `G10_C1a` (`Single U3 Cf=47p, R=33R`) | 46.94° | 42.55° | 58.44° | **41.98°** | 2607 / **989.1** | 0.00 dB / 5.70% | 2.609 | **FAIL** (`PM_50p < 60°`, `Min < 45°`, `±0.5dB < 1M`) |
| `G10_C1b` (`10k:5k Cf=12p, R=33R`) | 49.43° | 33.95° | 46.18° | **33.95°** | 2270 / **861.2** | 0.00 dB / 4.36% | 3.198 | **FAIL** (`PM < 60° / 45°`, `±0.5dB < 1M`, `4kTR` up) |
| `G10_C1c` (`10k:5k Cf=22p, R=33R`) | 48.21° | 37.52° | 48.85° | **37.52°** | 1366 / **495.0** | 0.00 dB / 0.03% | 3.198 | **FAIL** (`±0.5dB < 1M`, `PM < 60° / 45°`) |
| `G10_C2a` (`Composite U3+OPA211 R=22R`) | 44.79°*(U4)* | 29.37° | 43.86° | **29.37°** | 3772 / 1431 | 0.00 dB / 4.69% | 2.609 | **FAIL** (inner `OPA211` loop fails `C_load`) |
| `G10_C2b` (`Composite 10k:5k+OPA828 R=33R`) | 48.30°*(U4)* | 53.27° | 58.93° | 48.04° | 1431 / **518.4** | 0.00 dB / 0.12% | 3.198 | **FAIL** (`PM_50p < 60°`, `±0.5dB < 1M`) |
| `G10_C3a` (`Decoup U4=OPA211 2k/22p R=15R`) | 47.98°*(U4)* | 18.65° | 17.98° | **13.43°** | 2730 / 1036 | 0.00 dB / 0.61% | 2.779 | **FAIL** (`OPA211` HF `Zo` collapses @ 250–1000p) |
| `G10_C3c` (`Decoup U4=OPA161x 2k/22p R=15R`) | 58.18°*(U4)* | 27.35° | 21.67° | **19.66°** | 2730 / 1036 | 0.00 dB / 0.47% | 2.778 | **FAIL** (`OPA161x` collapses @ 250–1000p) |
| **`G10_C3b` (`Decoup U4=OPA828 2k/22p Cf=15p`)** | 62.49° | 58.44° | 62.49° | 58.44° | 2859 / 1085 | 0.00 dB / 0.67% | 2.762 | Strong candidate; tighter `±0.5dB` margin |
| `G10_828_1k5_22p_R22_Cf18` (`R_iso=22R`) | 64.28° | 61.36° | 64.28° | 61.36° | 3136 / 1246 | 0.00 dB / **6.26%** | 2.732 | Higher step OS (`6.26%`) at `1 nF` due to `22R·1nF` |
| **`G10 Task 02 Final` (`OPA828 1.5k/22p, R_iso=15R, Cf=18p`)** | **64.28°** | **56.95°** | **64.29°** | **56.95°** | **3139 / 1248** | **0.00 dB / 1.40%** | **2.732** | **SELECTED (all specs PASS w/ large margin)** |

**Why `OPA828` succeeds where `OPA211` and `OPA1612` fail:** `OPA828` combines a clean single-pole `45 MHz` gain crossover (phase still `-159°` at `100 MHz`), low high-frequency open-loop output impedance, and a `1 pA` JFET input (`0 nA * 1.5 kΩ ≈ 0 V` DC offset across `R_u4_pre`), allowing `1.5 kΩ || 22 pF` (`τ = 33 ns > 15 Ω · 1 nF = 15 ns`) to maintain `≥ 56.95°` phase margin without sacrificing `G10` `±0.5 dB` bandwidth (`1.248 MHz`). Note that increasing `Cf` passively on `U3` alone always trades `±0.5 dB` BW below `1 MHz` before `PM_50p` reaches `60°`.

### 3.2 Work Package B (`G100`) & Work Package C (`G1000`) Candidates

- **Can `G100` pass without `U4`?** Single-`U3` tuning (`G100_S3_Cf15_R27`: `1k:5k`, `Cf=15 pF`, `R_out_iso=27 Ω`) reaches `PM_50p = 60.44°`, `Min_PM = 46.16°`, `BW = 1802 / 653 kHz`, `Max OS = 0.169%` (`PASS` on nominal points, **but** only **`0.44°` above `60°`** and **`1.16°` above `45°`**, and would require board-level switching of both `Cf` and `R_out_iso` away from `G10`/`G1000` values).
- **Selected `G100` Design:** Routing `G100` (`Cf1=Cf2=4.7 pF`) through the **same `U4 = OPA828` buffer** already required for `G10` gives **`64.92°` at `50 pF` (`+4.92°` margin)**, **`56.98°` minimum (`+11.98°` margin)**, **`2.80 MHz / 1.11 MHz` bandwidth (`2.22x` `500 kHz` PRD)**, **`0.101%` max OS**, and **`2.464 nV/√Hz`** (`+0.002 nV/√Hz` vs Task 01), while keeping `G100` Stage-2 `Cf` identical to `G1000` (`4.7 pF`).

---

## 4. Deliverable 3 & 5 — Mandatory Test Matrix & Output Reference-Plane Analysis

Full datasets: [task02_baseline_metrics.csv](results/tables/phase14/task02/task02_baseline_metrics.csv), [task02_cload_sweep.csv](results/tables/phase14/task02/task02_cload_sweep.csv), [task02_rload_sweep.csv](results/tables/phase14/task02/task02_rload_sweep.csv), [task02_overload_recovery.csv](results/tables/phase14/task02/task02_overload_recovery.csv), [task02_cmrr_check.csv](results/tables/phase14/task02/task02_cmrr_check.csv).

### 4.1 Output Gain Reference Planes (`Direct VOUT` vs `49.9 Ω Coax Termination`)

- **Primary Precision Output (`Direct VOUT` / `VOUT_AFE`):** Because `R_out_iso` (`15 Ω` in `G10/G100`, `22 Ω` in `G1000_Ref`) resides **inside** the DC feedback loop (`R_u4_fb` / `Rf1` senses `VOUT`), **the optimized AFE requires NO external `49.9 Ω` resistor to meet stability across `10 pF – 1 nF`**. Across **`R_load = 600 Ω, 2 kΩ, 10 kΩ, 100 kΩ`**, Direct `VOUT` exhibits **ZERO load-dependent divider error**:
  - `G10`: **`9.99944 V/V` (`-0.0056%`)** constant from `600 Ω` to `100 kΩ`
  - `G100`: **`99.99324 V/V` (`-0.0068%`)** constant from `600 Ω` to `100 kΩ`
  - `G1000_Ref`: **`999.524 – 999.543 V/V` (`-0.0476%` to `-0.0457%`)**
- **Optional External `49.9 Ω` Coax Termination (`VOUT_COAX`):** When driving a back-terminated coax line via external `49.9 Ω` (`VOUT_AFE → 49.9 Ω → VOUT_COAX`), **`VOUT_AFE` stays exact (`-0.0056%` to `-0.0455%`)** and PM increases (`64.28°–72.25°`), while **`VOUT_COAX` suffers deterministic divider attenuation `R_load / (R_load + 49.9 Ω)`**: **`-49.95% @ 50 Ω`**, **`-7.68% @ 600 Ω`**, **`-2.44% @ 2 kΩ`**, **`-0.50% @ 10 kΩ`**, **`-0.056% @ 100 kΩ`**.

### 4.2 Direct `VOUT` Capacitive Load Sweep Summary (`R_load = 2 kΩ`, Zero External `49.9 Ω` Loss)

| Mode | `C_load = 10 pF` `PM / GM / OS` | `50 pF` `PM / GM / OS` | `75 pF` `PM / GM / OS` | `100 pF` `PM / GM / OS` | `250 pF` `PM / GM / OS` | `500 pF` `PM / GM / OS` | `1000 pF` `PM / GM / OS` | `Max Peak` |
|---|---|---|---|---|---|---|---|---:|
| **`G10`** (`U3=64.3°`) | `64.28° / 15.98dB / 0.0%` | `64.28° / 15.48dB / 0.0%` | `62.94° / 16.23dB / 0.0%` | `61.33° / 17.11dB / 0.0%` | **`56.95°`** `/ 20.09dB / 0.0%` | `57.96° / 21.16dB / 0.0%` | `64.29° / 21.61dB / 1.395%` | **0.000 dB** |
| **`G100`** (`U3=77.8°`) | `68.68° / 15.98dB / 0.0%` | `64.92° / 15.48dB / 0.0%` | `62.97° / 16.23dB / 0.0%` | `61.35° / 17.11dB / 0.0%` | **`56.98°`** `/ 20.09dB / 0.0%` | `57.98° / 21.16dB / 0.0%` | `65.30° / 21.61dB / 0.101%` | **0.000 dB** |
| **`G1000_Ref`** | `97.28° / >40dB / 0.0%` | `90.95° / >40dB / 0.0%` | `86.62° / >40dB / 0.0%` | `82.38° / >40dB / 0.0%` | `65.41° / >40dB / 0.0%` | `55.22° / >40dB / 0.0%` | **`48.14°`** `/ >40dB / 0.0%` | **0.000 dB** |
| **`G1000_WithU4`** | `68.68° / 15.98dB / 0.0%` | `64.92° / 15.48dB / 0.0%` | `62.97° / 16.23dB / 0.0%` | `61.35° / 17.11dB / 0.0%` | **`56.99°`** `/ 20.09dB / 0.0%` | `57.99° / 21.16dB / 0.0%` | `65.31° / 21.61dB / 0.0%` | **0.000 dB** |

*(In `G1000_Ref`, loop phase stayed above `-180°` up to `200 MHz`; all `G10/G100/G1000_WithU4` modes show `GM ≥ 15.48 dB`. `Step US% = 0.000%` and `Sustained_Osc = False` on every row.)*

### 4.3 Noise, Large-Signal (`5 V`), Overload Recovery, Calibration & CMRR (`2 kΩ || 50 pF`)

| Mode | `en @1kHz` (nV/√Hz) | `Vrms RTI` (µVrms) | `Vrms RTO` (mVrms) | `LS 5V Step OS / Settle 0.01%` | `OL Vin` (`~125x`) | `Clip U3 / VOUT` (V) | `Rec ≤1 mV / ≤0.1 mV` (µs) | `Cal Range` (mV) | `Ideal-R CMRR (1k / 20k / 1M)` |
|---|---:|---:|---:|---|---:|---|---|---|---:|
| **`G10`** | 2.732 | 2.717 | **0.0268** | `0.000% / 2.444 µs` | 1.25 V | `11.65 / 8.857 V` | `3.202 / 4.562 µs` | `-312.44 / +312.57` | `139.67 / 115.72 / 58.36 dB` |
| **`G100`** | 2.464 | 2.441 | **0.2404** | `0.000% / 0.480 µs` | 125 mV | `11.80 / 8.896 V` | `1.194 / 3.109 µs` | `-312.43 / +312.57` | `144.28 / 148.12 / 83.61 dB` |
| **`G1000_Ref`** | 2.299 | 2.275 | **1.9308** | `0.000% / 1.812 µs` | 12 mV | `11.79 / 11.614 V` | `1.837 / 2.457 µs` | `-312.37 / +312.62` | `158.19 / 150.88 / 100.89 dB` |
| **`G1000_WithU4`** | 2.299 | 2.275 | **1.9225** | `0.000% / 1.849 µs` | 12 mV | `11.80 / 8.874 V` | `1.914 / 2.734 µs` | `-312.33 / +312.67` | `158.26 / 164.44 / 102.09 dB` |

---

## 5. Deliverable 4 — Verification Plots

![Phase 14 Task 02 Margin Improvement vs Cload](results/plots/phase14/task02/task02_margin_improvement_vs_cload.png)
![Phase 14 Task 02 AC, Step, Rload, and Overload Recovery](results/plots/phase14/task02/task02_ac_step_and_overload.png)

---

## 6. Deliverable 6 — Independent Engineering Review, Headroom Catch & Release Guardrails

> [!IMPORTANT]
> **Critical Output-Swing Catch Exposed by Overload Testing (`±8.86 V` `OPA828` ICMR Ceiling):** On `±12 V` supplies, `U3` (`OPA211`) clips at `11.65–11.80 V`, whereas unity-gain follower **`U4` (`OPA828`) clips at `±8.86 V – ±8.90 V`** because `OPA828`'s datasheet/SPICE Input Common-Mode Range is `(VEE + 3.0 V)` to `(VCC - 3.0 V)` (`[-9.0 V, +9.0 V]`). While `±8.86 Vpk` provides **`> 88×` headroom** over `G10` nominal `±100 mVpk`, **`8.8×` over `±1.0 Vpk`**, and cleanly passes **`±5.0 V` large-signal steps** (`0.0% OS`), any future requirement exceeding `±8.5 Vpk` output swing requires either `±15 V` supplies (`OPA828` rated to `±18 V`, restoring `±12 V` ICMR) or a bypass relay around `U4`!

Additional review items required before any prototype PCB release:
1. **Architecture Recommendation (`G10/G100` vs `G1000`):** Retain [phase14_task02_afe_G1000.sch](schematics/qucs/phase14/task02/phase14_task02_afe_G1000.sch) as the `G1000` reference baseline. For hardware simplicity, `U4 = OPA828` can either be multiplexed inline across `G10` and `G100` only, or left inline for all three modes (`G1000_WithU4` verified uncompromised except for `±8.87 V` `OPA828` ICMR clip vs `±11.6 V`).
2. **Pole-Zero Component Matching on `U4`:** `R_u4_pre · C_u4_pre = 1.5 kΩ · 22 pF` and `R_u4_fb · C_u4_fb = 1.5 kΩ · 22 pF` should use `0.1%` thin-film resistors and `1%` C0G/NP0 capacitors (accounting for ~0.5–1.0 pF PCB pad stray at `U4_INP` and `U4_INN` symmetrically).
3. **Limitations Not Covered by SPICE:** Real silicon harmonic distortion (`REQ-16`), thermal offset/bias drift (`REQ-20`), `OPA828` thermal recovery tails under sustained `100×` overdrive, and actual PCB ground/guard parasitics require physical Rev 1.2 prototype bench measurement (VNA loop/peaking across `10 pF – 1 nF`, `APx555` THD at `1 kHz–100 kHz`, thermal chamber `0–50°C`).
