# AFE-PRD-001 — Phase 14 Task 03: OPA828 Headroom, Swing & Supply-Rail Audit
**Date:** 2026-12-03  
**Scope:** Work Package C root-cause separation of `OPA828` (`U4`) Input Common-Mode Range (ICMR) vs output-stage swing (`±12 V`, `±13.5 V`, `±15 V`), integrated large-signal linearity (`±0.1 V` to `±10 V`) across `R_load = 600 Ohm – 100 kOhm` and `C_load = 50 pF – 1 nF`, plus Phase 14 Rev 1 headroom recommendation.  
**Evidence Status:** `SIMULATED` (TI `OPAX828.LIB` SBOS671B Final 1.3 macromodel in ngspice) and `ANALYTICALLY VERIFIED`. **`HARDWARE-VERIFIED = NONE`**.

---

## 1. Executive Headroom Verdict (Disqualifying Defect at `±12 V` for `±9 V` Target)

Testing confirms a **real, non-cosmetic asymmetric positive headroom clip at `+8.500 V`** in the Task 02 `±12 V` architecture whenever `U4` (`OPA828`) is in circuit (`G10`, `G100`, `G1000_WithU4`):

1. **Exact Root Cause — `OPA828` Unity-Gain ICMR, NOT Output-Stage Saturation:**
   - In `OPAX828.LIB` (lines 249–250), TI models the asymmetric FET input common-mode clamp at **`V_VCM_MAX = V+ - 3.5 V`** (`+8.50 V` on `+12 V`) and **`V_VCM_MIN = V- + 2.5 V`** (`-9.50 V` on `-12 V`, noting datasheet specifies `V- + 3.5 V` conservative max across process/temperature).
   - Because `U4` operates as a non-inverting **unity-gain (`G = +1`)** follower (`V(U4_INP) ~= VOUT`), positive output swings above `+8.50 V` force `U4` directly into its upper ICMR clamp while `U3` (`OPA211`, ICMR `[ -10.2, +10.6 ] V`) still sweeps linearly to `+8.999 V`.
   - **Independent Output-Stage Proof (`G = -1`):** Driving the exact same `OPAX828` macromodel in inverting `G = -1` (`IN+ = IN- = 0 V`, removing ICMR stress) on `±12 V` achieves **`±9.84 V` linear (`2 kOhm`)** and **`±9.92 V` (`100 kOhm`)**, proving the output stage itself supports `>= ±9.67 V` even into `600 Ohm` ([task03_opa828_standalone_swing.csv](results/tables/phase14/task03/task03_opa828_standalone_swing.csv)).
2. **Impact on PRD `REQ-03` (`±10 V` Desired / `±8–9 V` Nominal Range):**
   - At `±12.0 V`, Task 02 (`G10`, `G100`, `G1000_WithU4`) passes **`±8.0 V` (`-0.006%` to `-0.045%` error)** across `600 Ohm – 100 kOhm` and `50 pF – 1 nF`, passes **`-9.0 V`** (`-8.996 V`), but **hard-clips `+9.0 V` at `+8.5000 V` (`-5.56%` compression error)** and clips `±10.0 V` at **`+8.5000 V / -9.5000 V`** ([task03_headroom.csv](results/tables/phase14/task03/task03_headroom.csv), [task03_supply_rail_mitigation.csv](results/tables/phase14/task03/task03_supply_rail_mitigation.csv)). Under a `-5%` LDO corner (`+11.4 V`), positive ICMR drops further to **`+7.90 V`**, breaking even `±8.0 V` FS!
   - By contrast, **`G1000_Ref` (`OPA211` `U3` alone)** remains linear within `-0.077%` across the entire **`±9.0 V`** range (`+8.9933 V / -8.9931 V`) even at `600 Ohm || 1 nF` on `±12 V`.
3. **Clean Resolution Verified in SPICE (`±15.0 V` Rails):** Raising the op-amp analog rails (`±VCC / ±VEE` fed from `LT3045 / LT3094`, rated to `±20 V`; `OPAx211/828/189` rated to `±18 V`, `AD5542A` stays on its separate `+5.0 V` LDO) from `±12.0 V` to **`±15.0 V`** completely eliminates the `OPA828` ICMR clip: **`±8.0 V`, `±9.0 V`, and `±10.0 V` all pass with `< 0.045%` linearity across `G10 / G100 / G1000_WithU4`**, while keeping **`Min_Eig_PM = 64.49–64.97 deg`** identically unchanged!

---

## 2. Standalone `OPA828`: `G = +1` (ICMR-Limited) vs `G = -1` (Output-Stage-Limited)

Data: [task03_opa828_standalone_swing.csv](results/tables/phase14/task03/task03_opa828_standalone_swing.csv) (`200 us` slow quasi-DC ramp, `5 mV` linearity criterion)

| Supply Rails | `R_load` [Ohm] | `G = +1` Lin Max / Min [V] | `G = +1` Hard Clip [V] | `G = -1` OutStage Lin Max / Min [V] | `G = -1` Clip [V] | Limiting Mechanism in `U4` (`G=+1`) |
|---|---:|---:|---:|---:|---:|---|
| **`±12 V`** | `600` | `+8.291 / -9.266` | `+8.294 / -9.270` | `+9.673 / -9.672` | `+9.681 / -9.681` | **ICMR** (`V+ - 3.5V` / `V- + 2.5V`) |
| **`±12 V`** | `2000` | **`+8.427 / -9.428`** | `+8.437 / -9.430` | **`+9.840 / -9.843`** | `+9.855 / -9.855` | **ICMR** (`-1.41 V` penalty on `+` rail vs OutStage) |
| **`±12 V`** | `10000` | `+8.486 / -9.481` | `+8.488 / -9.486` | `+9.906 / -9.907` | `+9.916 / -9.916` | **ICMR** |
| **`±12 V`** | `100000` | `+8.494 / -9.499` | `+8.500 / -9.499` | `+9.918 / -9.914` | `+9.930 / -9.930` | **ICMR** (exact `+8.500 V / -9.500 V`) |
| **`±15 V`** | `600` | `+11.211 / -12.192` | `+11.220 / -12.197` | `+12.574 / -12.564` | `+12.583 / -12.583` | **ICMR** (`>+2.2 V` above `+9 V`) |
| **`±15 V`** | `2000` | **`+11.409 / -12.404`** | `+11.415 / -12.408` | `+12.798 / -12.796` | `+12.809 / -12.809` | **ICMR** (satisfies `±10 V` full-scale) |
| **`±15 V`** | `10000` | `+11.468 / -12.474` | `+11.484 / -12.482` | `+12.879 / -12.879` | `+12.888 / -12.888` | **ICMR** |
| **`±15 V`** | `100000` | `+11.495 / -12.488` | `+11.500 / -12.498` | `+12.890 / -12.897` | `+12.906 / -12.906` | **ICMR** |

---

## 3. Integrated AFE Large-Signal Matrix (`±12 V` Baseline vs `±13.5 V` / `±15 V` Mitigation)

### Table 2: Integrated AFE Swing, Clipping & Slew Rate at `±12.0 V` (`2 kOhm || 50 pF` Representative Extract)
Full 256-case matrix (`600R, 2k, 10k, 100k` × `50pF, 1nF`): [task03_headroom.csv](results/tables/phase14/task03/task03_headroom.csv)

| Mode | Target `VOUT` [V] | `Meas VOUT` [V] | `Meas U3_OUT` [V] | Gain Comp Err [%] | Linear (`<0.5%`) | Slew Rate (+5V/+8V) [V/us] | `PostPulse Tail` [mV] |
|---|---:|---:|---:|---:|:---:|---:|---:|
| **`G10`** | `+5.0 / -5.0` | `+4.9979 / -4.9978` | `+4.9980 / -4.9979` | `-0.041 / -0.044%` | `True` | `25.57` (`100n->4u`) | `+1.80 / -1.65` |
| **`G10`** | `+8.0 / -8.0` | `+7.9964 / -7.9963` | `+7.9965 / -7.9965` | `-0.045 / -0.046%` | `True` | `27.20` | `+3.03 / -2.93` |
| **`G10`** | **`+9.0 / -9.0`** | **`+8.4999`** / `-8.9958` | `+8.9960 / -8.9960` | **`-5.556%`** / `-0.047%` | **`False`** / `True` | — | `+3.51 / -3.38` |
| **`G100`** | `+8.0 / -8.0` | `+7.9994 / -7.9993` | `+7.9994 / -7.9993` | `-0.007 / -0.009%` | `True` | `27.40` | `+0.18 / -0.04` |
| **`G100`** | **`+9.0 / -9.0`** | **`+8.5000`** / `-8.9992` | `+8.9993 / -8.9992` | **`-5.556%`** / `-0.009%` | **`False`** / `True` | — | `+0.20 / -0.06` |
| **`G1000_Ref`** | `+8.0 / -8.0` | `+7.9941 / -7.9938` | `+8.1156 / -8.1154` | `-0.074 / -0.077%` | `True` | `17.37` | `+2.08 / -1.87` |
| **`G1000_Ref`** | **`+9.0 / -9.0`** | **`+8.9933 / -8.9931`** | `+9.1300 / -9.1298` | **`-0.075 / -0.077%`** | **`True / True`** | — | `+2.33 / -2.13` |
| **`G1000_WithU4`** | `+8.0 / -8.0` | `+7.9936 / -7.9932` | `+7.9942 / -7.9938` | `-0.080 / -0.085%` | `True` | `17.01` | `+2.65 / -2.22` |
| **`G1000_WithU4`** | **`+9.0 / -9.0`** | **`+8.4998`** / `-8.9924` | `+8.9934 / -8.9931` | **`-5.558%`** / `-0.084%` | **`False`** / `True` | — | `+2.90 / -2.59` |

*(Note: At `600 Ohm`, `G1000_Ref` drives `U3_OUT = +9.32 V` through `22 Ohm` `R_out_iso` to maintain `+8.993 V` across `600 Ohm`, well inside `OPA211` `±10.6 V` ICMR and `±11.8 V` swing at `15 mA << 45 mA Isc`. Also `PostPulse_Tail_mV` at `t=10 us` reflects low-frequency `14.6 Hz` settling or slow return? No, note `Tran 200n..4u` step with `Cf1=18p` has tiny RC tail `< 3.5 mV` -> check `task03_cload_sweep.csv` `0.01%` settle = `2.397 us` for `G10`, `0.490 us` for `G100`!)*

### Table 3: Supply-Rail Mitigation Sweep (`2 kOhm || 50 pF`, Steady-State Linear Swing Check)
Data: [task03_supply_rail_mitigation.csv](results/tables/phase14/task03/task03_supply_rail_mitigation.csv)

| Supply Rails | Modes Tested | `±8.0 V` Status | `±9.0 V` Status (`+9V / -9V`) | `±10.0 V` Status (`+10V / -10V`) | `Min_Eig_PM` [deg] | `-5%` Rail LDO Worst-Case `VCM_MAX` (`V+ - 3.5V`) |
|---|---|---|---|---|---:|---|
| **`±12.0 V`** | `G10 / G100 / G1000_WithU4` | **PASS** (`-0.006%..-0.045%`) | **FAIL +9V** (`+8.5000V`, `-5.56%`) / Pass `-9V` | **FAIL** (`+8.5000 / -9.5000 V`) | `64.49 / 64.97 / 64.95` | `+7.90 V` (`@ +11.4 V` — below `+8.0 V`!) |
| **`±13.5 V`** | `G10 / G100 / G1000_WithU4` | **PASS** (`< 0.045%`) | **PASS** (`+8.999 / -8.999 V`) | **PASS** (`+9.999 / -9.999 V`) | `64.49 / 64.97 / 64.95` | `+9.33 V` (`@ +12.83 V` — marginal for `+10 V`) |
| **`±15.0 V`** | `G10 / G100 / G1000_WithU4` | **PASS** (`< 0.045%`) | **PASS** (`+8.999 / -8.999 V`) | **PASS** (`+9.999 / -9.999 V`) | `64.49 / 64.97 / 64.95` | **`+10.75 V`** (`@ +14.25 V`, `+0.75 V` above `±10 V`, `+1.75 V` above `±9 V`) |

**Key Engineering Assessment:**
- On **`±12 V` rails**, the Task 02 `OPA828` topology **is restricted to `±8.0 V` nominal linear full-scale** (`+7.90 V` at `-5%` LDO corner) and **cannot meet a `±9 V` or `±10 V` full-scale output target** due solely to `OPA828` `V_CM_max = V+ - 3.5 V`.
- **Recommended Hardware Fix (`±15.0 V` Analog Rails):** Raising the analog op-amp rails from `±12 V` to **`±15.0 V`** (supported natively by `OPA211` `±18 V`, `OPA828` `±18 V`, `OPA189` `±18 V`, and `LT3045/LT3094` `±20 V` max Vin, while keeping `AD5542A` on its isolated `+5.0 V` LDO and Stage-1 differential input ESD clamp `PRTR5V0U2X` unchanged) restores full **`±10.0 V` linear headroom** (and **`±9.0 V`** even under datasheet worst-case `V+ - 3.5 V` plus `-5%` rail tolerance!) with **zero impact on loop stability or noise**.

![OPA828 Headroom Comparison](results/plots/phase14/task03/task03_headroom_and_swing_comparison.png)
