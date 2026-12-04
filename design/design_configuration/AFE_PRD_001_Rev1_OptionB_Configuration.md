# AFE-PRD-001 Rev 1 Design Configuration — Option B Frozen Specification

**Selected Architecture:** **Option B** — Unified 3-Stage Instrumentation Core (`OPA211`) + Active CM Guard (`OPA211`) + Inline Output Buffer (`U4 = OPA828` in `G10, G100, AND G1000`) + Bipolar Calibration (`AD5542A/ADR4525B/OPA189`) + **Task 04 Power & CMRR ECOs**  
**Freeze Verdict:** **`Architecture conditionally frozen with documented deviations`** (`HARDWARE-VERIFIED = NONE`)

## 1. Gain & Passive Configuration

| Parameter | Mode 1 (`G = 10`) | Mode 2 (`G = 100`) | Mode 3 (`G = 1000`) | Notes / Selection Basis |
|---|---|---|---|---|
| **Stage-1 Gain (`G1`)** | `20.000 V/V` | `20.000 V/V` | `100.000 V/V` | Kelvin feedback-tap steering (`SIL05-1A72-71D` on `INV1/2` pins) |
| **Stage-1 Ladder** | `R1=499 Ω`, `R_G,eff=52.5263 Ω` | `R1=499 Ω`, `R_G,eff=52.5263 Ω` | `R1+Rtap=520.0105 Ω`, `RG3=10.5053 Ω` | `0.01%` / `≤5 ppm/°C`; outer tap shared M1/M2 |
| **Stage-2 Gain (`G2`)** | `0.500 V/V` (`2 kΩ : 1 kΩ`) | `5.000 V/V` (`1 kΩ : 5 kΩ`) | `10.000 V/V` (`500 Ω : 5 kΩ`) | `0.005%` Foil (`M1`) / `LT5400-6` (`M2, 2×M3`) |
| **Stage-2 Comp (`Cf1=Cf2`)** | `18 pF` (`1%` C0G) | `4.7 pF` (`1%` C0G; `3.9–4.3 pF` on PCB) | `4.7 pF` (`1%` C0G) | Local to `U3_OUT` (`Rf1` & `Cf1` both on `U3_OUT`) |
| **Stage-3 Buffer (`U4`)** | Inline `OPA828` (`1.5 kΩ \|\| 22 pF` + `15 Ω` `R_out_iso`) | Inline `OPA828` | Inline `OPA828` | Unifies output path, removes output relay, fixes `G1000` `1 nF` WC |

## 2. Task 04 Mandatory Design-Freeze ECOs Included in Final Netlists

1. **Split Analog Rails (`±14.5 V` / `+5.0 V`):**
   - `VCC = +14.5 V` (`LT3045EMSE#PBF`), `VEE = -14.5 V` (`LT3094EMSE#PBF`), pre-regulated from `±17.5 V`.
   - Keeps `+14.5 V + 2%` divider tolerance safely **`< 15.0 V` `LT3045` datasheet abs-max `V_OUT`**, while passing **`±10.0 V` (`+9.996 V`) linear `U4` swing even at `-5%` (`±13.78 V`)** and keeping `Tj ≤ 57.3 °C` @ `50 °C` ambient.
   - `AD5542A`, `ADR4525B`, and `SIL05` relay coils remain strictly on isolated **`+5.0 V`** `LT3045` rail.
   - Star RC PDN damping (`15 µF` bulk + `1 Ω / 2.2 µF` X7R + `100 nF / 10 nF` MLCC) eliminates the `+19.02 dB` LC resonance.
2. **`REF_BUF` `1 MHz` `Z_out` Bypass ECO (`G10` `1 MHz` CMRR Fix):**
   - Adds `R_cal_iso = 4.7 Ω`, `R_cal_fb = 1 kΩ`, `C_cal_fb = 47 nF` Dual-FB + `22 µF || 100 nF` bypass onto `XU_CAL` (lifting `G10` `N = 500` MC `1 MHz` CMRR yield from `25.8%` to **`99.8%`**, `96.14 dB` deterministic). *(Alternative clean Rev 1 option: populate `XU_CAL = OPA211`, giving `94.95 dB @ 1 MHz` unbypassed.)*

## 3. Verified Operating & Load Envelopes
- **Safe Output Load Envelope (`Direct VOUT_AFE`):** `50 Ω – 100 kΩ` in parallel with `10 pF – 1 nF` (`Min_Eig_PM ≥ 56.43°`, `0.000 dB` AC peak, `≤ 1.472%` step overshoot, load-invariant gain).
- **Excluded Loads:** Capacitive loads `> 1 nF`, un-terminated resonant transmission lines, or reactive inductive loads outside `50 Ω–100 kΩ || 10 pF–1 nF`.
