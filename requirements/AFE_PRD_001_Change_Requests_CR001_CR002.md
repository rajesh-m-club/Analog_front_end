# Formal PRD Change Requests (`CR-001` & `CR-002`) — AFE-PRD-001 Rev 0.2 -> Rev 0.3 Proposal

Do **not** alter `AFE_PRD_001_Rev_0_2.md` silently; record approved baseline deviations explicitly:

## 1. `CR-001` — `REQ-04` Input Impedance Across Measurement Bandwidth
* **Rev 0.2 Text:** `≥ 10 MΩ per input from DC across measurement bandwidth (distinguish Z_in,diff and Z_in,cm)`.
* **Physical Proof of Impossibility:** Meeting `|Z| ≥ 10 MΩ` at `1 MHz` requires total nodal capacitance $C_{\max} \le \frac{1}{2\pi(1\text{ MHz})(10\text{ M}\Omega)} = \mathbf{15.9\text{ fF}}$, >`200×` below physical ESD+op-amp pin capacitance (`3.5 pF/pin` CM bare = `45.37 kΩ @ 1 MHz`).
* **Proposed `REQ-04 Rev 0.3`:**
  - **Common-Mode Impedance:** `|Z_CM,pin| ≥ 10 MΩ` (`DC` to `1 kHz`, guarded through `≤ 50 pF/leg` triax coax -> measured `44.65 MΩ @ 1 kHz`), bare `C_CM,eq ≤ 5.0 pF/pin` (`|Z_CM,pin| ≥ 31.8 kΩ @ 1 MHz`).
  - **Differential Impedance:** `C_DM,between ≤ 35 pF` (retaining `22 pF` RFI cap + `OPA211` `~8 pF` silicon `C_diff`; or `≤ 25 pF` if `C_diff_f = 10 pF`), giving `|Z_DM,total(f)| ≈ (2π f C_DM,between)^-1` (`≥ 4.5 MΩ @ 1 kHz`, `≥ 4.5 kΩ @ 1 MHz`).

## 2. `CR-002` — `REQ-13` Source Resistance Noise Boundary
* **Rev 0.2 Text:** `≤ 5.0 nV/√Hz @ 1 kHz` with source sensitivity sweep including `10 kΩ`.
* **Physical Proof:** At `300 K`, a `10 kΩ` balanced source itself generates Johnson–Nyquist thermal noise $e_{th} = \sqrt{4 k_B T (10\text{ k}\Omega)} = \mathbf{12.872\text{ nV}/\sqrt{\text{Hz}}}$ (`51.5%` of total noise variance), combining with `OPA211` `1.73 pA/√Hz × 5 kΩ` (`12.23 nV/√Hz`) + `2.405 nV` amp floor to **`17.933 nV/√Hz`**.
* **Proposed `REQ-13 Rev 0.3`:** Specify `≤ 5.0 nV/√Hz @ 1 kHz` (`≤ 10 µVrms` `0.1 Hz–1 MHz`) at nominal balanced instrument source **`R_s ≤ 100 Ω` (`50 Ω/pin`)** (passes up to `R_s = 1 kΩ` at `4.89 nV/√Hz`), and evaluate `R_s = 10 kΩ` against intrinsic amplifier floor separation (`en_amp,0 ≤ 3.0 nV/√Hz`).
