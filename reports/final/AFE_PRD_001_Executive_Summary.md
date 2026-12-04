# AFE-PRD-001 — Executive Summary & Final Design Closure Brief

**Project:** Wideband Precision Differential Analog Front End (`AFE-PRD-001`, PRD Rev 0.2)  
**Deliverable:** Engineering Closure, Architecture Freeze & HIOKI Technical Review Brief  
**Verification Boundary:** **`HARDWARE-VERIFIED = NONE`** — All verified electrical performance is derived from `ngspice` simulation using vendor `.LIB` macromodels, analytical first-principles derivation, statistical Monte Carlo analysis, and manufacturer datasheet limits. Physical prototype fabrication and bench characterization have not yet occurred.

---

## 1. Final Architecture Selection & Freeze Decision

- **Selected Architecture:** **Option B — Unified 3-Stage Precision INA (`U1–U3` `OPA211` + `U4` `OPA828` Dual-Feedback Buffer in ALL Modes `G10, G100, G1000`) + Active CM Guard + `AD5542A/ADR4525B/OPA189` Calibration + `±14.5 V / +5.0 V` Split `LT3045/LT3094` Analog Power Subsystem** *(plus Task 04 `REF_BUF` `1 MHz` `Z_out` ECO)*.
- **Design Freeze Status:** **`Architecture conditionally frozen with documented deviations`** — Schematic and PCB Rev 1 layout are authorized to proceed ONLY with the four mandatory Rev 1 engineering controls below and formal acceptance of two physics-based PRD Change Requests (`CR-001` `REQ-04`, `CR-002` `REQ-13`). Production release remains gated on Rev 1 bench hardware validation (`REQ-16` THD, `REQ-20` `0–50 °C` soak, HF `Z_in`, `1 MHz` CMRR, VNA load sweep).

---

## 2. Why Option B Beats Option A (No `U4` Buffer)

Phase 14 Task 01 proved via exact bidirectional Middlebrook injection (`1/(M1 + M2) - 1`) that Phase 13's voltage-only loop break (`L_brk`) masked severe capacitive instability in single-`U3` `22 Ω` output stages (`G10` dropped from claimed `68.5°` to **`41.85°` @ `50 pF`**, **`11.46°` / `+5.96 dB` / `18.5% OS` @ `1 nF`**; `G100` dropped to **`39.89°` @ `250 pF`**). Using an external `49.9 Ω` series coax resistor stabilized capacitive loads at the severe cost of **`-2.44%` to `-49.95%`** load-dependent attenuation.

Integrating **`U4 = OPA828`** with pole-zero-matched input decoupling (`R_u4_pre · C_u4_pre = R_u4_fb · C_u4_fb = 1.5 kΩ · 22 pF = 33 ns`) and an in-loop `15 Ω` isolation resistor resolves every output limitation simultaneously:
1. **Unconditional Multiloop Stability (`10 pF – 1 nF`, `50 Ω – 100 kΩ`):** Exact 2-port MIMO return-ratio extraction `L(s)` shows **`< 0.4%`** loop coupling, **`0` Nyquist encirclements**, **`≥ 56.88°`** nominal min eigenvalue PM (**`≥ 56.43°`** across true `-20%/+20%` GBW corners), **`0.000 dB`** AC peaking, and **`≤ 1.47%`** step overshoot with **`≤ 0.0068%`** (`G10/G100`) / **`-0.0455%`** (`G1000`) load-invariant DC gain at `Direct VOUT`.
2. **Eliminates `G1000` Corner Vulnerability & Relay Complexity:** Leaving `U4` inline in `G1000` (`G1000_WithU4`) removes `G1000_Ref`'s worst-case `1 nF` collapse (`45.52°` true-GBW / `41.90°` T03 vs **`57.86° / 61.29°` with `U4`**), eliminates an output-path mode relay, and incurs **`0.000 nV/√Hz`** noise penalty (`2.299 nV/√Hz` RTI).
3. **Power-Rail Headroom Reconciliation (`±12 V` vs `±14.5 V`):** Because `U4` operates at unity gain, `OPA828`'s asymmetric ICMR (`V+ - 3.5 V`) clips at **`+8.500 V`** on `±12 V` (`+7.90 V` at `-5%` `11.4 V`). While **`±12 V` already satisfies actual PRD `±100 mVpk` nominal / `±1.0 Vpk` FS outputs** (`8×–80×` margin), upgrading only the op-amp rails to **`±14.5 V` nominal** (via `LT3045/LT3094`, staying `0.5 V` inside `LT3045`'s `15.0 V` abs-max rating, while keeping `AD5542A/ADR4525B` isolated on `+5.0 V`) guarantees **`±10.0 V`** extended linear swing even at `-5%` (`±13.78 V`) with `Tj ≤ 58 °C` @ `50 °C` ambient.

---

## 3. Quantitative Performance & Critical Audit Resolutions Summary

| Metric / PRD ID | Target | Verified Performance (Option B) | Evidence & Engineering Verdict |
|---|---|---|---|
| **DC / AC Gain Accuracy** (`REQ-06..08`) | `10, 100, 1000 ±0.1%` | `-0.0056%`, `-0.0068%`, `-0.0455%` (`100%` `N=1000` MC M1/M2; `98.4%` pre-cal / `100%` LUT M3) | **PASS** (Kelvin Tap Steering keeps `80 mΩ` relay out of gain loop) |
| **Flatness BW (`±0.5 dB` / `-3 dB`)** (`REQ-10..12`) | `≥1.0M / 500k / 100k` | **`1.248 / 3.139 MHz`** (`G10`), **`1.112 / 2.797 MHz`** (`G100`), **`0.289 / 0.817 MHz`** (`G1000`); `100%` MC yield | **PASS** (`1.25× – 2.89×` margin) |
| **Noise (`1 kHz` / `0.1–1M`)** (`REQ-13..14`) | `≤5.0 nV/√Hz`, `≤10 µVrms` | `@100Ω`: **`2.732 / 2.464 / 2.299 nV/√Hz`**; **`2.717 / 2.441 / 2.275 µVrms`**; `@10kΩ`: **`17.93 nV`** | **PASS ≤1 kΩ** / **CR-002** for `10 kΩ` (`12.87 nV` `4kTR` floor) |
| **Offset Cal (`≤50 µV`)** (`REQ-15`) | `≤50 µV RTI` | `6.29 µV` uncal `G10`; **`≤1.40 µV @ 25°C`** (`100%` w/ `AD5542A` `±312 mV`); `99.2%` un-rezeroed `0–50°C` | **CONDITIONAL PASS** (Auto-zero / typ drift guarantees `100%`) |
| **CMRR (`DC / 20k / 1M`)** (`REQ-17..19`) | `≥100 / 80 / 60 dB` | `100%` `N=1000` @ DC (`≥101.7 dB`) & `20k` (`≥98.9 dB`); **`G10 @ 1M`: `25.8%` -> `99.8%`** (`74.6 dB` mean) w/ `REF_BUF` ECO | **PASS** with mandatory Task 04 `REF_BUF` HF bypass / `XU_CAL` ECO |
| **Input Impedance** (`REQ-04`) | `≥10 MΩ` across BW | Bare Guarded CM: `1 GΩ` (`1Hz`), `45.4 MΩ` (`1k`), `45.4 kΩ` (`1M`); DM: `6.06 MΩ` (`1k`), `6.00 kΩ` (`1M`, `26.3 pF`) | **FAIL -> CR-001** (`≥10 MΩ @ 1 MHz` requires `≤15.9 fF` — impossible) |
| **THD (`REQ-16`) & `0–50°C` (`REQ-20`)** | `≤0.1%`, `0–50°C` | Macromodels omit class-AB THD & `Ib(T)/GBW(T)/CMRR(T)/Ileak(T)`; `.temp` only shifts linear `Vos(T)` | **NOT VERIFIED** (`HARDWARE-VERIFIED = NONE`; Rev 1 bench mandatory) |

---

## 4. Mandatory Actions Before Rev 1 PCB Sign-Off & Prototype Gates

1. **Apply Three Mandatory Schematic/Power ECOs:** (a) Upgrade `VCC/VEE` to **`±14.5 V`** (`LT3045/LT3094`) while isolating `AD5542A + ADR4525B` on a dedicated **`+5.0 V`** LDO with star `1 Ω / 2.2 µF` RC PDN damping; (b) Freeze unified **`U4 = OPA828`** on `G10/G100/G1000`; (c) Apply Task 04 **`REF_BUF` HF `Z_out` fix** (`22 µF + 100 nF` bypass + `4.7 Ω/1 kΩ/47 nF` Dual-FB on `XU_CAL`, or `OPA211` buffer) to lift `G10 1 MHz CMRR` MC yield from `25.8%` to **`99.8%`**.
2. **Formalize PRD Deviations:** Approve **CR-001 (`REQ-04`)** defining `Z_CM ≥ 10 MΩ (DC–1 kHz)` with `C_CM ≤ 5 pF` / `C_DM ≤ 35 pF`, and **CR-002 (`REQ-13`)** scoping `≤ 5.0 nV/√Hz` to `R_s ≤ 100 Ω` (or `≤ 600 Ω`).
3. **Rev 1 Hardware Validation Gate (Pre-Production):** Execute APx555 `THD` sweeps (`10 Hz–100 kHz`), `0–50 °C` environmental soak testing, VNA closed-loop stability (`10 pF–1 nF`), `1 MHz` triax CMRR, `Z_in(f)`, and `100×` overdrive recovery on first prototype boards.
