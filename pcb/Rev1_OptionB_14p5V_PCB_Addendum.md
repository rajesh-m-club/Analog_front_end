# Rev 1 PCB Addendum: Option B (`U4` Buffer) + Task 04 (`±14.5 V` & `REF_BUF` ECO) Updates

This addendum supplements `pcb_design_constraints.md` (`Phase 13` 10-zone baseline) with the finalized Phase 14 Option B & Task 04 updates:

1. **Zone 9 (`U4 = OPA828` Inline Across All 3 Gain Modes):**
   - Place `R_u4_pre = 1.50 kΩ (0.1%)` and `C_u4_pre = 22 pF (1% C0G)` tightly next to `U4` non-inverting Pin 3; include `0.8 × 1.5 mm` `L2 AGND` cutout under `U4` Pin 2 (`U4_INN`) symmetric with `U3`.
   - Route `R_out_iso = 15 Ω` directly between `U4_OUT` and `VOUT_AFE`; connect `R_u4_fb = 1.50 kΩ` post-`15 Ω` at `VOUT_AFE` (`Kelvin` sense) and `C_u4_fb = 22 pF` pre-`15 Ω` at `U4_OUT`. Remove any output bypass relay around `U4`.
   - Keep optional `49.9 Ω` coax termination footprint (`DNP` / `0 Ω` default) strictly outside `R_u4_fb` at the `J_OUT` BNC jack.
2. **Zone 10 (Split Power Rails `±14.5 V` + `+5.0 V` & Star PDN Dampers):**
   - Set `LT3045 (+14.5 V)` and `LT3094 (-14.5 V)` feedback resistors for **`±14.5 V` nominal** (`< 15.0 V` `LT3045` abs max; clears `±10.0 V` `OPA828` swing even at `-5%` `±13.78 V`). Configure `R_ILIM` for `150 mA` current limit (`Tj ≤ 57.3 °C` normal, protects hard faults).
   - Keep `ADR4525B` and `AD5542A` strictly on the separate **`+5.0 V`** `LT3045` domain.
   - Populate `15 µF` bulk + `1 Ω / 2.2 µF` X7R star dampers + local `100 nF / 10 nF` MLCCs within `< 2 mm` of all op-amp supply pins (kills `+19.02 dB` `7.08 MHz` LC PDN resonance).
3. **Zone 5–6 (`REF_BUF` `1 MHz` CMRR Fix):**
   - Populate `R_cal_iso = 4.7 Ω`, `R_cal_fb = 1 kΩ`, `C_cal_fb = 47 nF`, and `22 µF || 100 nF` bypass cleanly on `REF_BUF` close to `U3` Pin 3 / `Rf2` (or place `OPA211` footprint in `XU_CAL` position).
