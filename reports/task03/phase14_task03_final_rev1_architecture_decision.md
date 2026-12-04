# AFE-PRD-001 — Phase 14 Task 03: Final Rev 1 Architecture Audit & Freeze Decision
**Date:** 2026-12-03  
**Scope:** Synthesis of Work Packages A–I, **`G1000` Output Stage Selection (WP H)**, **Full PRD Rev 0.2 Compliance Matrix (WP I)**, explicit answers to the **10 Final Engineering Verification Questions**, and the **Rev 1 Architecture Freeze Recommendation**.  
**Evidence Boundary:** All electrical/stability/noise/CMRR results in this audit are `SIMULATED` (ngspice) and `ANALYTICALLY VERIFIED`, or `DATASHEET-SUPPORTED`. **`HARDWARE-VERIFIED = NONE`** — real silicon THD (`REQ-16`), `0–50 °C` drift (`REQ-20`), input protection leakage, and parasitic `C_load` response remain unverified until Rev 1 bench testing.

---

## 1. Work Package H — `G1000` Output Architecture Comparison (`G1000_Ref` vs `G1000_WithU4`)

Data: [task03_final_architecture_matrix.csv](results/tables/phase14/task03/task03_final_architecture_matrix.csv), [task03_gbw_supply_corners.csv](results/tables/phase14/task03/task03_gbw_supply_corners.csv)

| Parameter / Criterion | `G1000_Ref` (`U3 OPA211` + `22 Ohm`) | `G1000_WithU4` (`U3 + U4 OPA828` + `15 Ohm`) | Engineering Winner |
|---|---:|---:|---|
| **DC Gain / Error** | `999.5375 V/V` (`-0.0462%`) | `999.5451 V/V` (`-0.0455%`) | Tie (`100%` post-cal) |
| **`BW_-3dB` / `BW_±0.5dB`** | `817.38 / 289.48 kHz` (`MC min 285.9 kHz`) | `817.38 / 289.48 kHz` (`MC min 282.3 kHz`) | Tie (`2.8x` above `100 kHz`) |
| **`en(1 kHz)` / `Vrms_RTI`** | `2.299 nV/rtHz` / `2.275 uV` (`1M`), `2.027 uV` (`BW3`) | `2.299 nV/rtHz` / `2.275 uV` (`1M`), `2.027 uV` (`BW3`) | **Tie (`0.000 nV` penalty!)** |
| **Nominal PM (`50 pF || 2 kOhm`)** | `90.95°` (`Ms = 0.681 dB`) | `64.95°` (`eig1 97.67° / eig2 64.95°`, `Ms = 2.481 dB`) | `G1000_Ref` @ `50 pF` |
| **Min PM Across `10p–1nF` (`2k–100k`)** | `47.16°` (`1 nF || 100 kOhm`) | **`57.01°`** (`250 pF`; **`65.13°`** @ `1 nF`) | **`G1000_WithU4`** (`+18°` @ `1 nF`) |
| **Worst Corner (`-20% GBW, 11.4V, +1pF, 1nF`)** | **`41.90°` (`FAIL < 45°`, `Ms = 3.85 dB`)** | **`61.29°` (`PASS`, `Ms = 1.21 dB`; `55.99°` @ `250p`)** | **`G1000_WithU4`** |
| **Output Linear Swing (`±12 V`, `2k`)** | **`±9.00 V`** (`-0.077%` err) | Clips `+8.500 V` / `-8.992 V` (`±8 V` FS) | `G1000_Ref` on `±12 V`; **Tie (`±10 V`) on `±15 V`** |
| **CMRR (`1MHz` MC Min, `LT5400-A`)** | `63.04 dB` (`100% >= 60 dB`) | `62.83 dB` (`100% >= 60 dB`) | Tie (`100%` yield) |
| **PCB Hardware Commonality** | Requires extra relay to bypass `U4` in M3 only | **Zero mode bypass relays on output stage; identical `G10/G100/G1000` output** | **`G1000_WithU4`** *(when powered at `±15 V`!)* |

**WP H Verdict:** `G1000_WithU4` strictly dominates `G1000_Ref` on heavy capacitive-load stability margin (`61.29°` vs `41.90°` worst-case `1 nF` corner), zero noise regression (`2.299 nV/rtHz`), and shared single-path PCB layout — **contingent on upgrading analog rails to `±15 V`** (under fixed `±12 V` rails, `G1000_Ref` retains superior `+9 V` headroom while `G1000_WithU4` clips at `+8.50 V`).

---

## 2. Final Architecture Matrix & Full PRD Rev 0.2 Compliance Matrix (WP I)

### Table 1: Task 03 Architecture Comparison Summary
Data: [task03_final_architecture_matrix.csv](results/tables/phase14/task03/task03_final_architecture_matrix.csv)

| Architecture | `PM @ 50p` | `Min PM (to 1nF)` | `Max Ms` [dB] | `BW_-0.5dB` [kHz] | `BW_-3dB` [kHz] | `en(1k)` [nV/rtHz] | `Vrms(BW3)` [uV] | `2k` Lin Swing [`±12V`] | `DC CMRR` MC Min | Audit Status |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `P14_T01_G10_U3_22R` | `41.85°` | `15.41°` | — | `1763.4` | `4436.9` | `2.609` | `5.472` | `±9.0 V` | — | **FAILS** `C_load >= 250 pF` |
| **`T03_G10`** (`U3+U4`) | `64.49°` | `56.88°` | `2.60` | `1247.6` | `3139.1` | `2.732` | `4.835` | **`+8.0 / -9.0 V`** | `108.98 dB` | **CONDITIONAL (`±15 V` -> `±10 V`)** |
| **`T03_G100`** (`U3+U4`) | `64.97°` | `57.03°` | `2.58` | `1111.7` | `2797.2` | `2.464` | `4.030` | **`+8.0 / -9.0 V`** | `113.44 dB` | **CONDITIONAL (`±15 V` -> `±10 V`)** |
| **`T03_G1000_Ref`** | `90.95°` | `47.16°` *(41.9° WC)* | `2.77` | `289.5` | `817.4` | `2.299` | `2.027` | **`±9.0 V`** | `132.63 dB` | **MARGINAL** @ WC `1 nF` |
| **`T03_G1000_WithU4`** | `64.95°` | `57.01°` *(56.0° WC)* | `2.58` | `289.5` | `817.4` | `2.299` | `2.027` | **`+8.0 / -9.0 V`** | `132.08 dB` | **PASSES ALL @ `±15 V`!** |

### Table 2: Complete PRD Rev 0.2 Compliance Matrix (`REQ-01` .. `REQ-20` + `AUDIT-STAB`)
Full table: [task03_prd_compliance.csv](results/tables/phase14/task03/task03_prd_compliance.csv)

![Final Architecture Comparison](results/plots/phase14/task03/task03_final_architecture_comparison.png)

*(All `21` rows of `task03_prd_compliance.csv` summarized)*:
- **`REQ-01/02` (M1/M2 Output Range):** `CONDITIONAL PASS` (`±8.0 V` linear on `±12 V`; **`±10.0 V` linear on `±15 V`**).
- **`REQ-03` (M3 Range & Overload):** `PASS` (`G1000_Ref ±9.0 V` @ `±12 V`; `G1000_WithU4 ±10.0 V` @ `±15 V`).
- **`REQ-04` (HF `>= 10 MOhm` `Z_in`):** `FAIL` (Physical `C_cm/C_diff` limit -> PRD Change Request required).
- **`REQ-05` (`±0.5 V` Input CM):** `PASS` (Phase 12/13 active guard verified).
- **`REQ-06/07/08` (`G=10/100/1000 ±0.1%`):** `PASS` (`100%` pre-cal M1/M2; `98.4%` pre-cal / `100%` post-cal M3).
- **`REQ-09` (`0–50 °C` Post-Cal Gain):** `CONDITIONAL PASS` (Lab `0–50 °C` verification required).
- **`REQ-10/11/12` (`BW ±0.5 dB`: `>=1M / 500k / 100k`):** `PASS` (`100.0%` `N=1,000` MC yield: min `1192.7 / 1089.3 / 285.9 kHz`).
- **`REQ-13` (`en <= 5.0 nV/rtHz`):** `PASS @ R_s <= 100 Ohm` (`2.732 / 2.464 / 2.299 nV/rtHz`); `FAIL @ 10 kOhm` (`17.93 nV` thermal limit).
- **`REQ-14` (`V_rms <= 10 uV` `0.1–1MHz`):** `PASS` (`2.717 / 2.441 / 2.275 uVrms`).
- **`REQ-15` (`Vos_RTI <= 50 uV` Cal):** `PASS @ 25 °C` (`AD5542A` `±312 mV` nulls `U4`; periodic auto-zero recommended over `0–50 °C`).
- **`REQ-16` (`THD <= 0.1%`):** **`NOT VERIFIED IN SPICE`** (`DATASHEET-SUPPORTED ONLY`; bench APx555 test mandatory).
- **`REQ-17/18` (`CMRR DC>=100 dB, 20k>=80 dB`):** **`PASS` (`100.0%`** yield across all 5 groups; `G10` `0.005%` Foil min `108.98 / 101.31 dB`).
- **`REQ-19` (`CMRR 1 MHz >= 60 dB`):** **`FAILS G10`** (`58.36 dB` det, `58.71 dB` MC mean, `25.8% >= 60 dB`); `PASSES G100 (99.9%) & G1000 (100%)`.
- **`REQ-20` (`0–50 °C` Temp Range):** **`NOT VERIFIED IN SPICE`** (Chamber validation required).
- **`AUDIT-STAB` (`PM >= 45°`, `10p–1nF`):** **`PASS` (`U4` modes `>= 55.8°` across all corners)**; `MARGINAL` (`G1000_Ref` `41.90°` @ WC `1 nF`).

---

## 3. Mandatory Answers to the 10 Final Audit Questions

1. **Is the `U3 + U4` dual-feedback topology genuinely multiloop-stable when both loops interact?**  
   **YES.** Exact 2x2 Return-Ratio Matrix extraction yields bidirectional coupling `< 0.4%` (`<= 0.00395` above `100 kHz`), `0` Nyquist encirclements, MIMO `Ms <= +2.60 dB` across `10 pF – 1 nF`, and exact `<= 1.63%` agreement with the Bode sequential determinant identity.
2. **Are `U3` and `U4` individually stable as well as jointly stable?**  
   **YES.** At `50 pF || 2 kOhm`, `U3_Primary` (`64.28° / 77.84° / 97.63°`) and `U4_Buffer` (`64.90°–64.92°` whether `U3` is closed or AC-open) agree closely with the coupled matrix eigenvalues (`64.49° / 64.70°` in `G10`, `77.84° / 64.97°` in `G100`, `97.67° / 64.95°` in `G1000_WithU4`).
3. **Where do the stability margins collapse, if anywhere?**  
   - In **`G10` / `G100` / `G1000_WithU4`**: NO stability collapse occurs anywhere from `10 pF` to `1 nF` (`50 Ohm – 100 kOhm`) or `-20%/+20%` GBW corners (`Min_Eig_PM >= 55.84°`, `AC Peak = 0.00 dB`, `OS <= 1.47%`). Minimum PM (`56.88°`) occurs near `250 pF` and **recovers** to `65°` at `1 nF`.
   - In **`G1000_Ref` (`U3 + 22 Ohm`)**: Margin drops to `47.16°` nominally at `1 nF || 100 kOhm` and collapses below `45°` (**`41.90°`, `Ms = 3.85 dB`**) in the `-20%` GBW / `-10%` `R_out_iso` / `+1 pF` stray corner at `1 nF`.
4. **Did `U4` fix `G10`/`G100` capacitive stability without unacceptable noise or DC offset penalties?**  
   **YES (with calibration).** `U4` adds `0.811 nV/rtHz` RTI at `G10` (`en(1k)` = `2.732 vs 2.609 nV/rtHz`, still `< 3.0 nV/rtHz`) and `+0.094 nV/rtHz` at `G100` (`2.464 vs 2.462 nV/rtHz`), while cutting full-BW `Vrms_RTI` by `11.6%` (`4.835 vs 5.472 uVrms`). Uncalibrated `Vos_RTI` rises from `2.13` to `6.29 uV` in `G10`, fully nulled by the existing `±312 mV` `AD5542A` DAC.
5. **Which `OPA828` limitations (if any) disqualify the design without a change?**  
   **`OPA828` `±12 V` Unity-Gain ICMR (`V+ - 3.5 V = +8.500 V`).** Under `±12 V` supplies (`-5%` LDO = `+11.4 V` -> `+7.90 V` clip), Task 02 hard-clips at `+8.500 V` (`-5.56%` compression at `+9.0 V`), disqualifying it for any `±9 V` or `±10 V` full-scale output target without a supply-rail upgrade to **`±15.0 V`** (or changing buffer architecture).
6. **Does `U4` degrade `CMRR` or introduce differential asymmetry?**  
   **NO.** `±5%` asymmetric tolerances on `R_u4_pre/fb`, `C_u4_pre/fb`, and `+312 mV` DAC offset produce **`0.00 dB` CMRR change** (`1 Hz – 100 kHz`, `< 0.09 dB` at `1 MHz`). `G10` `1 MHz` CMRR (`58.36 dB` det, `58.71 dB` MC mean) is an upstream `OPAX211` Stage-1 + `G2=0.5` ceiling already present in Task 01 (`57.66 dB`).
7. **Should `G1000` remain single-stage `U3` (`G1000_Ref`) or adopt `U4` (`G1000_WithU4`)?**  
   Adopt **`G1000_WithU4`** **coupled with `±15.0 V` rails** (uniform PCB output path, zero extra bypass relay, `0.000 nV` noise penalty, and `61.29°` vs `41.90°` worst-case `1 nF` PM). *(If forced to remain on `±12 V` for a `±9 V` swing, keep `G1000_Ref` and cap load capacitance at `<= 500 pF`.)*
8. **Is the direct `VOUT_AFE` output clean across `50 Ohm – 100 kOhm` without requiring `49.9 Ohm` external attenuation?**  
   **YES.** On direct `VOUT_AFE`, `Gain_Out` stays invariant within `±0.0001%` across `50 Ohm – 100 kOhm` with `0.0 dB` peaking and `>= 64.4°` PM (`50 pF`) — eliminating the `-2.44%` (`2k`), `-7.68%` (`600R`), and `-49.95%` (`50R`) loss of external `49.9 Ohm` series termination.
9. **Which specs remain `NOT VERIFIED` in SPICE due to macromodel limits and require real bench validation?**  
   (a) **`REQ-16` THD** (macromodels exclude class-AB crossover/linearity physics); (b) **`REQ-20` `0–50 °C` temperature behavior** (`Ib(T)`, `Ios(T)`, `GBW(T)`, `CMRR(T)`, protection diode leakage, `AD5542A` INL/glitch); (c) **Real `C_load` & coax resonance VNA/step response** (actual `OPAx211/828` `Z_o(f)` silicon tolerance & PCB strays); (d) **`REQ-04` HF `Z_in`** (PRD CR needed); (e) **`G10` `1 MHz` CMRR** (`58.7 dB` MC mean vs `60 dB` PRD).
10. **What is the final Phase 14 Rev 1 engineering verdict: `OPTION A`, `OPTION B`, or `OPTION C`?**  
    **`OPTION B — FREEZE WITH MANDATORY TARGETED REVISION.`**

---

## 4. Formal Rev 1 Freeze Decision: **`OPTION B`**

**Decision Statement:** **REJECT `OPTION A` (as-is freeze at `±12 V`)** solely due to the verified `OPA828` `+8.500 V` ICMR clip (`-5.56%` compression at `+9.0 V`, `+7.90 V` at `-5%` LDO corner), and **DO NOT delay (`OPTION C`)** because the `U3 + U4` dual-feedback topology itself is proven mathematically and statistically sound (`0` encirclements, `>= 55.8°` PM across all corners, `100%` BW/DC-CMRR yield, `< 2.75 nV/rtHz` noise).

**Freeze AFE-PRD-001 Rev 1 Prototype under `OPTION B` with the following 3 mandatory design-freeze updates before PCB layout sign-off:**
1. **Upgrade Analog Supply Rails to `±15.0 V` (`LT3045 / LT3094`, keeping `+5.0 V` for `AD5542A`):** Eliminates `OPA828` ICMR clipping completely (`±10.0 V` linear swing with `< 0.045%` error verified in SPICE; `>+1.75 V` margin above `±9 V` even at `-5%` rail tolerance) with zero stability or noise penalty.
2. **Unify Output Stage on `U4` (`G10`, `G100`, AND `G1000_WithU4`):** Removes `G1000_Ref`'s `41.90°` worst-case `1 nF` stability vulnerability while eliminating output-bypass relays and preserving `2.299 nV/rtHz` noise in `G1000`.
3. **Approve PRD Change Requests / Rev 1 Bench Test Gate:** Acknowledge physical limits (`REQ-04` HF `Z_in`, `REQ-13` `R_s = 10 kOhm`), flag `G10` `1 MHz` CMRR (`58.7 dB` mean vs `60 dB`) for Stage-1/2 layout check or PRD tolerance review, and require **APx555 THD (`REQ-16`), `0–50 °C` environmental chamber (`REQ-20`), `10 pF – 1 nF` VNA/step stability, and `±10 V` headroom sweeps** on Rev 1 prototype silicon before production release (`HARDWARE-VERIFIED = NONE` until passed).
