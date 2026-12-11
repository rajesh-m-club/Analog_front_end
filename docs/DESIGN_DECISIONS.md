# Analog Engineering Design Decisions & Trade-Offs

Each critical architecture choice in **AFE-PRD-001 Rev 1 (Option B)** is backed by comparative SPICE simulation and Monte Carlo datasets in [`../results/tables/`](../results/tables/) and audit reports in [`../reports/`](../reports/).

---

## 1. Input Op-Amp Selection: `OPA211` vs. `OPA828` / `OPA210` / `INA849` / `THS4551`

| Candidate | `1 kHz` RTI Noise (`Rs = 100 Ω`) | Rejection / Acceptance Reason |
|---|---|---|
| **`OPA211` (SELECTED)** | `2.30 – 2.80 nV/√Hz` | Passes `≤ 5.0 nV/√Hz` ceiling with wide margin; `1.1 nV/√Hz` broadband floor; `45–80 MHz` GBW; `[-12.7 V, +13.1 V]` ICMR at `±14.5 V`. |
| `OPA828` (Input stage) | `~5.8 – 6.0 nV/√Hz` | **Rejected for `U1/U2`:** `4.0 nV/√Hz` voltage noise exceeds `5.0 nV/√Hz` PRD budget once `50 Ω/lead` source noise (`1.29 nV/√Hz`) and Stage-2/R noise combine. Ideal instead as `U4` buffer where Gain-of-10/100/1000 input gain attenuates its RTI contribution by `G`. |
| `INA849` / `THS4551` | Integrated INA / FDA | **Rejected:** `INA849` lacks independent Stage-1/2 flexibility, active triax guard access, and Kelvin gain steering; `THS4551` fully differential output was misaligned with single-ended `±10 V` BNC output + `5.0 nV/√Hz` DM requirements. |

---

## 2. Output Stage: Unbuffered `22 Ω` (`Option A`) vs. Unified `OPA828` Buffer (`Option B`)

- **Why `Option A` (`U3`-only `22 Ω` direct drive) Failed:**
  - In Task 01 bidirectional Middlebrook analysis, `G10` (`Cf = 15 pF`) dropped to `41.85° PM` at `50 pF` and **`15.41° PM` at `250 pF`**. Even heavily over-compensated `G1000_Ref` (`U4` omitted, `22 Ω` `R_iso`) dropped to **`45.52°` (`41.90°` in Task 03)** under true `-20%` GBW / `1 nF` worst-case corners.
  - Adding an external `49.9 Ω` coaxial back-termination resistor fixes capacitive stability only by introducing severe load-dependent voltage attenuation (`2.44%` loss into `2 kΩ`, `50%` into `50 Ω`).
- **Why `Option B` (Unified `U4 = OPA828` in `G10`, `G100`, AND `G1000`) Won:**
  - Removes gain-mode switching relays from the high-current output node (eliminating contact nonlinearities and relay bounce).
  - Unifies capacitive drive (`Min_Eig_PM ≥ 56.43°` across `10 pF – 1 nF` || `50 Ω – 100 kΩ`, `0` net CW Nyquist encirclements, `0.000 dB` closed-loop peaking).
  - Cost at `G1000`: `-3 dB` bandwidth trims slightly from `~893 kHz` (`G1000_Ref`) to **`~796–817 kHz`** (`7.96×` above `100 kHz` PRD requirement) with zero noise penalty (`2.298 nV/√Hz` vs. `2.273 nV/√Hz`).

---

## 3. Analog Supply Rails: `±12 V` vs. `±14.5 V` vs. `±15.0 V`

- **PRD Nominal (`±100 mV` / `±1.0 V` FS):** Original `±12 V` supplies pass PRD nominal ranges easily (`OPA828` clips at `+8.87 V / -10.1 V`).
- **Why `±14.5 V` Was Selected (`Task 04`):**
  1. Unlocks true **`±10.0 V` extended full-scale capability** (`[-11.276, +10.300] V` even at `-5%` rail droop `±13.78 V` into heavy `600 Ω` loads), resolving the asymmetric `+8.87 V` positive clipping ceiling caused by `OPA828` ICMR (`V+ - 3.5 V`).
  2. Unlike `±15.0 V` (`+15.30 V` at `2%` divider tolerance), **`+14.5 V` stays strictly below `LT3045` `15.0 V` datasheet abs-max** (`+14.79 V` max at `+2%`).
  3. Digital `AD5542A`, `ADR4525B`, and `SIL05` coils remain strictly isolated on `+5.0 V` (`LT3045` #2), preventing high-voltage violation.

---

## 4. `G10` `1 MHz` CMRR Root-Cause Fix: `REF_BUF` ECO vs. Switching `U_CAL` to `OPA211`

Task 03 Monte Carlo (`N = 1000`) discovered `G10` failed `≥ 60 dB @ 1 MHz` (`58.71 dB` mean, **`25.8%` yield**) because `U_CAL = OPA189` (chopper auto-zero amp) has rising open-loop output impedance (`~12 Ω @ 1 MHz`), injecting common-mode voltage modulated onto Stage 2's non-inverting reference pin (`Rf2 = 1 kΩ`).

Two verified fixes were quantified in [`verify_refbuf_cmrr_fix_mc.py`](../scripts/task04/verify_refbuf_cmrr_fix_mc.py):
- **Selected ECO (`OPA189` + Dual-FB `4.7 Ω / 1 kΩ / 47 nF` + `22 µF || 100 nF` Bypass):** Preserves `OPA189` microvolt DC offset (`≤ 3–5 µV`, `0.005 µV/°C`) while holding `|Z_REF_BUF(1 MHz)| << 1 Ω`, raising deterministic `G10` `1 MHz` CMRR from `58.36 dB` to **`96.14 dB`** (`95.8 dB` in unified `.sch`) and MC yield (`N = 500`) to **`99.8%`**.
- **Alternative Drop-In:** Swapping `XU_CAL` to `OPA211` yields `94.95 dB @ 1 MHz` without bulky `22 µF` capacitance, at higher `Vos` drift (`0.35 µV/°C`, absorbed by calibration DAC).

---

## 5. Formal PRD Deviations Over Architecture Changes (`CR-001` & `CR-002`)

Rather than degrading circuit performance or falsifying conditions:
- **`CR-001` (`REQ-04` HF Input Impedance):** `≥ 10 MΩ` at `1 MHz` demands `C_pin ≤ 15.9 fF` — physically impossible with ESD diodes, `OPA211` silicon `Ccm = 2 pF`, and cables (`45.37 kΩ @ 1 MHz` bare guarded; `44.65 MΩ @ 1 kHz` with `50 pF` coax). Documented as a formal frequency-dependent deviation (`DC–1 kHz ≥ 10 MΩ`, bare `C_CM ≤ 5 pF/pin`).
- **`CR-002` (`REQ-13` Source Thermal Noise):** `10 kΩ` balanced differential resistance has an unavoidable `300 K` Johnson–Nyquist noise floor of `12.872 nV/√Hz` (`51.5%` of total noise power before op-amp noise). Documented boundary: `≤ 5.0 nV/√Hz` applies at nominal `Rs ≤ 100 Ω` (valid up to `1 kΩ`: `4.89 nV/√Hz`).
