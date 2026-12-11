# System Architecture — AFE-PRD-001 Option B (Rev 1)

This document details the electrical topology, signal flow, and subsystem interfaces of [`../design/schematics/AFE_PRD_001_Rev1_Total.sch`](../design/schematics/AFE_PRD_001_Rev1_Total.sch) and its seven hierarchical subcircuits under [`../design/schematics/subsystems/`](../design/schematics/subsystems/).

---

## 1. End-to-End Signal Flow

`INP / INN` $\rightarrow$ **ESD & RFI Protection** $\rightarrow$ **Stage 1 Kelvin INA (`U1, U2 OPA211`)** $\rightarrow$ **Stage 2 Switched Subtractor (`U3 OPA211`)** $\rightarrow$ **Stage 3 Output Buffer (`U4 OPA828`)** $\rightarrow$ `VOUT`

```
 [INP]──[Rs_p 50Ω]──[Rp_p 10Ω]──┬──[Cdiff_f 22pF]──[U1+ OPA211]──[VO1]──┐
                                │   ▲ (C_sh 50pF to SHLD)              │
                        [TMUX6112 Zero-Cal]                 [Stage 2 Subtractor U3 OPA211]──[U3_OUT]──[1.5kΩ||22pF]──[U4 OPA828]──[15Ω]──[VOUT]
                                │                                      │                                  │
 [INN]──[Rs_n 50Ω]──[Rp_n 10Ω]──┴──[Rbias 1GΩ]─────[U2+ OPA211]──[VO2]──┘                                  └──(C_u4_fb=22pF pre-15Ω; R_u4_fb=1.5kΩ post-15Ω)
                                        │
                        [(VO1+VO2)/2]───┴──► [X_GUARD OPA211] ──[47Ω]──► [SHLD (Triax Shield)]
```

---

## 2. Subsystem Breakdown

### 2.1 Differential Input, Protection & RFI Filtering ([`AFE_Input_Protection_RFI.sch`](../design/schematics/subsystems/AFE_Input_Protection_RFI.sch))
- **Source & Protection:** Nominal balanced instrumentation source (`Rs_p = Rs_n = 50 Ω`, `100 Ω` differential total) enters symmetric `Rp_p = Rp_n = 10 Ω` current-limiting series resistors, low-capacitance ESD clamps (`PRTR5V0U2X + BAV199`, modeled at `1.5 pF`/leg), `1 GΩ` DC bias return resistors (`Rbias_p/n`), and `C_diff_f = 22 pF` C0G differential RFI capacitor (`fc ≈ 158 MHz` DM with `Rp`, avoiding common-mode asymmetric capacitance conversion).
- **Zero-Cal Shunt (`TMUX6112`):** Connected *in shunt* between `INP_F` and `INN_F` (`CTL_ZERO = 5 V` shorts inputs for offset calibration). Never placed in series with `INP/INN`, avoiding `Ron` thermal noise and switch nonlinearity in signal measurements.

### 2.2 Stage 1 — Kelvin-Tap Precision INA ([`AFE_Stage1_Kelvin_INA.sch`](../design/schematics/subsystems/AFE_Stage1_Kelvin_INA.sch))
- **Active Pair (`U1, U2 = OPA211`):** Provides `1.1 nV/√Hz` noise density, `60 nA` max bias current, and wide `45–80 MHz` GBW.
- **Kelvin Feedback Steering:** Uses two precision upper feedback resistors (`R1a = R1b = 499 Ω`), intermediate tap resistors (`Rtap1 = Rtap2 = 21.0105 Ω`), and central gain resistor (`RG3 = 10.5053 Ω`):
  - **Outer Tap (`G10` & `G100`):** `R_G,eff = Rtap1 + RG3 + Rtap2 = 52.5263 Ω` $\Rightarrow G_1 = 1 + \frac{2(499)}{52.5263} = 20.000\;\text{V/V}$.
  - **Inner Tap (`G1000`):** `R_eff = R1 + Rtap = 520.0105 Ω`, `RG = 10.5053 Ω` $\Rightarrow G_1 = 1 + \frac{2(520.0105)}{10.5053} = 100.000\;\text{V/V}$.
- `SIL05-1A72-71D` reed-relay contacts (`Ron ≈ 80 mΩ` modeled) carry **only microampere op-amp inverting input current**, completely removing relay contact resistance from the closed-loop gain expression.

### 2.3 Stage 2 — Switched Difference Amplifier ([`AFE_Stage2_Switched_DiffAmp.sch`](../design/schematics/subsystems/AFE_Stage2_Switched_DiffAmp.sch))
- **Subtractor (`U3 = OPA211`):** Converts balanced intermediate voltages `(VO1, VO2)` to single-ended `U3_OUT` referenced to `REF_BUF`, rejecting common-mode voltages and injecting DC offset trim.
- **Mode-Selected Resistor & Compensation Banks:**
  - `G10` (`G2 = 0.5`): `Rin = 2.000 kΩ`, `Rf = 1.000 kΩ` (`0.005%` foil / Vishay VSM), `Cf1 = Cf2 = 18 pF` (`1%` C0G).
  - `G100` (`G2 = 5.0`): `Rin = 1.000 kΩ`, `Rf = 5.000 kΩ` (`LT5400-6` matched array), `Cf1 = Cf2 = 4.7 pF`.
  - `G1000` (`G2 = 10.0`): `Rin = 500 Ω`, `Rf = 5.000 kΩ` (`2× parallel LT5400-6`), `Cf1 = Cf2 = 4.7 pF`.

### 2.4 Stage 3 — Unified Dual-Feedback Output Buffer ([`AFE_Stage3_OPA828_Buffer.sch`](../design/schematics/subsystems/AFE_Stage3_OPA828_Buffer.sch))
- Retained across **all three modes** (`Option B`):
  - **Matched Input/Feedback Pair:** `R_u4_pre = 1.50 kΩ`, `C_u4_pre = 22 pF` at `U4+`; `C_u4_fb = 22 pF` from `U4_OUT` to `U4-` (`HF` loop); `R_u4_fb = 1.50 kΩ` from `VOUT` to `U4-` (`DC/LF` Kelvin sense). Since `R_u4_pre·C_u4_pre = R_u4_fb·C_u4_fb = 33 ns`, the closed-loop transfer response remains flat with zero peaking while `R_out_iso = 15 Ω` isolates `10 pF – 1 nF` load capacitance from `U4_OUT`.
  - **Gain Invariance:** Placing `R_u4_fb` outside `R_out_iso` ensures `1.000 V/V` DC gain into `50 Ω – 100 kΩ` loads without divider attenuation.

### 2.5 Active Common-Mode Triaxial Guard ([`AFE_Active_Guard.sch`](../design/schematics/subsystems/AFE_Active_Guard.sch))
- Averages `(VO1 + VO2)/2 = V_cm` via `10 kΩ / 10 kΩ` summing resistors and `C_gbw = 470 pF` bandwidth trim, buffered by `X_GUARD (OPA211)` through `R_giso = 47 Ω` (`PM = 64.4°`, `0.000 dB` CM peaking across `10 pF – 1 nF`), bootstrap-driving input coax shield `SHLD` (`50 pF/leg`) to achieve `44.65 MΩ @ 1 kHz` CM impedance.

### 2.6 Bipolar Offset Calibration & `REF_BUF` ECO ([`AFE_Offset_Calibration.sch`](../design/schematics/subsystems/AFE_Offset_Calibration.sch))
- **`ADR4525B` (`+2.500 V`) + `AD5542A` (`16-bit` R-2R DAC):** Drives bipolar op-amp summer (`U_BIP = OPA189`, `6.25 kΩ / 10 kΩ`) -> `7:1` attenuation divider + `10 kΩ / 1 µF` WIMA film LPF (`-36.7 dB` @ `1 kHz`, `16 Hz` cutoff) -> **`±312.5 mV`** RTO range (`9.54 µV/LSB` RTO = `0.95 µV/LSB` RTI at `G10`).
- **Task 04 `1 MHz` CMRR Fix (`U_CAL = OPA189`):** Dual feedback (`R_cal_iso = 4.7 Ω`, `C_cal_fb = 47 nF`, `R_cal_fb = 1 kΩ`) + `C_ref_byp = 22 µF || 100 nF` holds `|Z_REF_BUF(1 MHz)| << 1 Ω` across process corners.

### 2.7 Power & Decoupling Subsystem ([`AFE_Power_Management.sch`](../design/schematics/subsystems/AFE_Power_Management.sch))
- **Rails:** `LT3045 (+14.5 V)` and `LT3094 (-14.5 V)` supplied from `±17.5 V` pre-regulators (`150 mA` current limit), plus dedicated `+5.0 V` `LT3045` for `ADR4525B`, `AD5542A`, and `SIL05` coils.
- **Star RC PDN Damping:** `15 µF` bulk + `1 Ω / 2.2 µF` X7R dampers + `100 nF / 10 nF` local MLCCs eliminate the `+19.02 dB` `~7 MHz` MLCC/ESL resonance. *(Note: LDO regulation and thermal dissipation are spreadsheet/analytical + transient behavioral SPICE verified in Task 04; unified `.sch` represents regulated rails directly for fast op-amp AC/noise sweeps.)*
