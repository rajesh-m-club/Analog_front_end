# AFE-PRD-001 — Phase 14 Task 03: Independent Multiloop Stability Audit
**Date:** 2026-12-03  
**Scope:** Independent mathematical and SPICE multiloop verification of Phase 14 Task 02 (`U3` `OPA211` + `U4` `OPA828` dual-feedback output architecture) and retained `G1000` reference (`G1000_Ref` vs `G1000_WithU4`).  
**Evidence Status:** `SIMULATED` (ngspice 43+ / TI PSpice macromodels) and `ANALYTICALLY VERIFIED`. **`HARDWARE-VERIFIED = NONE`**.  
**Preservation:** All Phases 1–13, Phase 14 Task 01, and Phase 14 Task 02 files remain unmodified; Task 03 netlists, curves, tables, and plots are stored strictly under `phase14/task03/`.

---

## 1. Executive Stability Verdict

The Phase 14 Task 02 dual-feedback output architecture (`U3` `OPA211` + `U4` `OPA828` composite buffer with `R_u4_pre = R_u4_fb = 1.5 kOhm`, `C_u4_pre = C_u4_fb = 22 pF`, `R_out_iso = 15 Ohm`) is **unconditionally multiloop stable** across the entire tested capacitive (`10 pF – 1 nF`) and resistive (`50 Ohm – 100 kOhm`) load envelope when evaluated with rigorous MIMO Nyquist and eigenvalue methods:

1. **Exact Baseline Reproduction:** All four candidate modes (`G10`, `G100`, `G1000_Ref`, `G1000_WithU4`) reproduce the Phase 14 Task 02 closed-loop DC gain, `-3 dB` and `+/-0.5 dB` bandwidths, `0.0 dB` AC peaking, and `0.0%` step overshoot identically ([task03_baseline_reproduction.csv](results/tables/phase14/task03/task03_baseline_reproduction.csv)).
2. **Bidirectional Coupling Is Weak (`< 0.4%`):** Using an exact 2-port Return-Ratio Matrix `L(s) = (I + Z_o(s) Y_i(s))^-1 * (V_B V^-1 - I)` extracted at `(U3_OUT, U4_OUT)` without breaking DC operating points (`1 kF` AC input-null / `1 kH` voltage-injection isolation avoided — using capacitive AC-open decoupling inside transient/AC), the off-diagonal coupling ratio `|L12 * L21 / (L11 * L22)|` above `100 kHz` is **`0.00078`** (`G10`), **`0.00243`** (`G100`), and **`0.00395`** (`G1000_WithU4`).
3. **MIMO Nyquist & Eigenvalue Margins Exceed Target:** At nominal load (`50 pF || 2 kOhm`), coupled characteristic-locus phase margins are **`64.49 deg` / `64.70 deg`** (`G10`), **`77.84 deg` / `64.97 deg`** (`G100`), and **`97.67 deg` / `64.95 deg`** (`G1000_WithU4`), with **`0` net clockwise encirclements** of `(-1, j0)` / origin and MIMO peak sensitivity **`Ms <= +2.491 dB`**. Across the full `10 pF – 1 nF` sweep on direct `VOUT`, minimum eigenvalue PM stays **`>= 56.88 deg`** (`G10` worst case at `250 pF`), **`>= 57.03 deg`** (`G100`), and **`>= 57.01 deg`** (`G1000_WithU4`), with `Max Ms <= +2.60 dB` and transient step overshoot **`<= 1.472%`** (`G10` at `100 kOhm || 1 nF`).
4. **Independent Bode Sequential Identity Verified (`<= 1.63%`):** Comparing `det[I + L(s)]` from the 2-port matrix against the independent scalar product `(1 + T_U3|U4_closed) * (1 + T_U4|U3_open_AC)` matches within **`1.08% – 1.63%`** magnitude and **`0.45 – 0.48 deg`** phase across `1 Hz – 200 MHz`, providing strict mathematical closure that no hidden loop interaction or unstable cancellation exists ([task03_bode_sequential_crosscheck.png](results/plots/phase14/task03/task03_bode_sequential_crosscheck.png)).

---

## 2. Multiloop Theory & Why Phase 13 Single-Loop `L_brk` Erred

In Phase 13, inserting only a voltage test source (`T_v = -V_y / V_x` / Tian voltage-only `L_brk`) at `U3_OUT -> VOUT` inside the `22 Ohm` dual-feedback stage over-predicted `G10` `50 pF` PM as **`68.5 deg`**, whereas full bidirectional Middlebrook measured **`41.85 deg`** (`+26.65 deg` error). Physically, the `OPAx211` open-loop output impedance `|Z_o,U3| ~ 25–40 Ohm` at `15–30 MHz` is comparable to `R_out_iso = 22 Ohm` in parallel with `1 / (j w C_load)` and feedback `Rf1 = 1 kOhm`, making the reverse current transmission ratio `T_i` non-negligible and forcing true bidirectional impedance-aware return-ratio extraction.

In Phase 14 Task 02 (`U3 + U4`), `U3_OUT` drives `U4_INP` through `R_u4_pre = 1.5 kOhm` + `C_u4_pre = 22 pF` (a zero/pole isolation network giving `Z_in,U4 ~ 1.5 kOhm || (1 / s * 22 pF)` rather than `C_load`), while `U4_OUT` drives `C_load` through `R_out_iso = 15 Ohm` and closes a local feedback loop via `C_u4_fb = 22 pF` and outer `R_u4_fb = 1.5 kOhm`. Because `R_u4_pre = 1.5 kOhm >> |Z_o,U3|` and `U4` behaves as a localized HF unity-gain follower (`C_u4_fb` vs `R_u4_fb` pole-zero above `~4.8 MHz`), the two loops decouple naturally into distinct characteristic loci.

For the 2-port cut `(Port 1 = U3_OUT, Port 2 = U4_OUT)`, four AC perturbation runs (`V1=1`, `V2=1`, `I1=1`, `I2=1`) yield the bidirectional forward/reverse transmission matrices `H_V = V_B V_A^-1`, `H_I = I_B I_A^-1`, and exact impedance-corrected return-ratio matrix:
$$L(s) = \left[ I + Z_o(s)\,Y_i(s) \right]^{-1} H_V(s) - I$$
This reduces identically to scalar bidirectional Middlebrook (`T = (T_v T_i - 1)/(T_v + T_i + 2)`) for SISO loops (`G1000_Ref`), preserves exact DC operating points without floating op-amp nodes, and yields eigenvalues $\lambda_1(j\omega), \lambda_2(j\omega)$ satisfying Bode's determinant theorem:
$$\det\!\left[I + L(s)\right] = \left(1 + T_{U3 \mid U4\,\text{closed}}(s)\right)\left(1 + T_{U4 \mid U3\,\text{open\_AC}}(s)\right)$$

---

## 3. Work Package A — Coupled vs Individual Loop Audit (`50 pF || 2 kOhm`)

### Table 1: Baseline Reproduction & Individual Loop Margins (`50 pF || 2 kOhm`)
Data: [task03_baseline_reproduction.csv](results/tables/phase14/task03/task03_baseline_reproduction.csv), [task03_individual_loop_margins.csv](results/tables/phase14/task03/task03_individual_loop_margins.csv)

| Mode | Loop / Condition | DC Gain [V/V] | `BW_-3dB` [kHz] | `BW_±0.5dB` [kHz] | DC `|T|` [dB] | UGF [MHz] | Scalar PM [deg] | Scalar GM [dB] | `Ms` [dB] |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`G10`** (`Match_OK=True`) | `U3_Primary` (`U4_Closed`) | `9.99944` | `3139.13` | `1247.64` | `121.374` | `26.537` | `64.281` | `> 20` | `1.167` |
| **`G10`** | `U4_Buffer` (`U3_Closed`) | — | — | — | `139.842` | `22.586` | `64.896` | `15.476` | `2.472` |
| **`G10`** | `U4_Buffer` (`U3_AC_Open`) | — | — | — | `139.842` | `22.595` | `64.930` | `15.476` | `2.472` |
| **`G100`** (`Match_OK=True`) | `U3_Primary` (`U4_Closed`) | `99.99324` | `2797.17` | `1111.73` | `112.672` | `12.583` | `77.844` | `> 20` | `0.231` |
| **`G100`** | `U4_Buffer` (`U3_Closed`) | — | — | — | `139.842` | `22.588` | `64.922` | `15.476` | `2.472` |
| **`G100`** | `U4_Buffer` (`U3_AC_Open`) | — | — | — | `139.842` | `22.594` | `64.931` | `15.476` | `2.472` |
| **`G1000_Ref`** (`Match_OK=True`) | `U3_Primary` (`Single Loop`) | `999.53754` | `817.38` | `289.48` | `99.681` | `9.938` | `90.948` | `> 20` | `0.681` |
| **`G1000_WithU4`** (`Match_OK=True`) | `U3_Primary` (`U4_Closed`) | `999.54514` | `817.38` | `289.48` | `107.052` | `9.566` | `97.627` | `> 20` | `0.099` |
| **`G1000_WithU4`** | `U4_Buffer` (`U3_Closed`) | — | — | — | `139.842` | `22.590` | `64.921` | `15.476` | `2.472` |

### Table 2: Coupled 2x2 MIMO Eigenvalues, Nyquist Encirclements & Bode Identity (`50 pF || 2 kOhm`)
Data: [task03_multiloop_results.csv](results/tables/phase14/task03/task03_multiloop_results.csv), [task03_methodology_crosscheck.csv](results/tables/phase14/task03/task03_methodology_crosscheck.csv)

| Mode | Indiv Min PM [deg] | Coupled `lam1` PM [deg] | Coupled `lam2` PM [deg] | `lam2` GM [dB] | MIMO `Ms` [dB] | Min Vector Margin `\|1/Ms\|` | Simultaneous MIMO `PM` Bound (`2*asin(VM/2)`) [deg] | Coupling `\|L12*L21/(L11*L22)\|` (`>=100k`) | Net CW Encirc (`det`) | Bode Det Mag / Phase Diff |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`G10`** | `64.28` | `64.49` | `64.70` | `15.48` | `2.491` | `0.7525` | `44.20` | `0.00078` | `-0.0683` (**0**) | `1.08%` / `0.45 deg` |
| **`G100`** | `64.92` | `77.84` | `64.97` | `15.48` | `2.482` | `0.7524` | `44.20` | `0.00243` | `-0.0836` (**0**) | `1.63%` / `0.48 deg` |
| **`G1000_Ref`** | `90.95` | `90.95` | — | — | `0.681` | `0.9246` | `55.07` | `0.00000` | `0.0039` (**0**) | `0.00%` / `0.00 deg` |
| **`G1000_WithU4`** | `64.92` | `97.67` | `64.95` | `15.48` | `2.481` | `0.7524` | `44.20` | `0.00395` | `-0.0830` (**0**) | `1.62%` / `0.46 deg` |

![Individual Loop Gains](results/plots/phase14/task03/task03_individual_loop_gain.png)
![Coupled Nyquist Loci](results/plots/phase14/task03/task03_coupled_nyquist_loci.png)
![Bode Sequential Identity Cross-Check](results/plots/phase14/task03/task03_bode_sequential_crosscheck.png)

---

## 4. Work Package B — Full `C_load` (`10 pF – 1 nF`) and `R_load` (`50 Ohm – 100 kOhm`) Stability Matrix

All **92** operating combinations in [task03_cload_sweep.csv](results/tables/phase14/task03/task03_cload_sweep.csv) and [task03_rload_sweep.csv](results/tables/phase14/task03/task03_rload_sweep.csv) passed with **`Nyquist_OK = True`**, **`Sustained_Osc = False`**, **`AC_Peak_dB = 0.0 dB`**, and **`Tail_PkPk_mV <= 0.0005 mV`**.

### Table 3: Capacitive Load Sweep Summary (`Direct VOUT`, `R_load = 2 kOhm`, plus Worst-Case `R_load || 1 nF` & `49.9 Ohm` Coax)

| Mode | Config | `C_load` | `R_load` | `Eig1 PM` [deg] | `Eig2 PM` [deg] | `Min PM` [deg] | `Min GM` [dB] | `MIMO Ms` [dB] | `Gain_Out` [V/V] (`Err%`) | `BW_-3dB` [kHz] | `Step OS%` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| **`G10`** | `Direct_VOUT` | `10 pF` | `2 k` | `64.50` | `68.48` | `64.50` | `15.98` | `2.103` | `9.99944` (`-0.0056%`) | `3139.1` | `0.000%` |
| **`G10`** | `Direct_VOUT` | `50 pF` | `2 k` | `64.49` | `64.70` | `64.49` | `15.48` | `2.491` | `9.99944` (`-0.0056%`) | `3139.1` | `0.000%` |
| **`G10`** | `Direct_VOUT` | `250 pF` | `2 k` | `64.35` | **`56.88`** | **`56.88`** | `20.10` | `2.309` | `9.99944` (`-0.0056%`) | `3390.0` | `0.000%` |
| **`G10`** | `Direct_VOUT` | `1 nF` | `2 k` | `64.33` | `65.32` | `64.33` | `21.61` | `1.307` | `9.99944` (`-0.0056%`) | `4436.9` | `1.395%` |
| **`G10`** | `Direct_VOUT` | `1 nF` | `100 k` | `64.33` | `65.19` | `64.33` | `21.61` | `1.307` | `9.99944` (`-0.0056%`) | `4436.9` | `1.472%` |
| **`G10`** | `Coax_49R9` | `1 nF` | `50 R` | `64.39` | `72.16` | `64.39` | `18.30` | `1.698` | `5.00473` (`-49.95%`) | `2691.7` | `0.000%` |
| **`G100`** | `Direct_VOUT` | `50 pF` | `2 k` | `77.84` | `64.97` | `64.97` | `15.48` | `2.482` | `99.99324` (`-0.0068%`) | `2797.2` | `0.000%` |
| **`G100`** | `Direct_VOUT` | `250 pF` | `2 k` | `77.87` | **`57.03`** | **`57.03`** | `20.10` | `2.306` | `99.99324` (`-0.0068%`) | `3020.7` | `0.000%` |
| **`G100`** | `Direct_VOUT` | `1 nF` | `100 k` | `78.13` | `64.93` | `64.93` | `21.61` | `1.244` | `99.99324` (`-0.0068%`) | `3804.5` | `0.116%` |
| **`G1000_Ref`** | `Direct_VOUT` | `50 pF` | `2 k` | `90.95` | — | `90.95` | — | `0.681` | `999.5375` (`-0.0462%`) | `817.4` | `0.000%` |
| **`G1000_Ref`** | `Direct_VOUT` | `250 pF` | `2 k` | `65.41` | — | `65.41` | — | `2.025` | `999.5375` (`-0.0462%`) | `817.4` | `0.000%` |
| **`G1000_Ref`** | `Direct_VOUT` | `1 nF` | `100 k` | **`47.16`** | — | **`47.16`** | — | **`2.775`** | `999.5433` (`-0.0457%`) | `849.4` | `0.000%` |
| **`G1000_WithU4`** | `Direct_VOUT` | `250 pF` | `2 k` | `97.68` | **`57.01`** | **`57.01`** | `20.10` | `2.289` | `999.5451` (`-0.0455%`) | `817.4` | `0.000%` |
| **`G1000_WithU4`** | `Direct_VOUT` | `1 nF` | `100 k` | `97.73` | `65.13` | `65.13` | `21.61` | `1.242` | `999.5452` (`-0.0455%`) | `817.4` | `0.000%` |

**Key `R_load` & `Coax_49R9` Findings:**
- On **Direct `VOUT`**, closed-loop output DC gain across **`R_load = 50 Ohm` to `100 kOhm`** stays invariant (`9.99944 V/V` (`-0.0056%`) in `G10`, `99.99324 V/V` (`-0.0068%`) in `G100`, `999.545 V/V` (`-0.0455%`) in `G1000_WithU4`) because `U3 + U4` encloses `R_out_iso` inside the feedback loop — whereas external **`49.9 Ohm` series coax termination (`Coax_49R9`)** introduces load-dependent attenuation of **`-2.44%`** (`2 kOhm`), **`-7.68%`** (`600 Ohm`), and **`-49.95%`** (`50 Ohm`).
- Minimum `U4` eigenvalue PM reaches its valley near **`C_load ~ 150–250 pF`** (`56.88 deg`, `Ms = 2.597 dB` max at `100 pF`), then **recovers above `500 pF`** (`65.32 deg` at `1 nF`) as `C_load * R_out_iso` (`15 Ohm`) shifts the output pole below U4's `C_u4_fb` (`22 pF`) zero-gain handoff, unlike `G1000_Ref` whose PM monotonically declines toward `47.16 deg` (`1 nF || 100 kOhm`).

![Stability vs C_load](results/plots/phase14/task03/task03_stability_vs_cload.png)
