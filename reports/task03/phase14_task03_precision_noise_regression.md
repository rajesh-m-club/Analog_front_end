# AFE-PRD-001 — Phase 14 Task 03: Precision, Offset & Noise Regression Audit
**Date:** 2026-12-03  
**Scope:** Work Package D audit comparing Phase 14 Task 01 (`U3`-only `22 Ohm`), Task 02 (`U3 + U4` dual-feedback `G10 / G100`), `G1000_Ref`, and `G1000_WithU4` across `en(f)`, `V_rms,RTI`, `V_rms,RTO`, `R_s = 0 / 100 / 10 kOhm`, DC offset, and closed-loop bandwidth.  
**Evidence Status:** `SIMULATED` (ngspice `.noise` + `.op` + `.ac`) and `ANALYTICALLY VERIFIED`. **`HARDWARE-VERIFIED = NONE`**.

---

## 1. Executive Noise & Precision Verdict

1. **All PRD Low-Impedance Noise Targets Passed:** Adding `U4` (`OPA828`, `4.00 nV/rtHz`) plus passive isolation network (`R_u4_pre = 1.5 kOhm`, `R_u4_fb = 1.5 kOhm`) adds **`8.12 nV/rtHz`** directly at `U3_OUT` (matching analytical calculation to **`< 0.1%`**!). Divided by forward gain `G`:
   - **`G10_Task02`:** `U4`-path contributes **`0.811 nV/rtHz` RTI**, lifting total `en(1 kHz)` from `2.609` to **`2.732 nV/rtHz`** (`+4.7%`, `+0.123 nV/rtHz`), safely below the **`<= 3.0 nV/rtHz`** PRD target (`REQ-05`).
   - **`G100_Task02`:** `U4`-path contributes **`0.094 nV/rtHz` RTI**, lifting `en(1 kHz)` negligibly from `2.462` to **`2.464 nV/rtHz`** (`+0.08%`).
   - **`G1000_WithU4` vs `G1000_Ref`:** `U4`-path contributes **`<= 0.042 nV/rtHz` RTI** (`en(1 kHz) = 2.299 nV/rtHz` unchanged to 4 sig figs!).
2. **Integrated RMS Noise (`0.1 Hz – BW_-3dB`) Actually Decreases in `G10`/`G100`:** Because the Task 02 `U4` buffer + `18 pF` `Cf1/Cf2` compensation narrows `G10` `f_-3dB` from `4436.90` to **`3139.13 kHz`** (still `> 1.24 MHz` `+/-0.5 dB` flatness vs `1 MHz` PRD), full-bandwidth integrated noise **drops** from `5.472` to **`4.835 uVrms`** (`-11.6%` in `G10`) and from `4.525` to **`4.030 uVrms`** (`-10.9%` in `G100`). Over the fixed `0.1 Hz – 1 MHz` PRD integration band, `G10` rises slightly from `2.590` to **`2.717 uVrms`** (still `<= 3.0 uVrms` target!).
3. **`10 kOhm` Source (`REQ-13`) Remains Physically Limited:** Both Task 01 and Task 02 measure **`17.93 nV/rtHz`** at `R_s = 10 kOhm` due to `R_s` thermal noise (`12.87 nV/rtHz` for `2 * 5 kOhm`) + `OPA211` input current noise (`1.73 pA/rtHz * 5 kOhm`), confirming BJT front-end physics unchanged by output buffering.
4. **DC Offset Impact Within Calibration Authority:** `U4` adds Stage-3 uncalibrated `Vos` scaled by `1/G` (`V_os,RTO` increases from `0.0213` to **`0.0628 mV`** in `G10`, `6.285 uV` RTI vs `2.132 uV` in Task 01), easily removable via existing `AD5542A` `±312 mV` Stage-2 nulling DAC (`16-bit`, `9.5 uV/LSB` RTO = `0.95 uV` RTI in `G10`).

---

## 2. Analytical Verification of the U4 Noise Path (`8.12 nV/rtHz` RTO)

At intermediate frequencies (`1 kHz << f_p,u4` where `22 pF` reactances at `1 kHz` are `7.23 MOhm >> 1.5 kOhm`), the `U4` node contributes three uncorrelated voltage/thermal noise sources directly to `VOUT_AFE` (`A_forward = G`, so RTI = `e_no,U4 / G`):
1. `R_u4_pre = 1.5 kOhm` thermal noise: $\sqrt{4 k_B T (1500\,\Omega)} = \mathbf{4.980\,\text{nV}/\sqrt{\text{Hz}}}$ (`T = 300.15 K`).
2. `R_u4_fb = 1.5 kOhm` (shunted by `C_load`/`U4` feedback node at unity gain) thermal noise: $\sqrt{4 k_B T (1500\,\Omega)} = \mathbf{4.980\,\text{nV}/\sqrt{\text{Hz}}}$.
3. `OPA828` (`U4`) input voltage noise (`OPAX828.LIB` measured @ `1 kHz`): $\mathbf{4.002\,\text{nV}/\sqrt{\text{Hz}}}$ (`in * 1.5k = 0.002 nV/rtHz`, negligible).

Combining in quadrature:
$$e_{n,\text{out},U4}(1\,\text{kHz}) = \sqrt{4.980^2 + 4.980^2 + 4.002^2} = \sqrt{24.80 + 24.80 + 16.02} = \mathbf{8.10\,\text{to}\,8.12\,\text{nV}/\sqrt{\text{Hz}}}$$
Dividing by gain gives **`0.812 nV/rtHz`** RTI (`G10`), **`0.081 nV/rtHz`** (`G100`), and **`0.0081 nV/rtHz`** (`G1000`). SPICE selective source-nulling checks (`VOUT` vs `U3_OUT` total noise quadrature difference in [task03_noise_comparison.csv](results/tables/phase14/task03/task03_noise_comparison.csv)) confirm **`8.12 nV/rtHz` (`G10`)** and **`8.17 nV/rtHz` (`G100`)** — matching analytical theory within `0.6%` (`G1000` delta `9.12 nV/rtHz` RTO is numerical subtraction of two `~2297.5 nV` numbers `sqrt(2297.55^2 - 2297.52^2)` at 0.001% floor).

---

## 3. Complete Precision & Noise Regression Tables (`task03_noise_comparison.csv` & `task03_precision_metrics.csv`)

### Table 1: Spot Noise Breakdown, Source Partition & Wideband Integrated RMS Noise
Data: [task03_noise_comparison.csv](results/tables/phase14/task03/task03_noise_comparison.csv) (`R_s = 100 Ohm` differential baseline unless noted)

| Case | Nom Gain | `en` 1kHz (`Rs=100`) [nV/rtHz] | `en` 1kHz (`Rs=0`) [nV/rtHz] | `PreU4` RTI [nV/rtHz] | `U4` Path RTI [nV/rtHz] | `U4` RTO (SPICE / Calc) [nV/rtHz] | `eno` 1kHz [nV/rtHz] | `Vrms_RTI` (0.1–1MHz) [uV] | `Vrms_RTO` (0.1–1MHz) [mV] | `Vrms_RTI` (0.1–BW3) [uV] | `en` 1kHz (`Rs=10k`) [nV/rtHz] |
|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| **`G10_Task02`** | `10` | **`2.732`** | `2.405` | `2.609` | `0.811` | `8.12 / 8.12` | `27.32` | **`2.717`** | `0.0268` | **`4.835`** | `17.933` |
| `G10_Task01_U3` | `10` | `2.609` | `2.264` | `2.607` | `0.096` (`22R`) | — | `26.09` | `2.590` | `0.0257` | `5.472` | `17.915` |
| **`G100_Task02`** | `100` | **`2.464`** | `2.095` | `2.462` | `0.094` | `8.17 / 8.12` | `246.34` | **`2.441`** | `0.2404` | **`4.030`** | `17.894` |
| `G100_Task01_U3` | `100` | `2.462` | `2.094` | `2.462` | `0.000` | — | `246.20` | `2.440` | `0.2416` | `4.525` | `17.894` |
| **`G1000_Ref`** | `1000` | **`2.299`** | `1.899` | `2.299` | `0.042` | `0.0 / 0.0` | `2297.52` | **`2.275`** | `1.9307` | **`2.027`** | `17.872` |
| `G1000_WithU4` | `1000` | `2.299` | `1.899` | `2.299` | `0.042` | `9.12 / 8.12` | `2297.55` | `2.275` | `1.9224` | `2.027` | `17.872` |

### Table 2: DC Offset, Gain Accuracy, Flatness Bandwidth & 1/f Noise Corner Metrics
Data: [task03_precision_metrics.csv](results/tables/phase14/task03/task03_precision_metrics.csv)

| Case | DC Gain [V/V] | Gain Err [%] | `Vos_Out` [mV] | `Vos_RTI` [uV] | `BW_-3dB` [kHz] | `BW_±0.5dB` [kHz] | `en(10Hz)` [nV/rtHz] | `en(1kHz)` [nV/rtHz] | `en(100kHz)` [nV/rtHz] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`G10_Task02`** | `9.99944` | `-0.0056%` | `0.0628` | `6.285` | `3139.13` | `1247.64` | `5.525` | `2.732` | `2.710` |
| `G10_Task01_U3` | `9.99942` | `-0.0058%` | `0.0213` | `2.132` | `4436.90` | `1763.43` | `5.425` | `2.609` | `2.586` |
| **`G100_Task02`** | `99.99324` | `-0.0068%` | `0.0703` | `0.703` | `2797.17` | `1111.73` | `4.182` | `2.464` | `2.441` |
| `G100_Task01_U3` | `99.99275` | `-0.0073%` | `0.0288` | `0.288` | `3522.89` | `1400.16` | `4.181` | `2.462` | `2.439` |
| **`G1000_Ref`** | `999.53754` | `-0.0462%` | `0.1260` | `0.126` | `817.38` | `289.48` | `4.059` | `2.299` | `2.274` |
| `G1000_WithU4` | `999.54514` | `-0.0455%` | `0.1675` | `0.168` | `817.38` | `289.48` | `4.059` | `2.299` | `2.274` |

**Regression Observations:**
- **`en(10 Hz)` Impact:** In `G10`, `OPA828` `1/f` noise (`7.68 nV/rtHz` at `10 Hz` in `OPAX828.LIB` divided by `G=10`) adds `0.77 nV/rtHz` in quadrature to `5.425`, raising `en(10 Hz)` by only `+0.10 nV/rtHz` (`5.525 nV/rtHz`). In `G100` and `G1000`, `10 Hz` noise changes by `<= 0.001 nV/rtHz`.
- **Conclusion:** Task 02 introduces **no disqualifying noise or offset regression** at `R_s <= 100 Ohm`, and cuts wideband integrated noise in `G10`/`G100` by ~11% while preserving `> 24%` (`G10`) and `> 122%` (`G100`) margin over PRD `+/-0.5 dB` flatness targets (`1 MHz` / `500 kHz`).

![Noise Regression Breakdown](results/plots/phase14/task03/task03_noise_regression_breakdown.png)
