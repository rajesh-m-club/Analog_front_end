# Verification Results & Evidence Audit — AFE-PRD-001

All numerical claims below trace directly to verified simulation tables in [`../results/tables/`](../results/tables/), plots in [`../results/plots/`](../results/plots/), and audit reports in [`../reports/`](../reports/). **`HARDWARE-VERIFIED = NONE`.**

---

## 1. Evidence Classification Matrix

| Metric / Verification Domain | Evidence Type | Status | Authoritative Source File |
|---|---|---|---|
| **Unified 12-Test Comparison (`G10/100/1000`)** | SPICE (`ngspice-46` + Qucs-S 26.1.1) | **PASS** | [`../results/tables/unified/unified_12test_summary.csv`](../results/tables/unified/unified_12test_summary.csv) |
| **Multiloop MIMO Nyquist Stability (`10 pF – 1 nF`)** | SPICE + 2-Port Return-Ratio Matrix | **PASS (`Option B`)** | [`../results/tables/task03/task03_multiloop_results.csv`](../results/tables/task03/task03_multiloop_results.csv) |
| **True `±20%` GBW (`C_C5`) + `±5%` Rail Corners** | SPICE Corner Simulation | **PASS (`≥ 56.43°` PM)** | [`../results/tables/task04/task04_true_gbw_corners.csv`](../results/tables/task04/task04_true_gbw_corners.csv) |
| **CMRR (`DC / 20 kHz / 1 MHz`) w/ `REF_BUF` ECO** | SPICE + `N=500–1000` Monte Carlo | **PASS (`99.8–100%`)** | [`../results/tables/task04/task04_g10_refbuf_fix_mc.csv`](../results/tables/task04/task04_g10_refbuf_fix_mc.csv) |
| **Input-Referred Noise & Source Scaling** | SPICE + Analytical (`300 K`) | **PASS (`Rs ≤ 1 kΩ`)** / **`CR-002` (`10 kΩ`)** | [`../results/tables/task04/task04_source_resistance_noise.csv`](../results/tables/task04/task04_source_resistance_noise.csv) |
| **Guarded Input Impedance `Zin(f)`** | SPICE + Analytical (`RC` ceiling) | **`CR-001` Deviation (`1 MHz`)** | [`../results/tables/task04/task04_zin_task02_verification.csv`](../results/tables/task04/task04_zin_task02_verification.csv) |
| **`LT3045/LT3094` Thermal & PSRR Analysis** | Analytical + Datasheet + Behavioral SPICE | **PASS (`Tj ≤ 57.3 °C @ 50 °C`)** | [`../results/tables/task04/task04_regulator_thermal_analysis.csv`](../results/tables/task04/task04_regulator_thermal_analysis.csv) |
| **Total Harmonic Distortion (`REQ-16`)** | Datasheet Typical (`0.000015%`) | **NOT VERIFIED** | Vendor GWL macromodel lacks Class-AB nonlinearity |
| **Silicon `0–50 °C` Behavior (`REQ-20`)** | `.TEMP` Audit (`Vos` only) | **NOT VERIFIED** | Vendor `.LIB` freezes `Ib(T)/GBW(T)/CMRR(T)` |

---

## 2. Unified Schematic vs. Standalone Option B Cross-Check (`SPICE-SIMULATED`)

Verified via [`../scripts/task04/verify_unified_total_all12.py`](../scripts/task04/verify_unified_total_all12.py) (`±14.5 V`, `2 kΩ || 50 pF` nominal, `Rs = 100 Ω`, `TMUX6112` + `SIL05` switches active):

| Mode | Unified Gain | Task 04 Gain | Delta (`%`) | Unified `-3 dB` / `±0.5 dB` | Task 04 `-3 dB` / `±0.5 dB` | `1 kHz` RTI Noise (`nV/√Hz`) | `10 Hz–1 MHz` RTI (`µVrms`) |
|---|---|---|---|---|---|---|---|
| **G10** | `9.99883 V/V` | `9.99944 V/V` | `-0.0061%` | `3.1690 / 1.2614 MHz` | `3.1690 / 1.2614 MHz` | `2.7952` | `2.664` |
| **G100** | `99.97512 V/V` | `99.99324 V/V` | `-0.0181%` | `2.8243 / 1.1242 MHz` | `2.8243 / 1.1242 MHz` | `2.4637` | `2.440` |
| **G1000** | `999.28374 V/V` | `999.54507 V/V` | `-0.0261%` | `0.7959 / 0.2991 MHz` | `0.7959 / 0.2991 MHz` | `2.2981` | `2.274` |

*(Note: Small `-0.006%` to `-0.026%` gain delta arises accurately from non-ideal `SIL05` reed relay parasitic `R_on` across Kelvin taps & switched Stage-2 networks; AC bandwidths match to `< 0.01%`.)*

### Additional Unified 12-Test Metrics (`±14.5 V` / `±13.78 V` Corner)
- **Step Response & Overload/Linearity (`10 kHz ±1 Vpk`):** `0.00%` overshoot / `0.00%` undershoot across all 3 modes; `0.1%` settling = `0.308 µs` (`G10`), `0.330 µs` (`G100`), `1.435 µs` (`G1000`); DC integral nonlinearity = `15.43 / 0.53 / 0.28 µV`.
- **Linear Swing Envelope:** `[-12.002, +11.024] V` (`±14.5 V`, `2 kΩ`) and **`[-11.276, +10.303] V`** (`-5%` rail `±13.78 V`, `600 Ω`), meeting `±10.0 V` extended full scale with margin.
- **Calibration DAC & Zero-Cal Switch:** `AD5542A` bipolar sweep covers **`[-312.45, +312.55] mV`** (`+0.049 mV` midscale); `TMUX6112` shunt zero-cal provides `36.61 dB` attenuation.
- **Rail Quiescent Currents (`2 kΩ`):** `+14.5 V = 24.0 mA`, `-14.5 V = 20.0 mA`, `+5.0 V = 1.5 mA`.

---

## 3. Coupled Multiloop Stability vs. Individual Loop Margins

Measuring `U3` and `U4` loops individually gives nominal Tian margins (`U3: 68.96°–98.88°`, `U4: 64.90°–64.92°` @ `50 pF`). Because `U3` drives `U4` directly inside a cascaded system, [`audit_multiloop_stability.py`](../scripts/task03/audit_multiloop_stability.py) evaluates the full 2-port return-ratio matrix `det[I + L(s)]` from `1 mHz` to `10 GHz`:

- **Nominal (`50 pF || 2 kΩ`):** `Min_Eig_PM = 64.49° / 64.70°` (`G10`), `77.84° / 64.97°` (`G100`), `97.67° / 64.95°` (`G1000_WithU4`); sensitivity peak `||S||∞ ≤ 2.49 dB`; **0 net CW encirclements** of `(-1, 0)`.
- **Full Load & `±20%` True-GBW Envelope (`10 pF – 1 nF` || `50 Ω – 100 kΩ`):** Minimum eigenvalue phase margin stays `≥ 56.43°` (`G100/G1000` WC @ `250 pF`), closed-loop peaking `≤ 0.013 dB`, vs. `G1000_Ref` (unbuffered `22 Ω`) dropping to `45.52°` (`41.90°` in Task 03).

*(92-case matrix reconciliation: Task 03 tested 92 combinations across 4 architectures; 4 un-terminated/non-standard `50 Ω` cases on `G1000` were subsequently audited in Task 04 [`task04_excluded_50R_loads.csv`](../results/tables/task04/task04_excluded_50R_loads.csv), confirming `64.33°–69.39°` MIMO PM across `50 Ω || 1 nF` as well.)*

---

## 4. CMRR, Source Noise & Power Supply Verification

- **CMRR Monte Carlo (`N = 500–1000`):** With the `Task 04 REF_BUF` ECO (`4.7 Ω / 1 kΩ / 47 nF` + `22 µF || 100 nF`), `G10` `1 MHz` yield improves from `25.8%` (`58.71 dB` mean) to **`99.8%` (`96.14 dB` deterministic; `74.59 dB` MC mean)**, matching `G100` (`99.9%`) and `G1000` (`100.0%`). DC and `20 kHz` CMRR hit **`100.0%` MC yield** (`≥ 108.98 dB` DC w/ `0.005%` foil; `≥ 101.31 dB` at `20 kHz`).
- **Source Resistance Thermal Floor (`300 K`):** `Rs = 100 Ω` (`50 Ω/lead`) produces `1.287 nV/√Hz` thermal noise (`2.732 nV/√Hz` total `G10`, `2.795 nV/√Hz` w/ `Rp = 10 Ω` series protection); `Rs = 10 kΩ` produces `12.872 nV/√Hz` thermal noise alone + `12.226 nV/√Hz` `in·Rs` -> `17.933 nV/√Hz` (`CR-002`).
- **Power Supply Thermal & PSRR:** Under `600 Ω` max datasheet load at `+50 °C` ambient (`+5% Vin`), `LT3045` / `LT3094` junction temperature reaches **`57.3 °C` / `55.5 °C`** (`<< 125 °C` ceiling). Combined star RC dampers kill the `+19.02 dB` LC PDN resonance, keeping power-rail-induced RTI noise contribution negligible relative to `OPA211`.

---

## 5. Plot Index

| Plot | Link |
|---|---|
| Unified vs. Standalone Bode Magnitude/Phase | [`results/plots/unified/unified_vs_task04_bode_overlay.png`](../results/plots/unified/unified_vs_task04_bode_overlay.png) |
| Unified CMRR(f) & RTI Noise Spectral Density | [`results/plots/unified/unified_cmrr_and_noise_overlay.png`](../results/plots/unified/unified_cmrr_and_noise_overlay.png) |
| Unified Step Settling & Swing Headroom | [`results/plots/unified/unified_transient_step_and_swing.png`](../results/plots/unified/unified_transient_step_and_swing.png) |
| Subsystem Hierarchical Schematics | [`results/plots/unified/AFE_PRD_001_Subsystems_detail.png`](../results/plots/unified/AFE_PRD_001_Subsystems_detail.png) |
| Task 03 Coupled Nyquist Loci | [`results/plots/task03/task03_coupled_nyquist_loci.png`](../results/plots/task03/task03_coupled_nyquist_loci.png) |
| Task 03 CMRR vs. Frequency & Monte Carlo | [`results/plots/task03/task03_cmrr_vs_frequency_and_mc.png`](../results/plots/task03/task03_cmrr_vs_frequency_and_mc.png) |
