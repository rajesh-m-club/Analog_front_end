# Qucs-S Schematics Baseline & Task 04 ECO Mapping

The three Qucs-S `.sch` schematics in this directory (`phase14_task02_afe_G10.sch`, `phase14_task02_afe_G100.sch`, `phase14_task02_afe_G1000.sch`) are the exact unmodified graphical Qucs-S 26.1.1 sources from Phase 14 Task 02, accompanied by symbol wrappers under `lib/`.

To reflect the finalized **Option B + Task 04** architecture (`design/netlists/final_optionB_14p5V/phase14_final_optionB_afe_{G10,G100,G1000}.cir`), apply these three frozen Rev 1 deltas when transferring schematics into PCB CAD (KiCad / Altium):
1. **Unify `U4` Buffer in `G1000`:** Insert the identical `R_u4_pre = 1.5 kΩ`, `C_u4_pre = 22 pF`, `XU4 = OPA828`, `C_u4_fb = 22 pF`, `R_u4_fb = 1.5 kΩ`, `R_out_iso = 15 Ω` stage (`G1000_WithU4`, matching `G10` & `G100`).
2. **Analog Op-Amp Supply Upgrade:** Change `VCC_SRC / VEE_SRC` from `±12.0 V` to **`±14.5 V`** (`LT3045 / LT3094` + `1 Ω / 2.2 µF` star dampers; `AD5542A/ADR4525B` remain on isolated `+5.0 V`).
3. **`REF_BUF` `1 MHz` CMRR Fix:** Add `R_cal_iso = 4.7 Ω`, `R_cal_fb = 1 kΩ`, `C_cal_fb = 47 nF`, `22 µF || 100 nF` bypass around `XU_CAL` (or replace `XU_CAL` with `OPA211`).
