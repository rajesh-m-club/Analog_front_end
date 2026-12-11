# Future Work & Hardware Readiness Checklist — AFE-PRD-001

Because **`HARDWARE-VERIFIED = NONE`**, transitioning **AFE-PRD-001 Rev 1 (Option B)** from simulation-verified design freeze to instrumentation-qualified hardware requires completing four sequential gates.

---

## Gate 1 — Formal PRD Approval (`CR-001` & `CR-002`)

Before committing PCB fabrication tooling:
1. Ratify **`CR-001`** ([`AFE_PRD_001_Change_Requests_CR001_CR002.md`](../requirements/AFE_PRD_001_Change_Requests_CR001_CR002.md)): replace the physically impossible `≥ 10 MΩ @ 1 MHz` requirement (`C_max = 15.9 fF`) with `|Z_CM,pin| ≥ 10 MΩ (DC–1 kHz)` guarded (`≤ 50 pF` coax) and bare `C_CM,eq ≤ 5.0 pF/pin`.
2. Ratify **`CR-002`**: explicitly scope the `≤ 5.0 nV/√Hz` total noise requirement to `Rs ≤ 100 Ω` (`1 kΩ` max), separating `10 kΩ` source Johnson thermal noise (`12.872 nV/√Hz`) from intrinsic amplifier noise (`≤ 3.0 nV/√Hz`).
3. Confirm final `Cf1/Cf2` trim value on `G100/G1000` (`3.9–4.3 pF` C0G on PCB to absorb `~0.5 pF` SOIC-8 pad stray capacitance).

---

## Gate 2 — Rev 1 4-Layer PCB Layout & Post-Layout Parasitic Extraction

Execute layout strictly following [`../pcb/pcb_design_constraints.md`](../pcb/pcb_design_constraints.md) and [`../pcb/Rev1_OptionB_14p5V_PCB_Addendum.md`](../pcb/Rev1_OptionB_14p5V_PCB_Addendum.md):
- Implement guarded triaxial input routing (`INP/INN` surrounded by driven `SHLD` guard rings on top, bottom, and inner layer cutouts).
- Add symmetric `0.8 × 1.5 mm` Layer-2 AGND plane cutouts under `U3` Pin 2 (`INV3`) and `U4` Pin 2 (`U4_INN`) to match stray capacitance (`≤ 0.2 pF` input asymmetry target for `1 MHz` CMRR).
- Place `15 µF` bulk + `1 Ω / 2.2 µF` X7R star dampers + `< 2 mm` `100 nF / 10 nF` MLCCs at every supply pin (`±14.5 V` and `+5.0 V` domains isolated).
- Route `REF_BUF` `22 µF || 100 nF` bypass and `4.7 Ω / 1 kΩ / 47 nF` dual feedback cleanly at `U3` Pin 3 / `Rf2`.
- Keep `SIL05` reed relay coils `≥ 15 mm` away from sensitive input nodes (`Zone 1/2`) to prevent thermal-EMF and magnetic pickup.
- Perform post-layout parasitic extraction (`RLC`) and re-verify `G10` `1 MHz` CMRR and `G100/G1000` peaking margin prior to release.

---

## Gate 3 — Prototype Silicon Bench Verification (`NOT VERIFIED` Items)

Once prototype boards are assembled, prioritize testing physics **not captured in vendor SPICE macromodels**:
1. **`REQ-16` Total Harmonic Distortion:** Swept precision sine distortion (`10 Hz – 100 kHz`) via APx555 / DS360 across `±100 mV`, `±1 V`, and `±10 V` into `600 Ω` and `2 kΩ` loads (quantifies Class-AB crossover and `SIL05` reed contact nonlinearity).
2. **`REQ-20` Environmental Chamber Thermal Soak (`0 °C / 25 °C / 50 °C`):** Measure un-trimmed and auto-zeroed `Vos(T)`, `Ib(T)`, `Ios(T)`, `GBW(T)`, `CMRR(T)`, and `TMUX6112` high-temp leakage across temperature corners.
3. **Lab CMRR & Impedance Metrology:**
   - Guarded triax VNA/LCR `Z_in,cm(f)` and `Z_in,dm(f)` (`10 Hz – 1 MHz`).
   - Coaxial fixture `1 MHz` CMRR yield across ≥ 10 boards (verifying pad asymmetry & `REF_BUF` ECO effectiveness).
4. **Load-Envelope & Overload Recovery Scope Tests:**
   - VNA closed-loop peaking and step response across `10 pF – 1 nF` || `50 Ω – 100 kΩ`.
   - `120×` (`12 mV`) and `100 mV` overload recovery timing on `G1000` to confirm `< 5 µs` desaturation.
   - `LT3045 / LT3094` IR thermal imaging under `600 Ω` continuous load and `50 Ω` / hard-short fault clamping (`150 mA`).

---

## Gate 4 — Downstream System Integration (Outside Current Scope)

If integrating **AFE-PRD-001 Rev 1** into a complete acquisition instrument:
- Design dedicated differential ADC driver / anti-aliasing stage after `VOUT` BNC boundary.
- Implement microcontroller firmware lookup tables for factory `G1000` `-0.045%` / `-0.07%` trim, `AD5542A` zero-cal auto-zero cycles (`≥ 100 ms` settling wait after `1 µF` film LPF update), and `SIL05` break-before-make switching timing.
