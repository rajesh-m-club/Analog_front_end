# AFE-PRD-001 — Finalized Rev 1 (Option B + Task 04) Qucs-S Schematics

This directory contains the complete finalized **Option B + Task 04 Rev 1** Qucs-S 26.1.1 schematics:

1. **Unified Switch-Selectable Top-Level Schematic & Modular Hierarchy (`AFE_PRD_001_Rev1_Total.sch`):**
   - `AFE_PRD_001_Rev1_Total.sch`: Complete electrically connected 7-subsystem AFE integrating differential stimulus/load, input ESD & RFI protection (`TMUX6112` zero-cal shunt), Stage-1 Kelvin-tap INA (`SIL05` reed relay steering), Stage-2 switched subtractor (`LT5400-6` / `0.005%` foil + matched `Cf`), Stage-3 unified `U4 OPA828` dual-feedback output buffer, active triaxial guard (`X_GUARD OPA211`), bipolar offset calibration (`AD5542A` + `ADR4525B` + `OPA189` w/ `REF_BUF` ECO), and power management (`LT3045/LT3094 ±14.5 V` + `+5.0 V`).
   - `subsystems/`: Seven hierarchical Qucs-S `.sch` sheets (`AFE_Input_Protection_RFI.sch`, `AFE_Stage1_Kelvin_INA.sch`, `AFE_Stage2_Switched_DiffAmp.sch`, `AFE_Stage3_OPA828_Buffer.sch`, `AFE_Active_Guard.sch`, `AFE_Offset_Calibration.sch`, `AFE_Power_Management.sch`).
2. **Standalone Gain-Mode Simulation Sheets (`phase14_task04_final_optionB_G{10,100,1000}.sch`):**
   - `phase14_task04_final_optionB_G10.sch` (Gain = `10 V/V`, `Rin = 2 kΩ`, `Rf = 1 kΩ`, `Cf = 18 pF`)
   - `phase14_task04_final_optionB_G100.sch` (Gain = `100 V/V`, `Rin = 1 kΩ`, `Rf = 5 kΩ`, `Cf = 4.7 pF`)
   - `phase14_task04_final_optionB_G1000.sch` (Gain = `1000 V/V`, inner Kelvin taps, `Rin = 500 Ω`, `Rf = 5 kΩ`, `Cf = 4.7 pF`)
   - Schematic PNG exports: [`G10_Sch.png`](G10_Sch.png), [`G100_Sch.png`](G100_Sch.png), [`G1000_Sch.png`](G1000_Sch.png), plus [`../../results/plots/unified/AFE_PRD_001_Rev1_Total_schematic.png`](../../results/plots/unified/AFE_PRD_001_Rev1_Total_schematic.png).

Subcircuit symbols and SPICE wrappers (`OPAx211_wrap.sch`, `OPAx828_wrap.sch`, `OPAx189_wrap.sch`, `LT5400_6_wrap.sch`, `SIL05_wrap.sch`, `TMUX6112_wrap.sch`) are stored under `lib/`.

---

## Implemented Rev 1 (Option B + Task 04) Architecture

All three gain modes include the complete frozen Rev 1 engineering updates matching `design/netlists/final_optionB_14p5V/phase14_final_optionB_afe_{G10,G100,G1000}.cir`:

1. **Unified Stage 3 Composite Output Buffer (`U4 OPA828`) Across All Gains (`G10, G100, G1000`):**
   - Pre-filter: `R_u4_pre = 1.5 kΩ`, `C_u4_pre = 22 pF`
   - Buffer & dual-feedback loop: `XU4 = OPA828`, `C_u4_fb = 22 pF` (to `U4_OUT`), `R_u4_fb = 1.5 kΩ` (to `VOUT`), `R_out_iso = 15 Ω`
   - Stage 2 subtractor (`U3 OPA211`) closes locally around `U3_OUT` (`Rf1` and `Cf1`).
2. **Analog Op-Amp Supply Rails (`±14.5 V`):**
   - `VCC_SRC = +14.5 V` and `VEE_SRC = -14.5 V` (representing `LT3045 / LT3094` post-LDO rails for linear `±10 V` output headroom; `AD5542A / ADR4525B` remain on isolated `+5.0 V` in hardware).
3. **`REF_BUF` `1 MHz` CMRR Bypass & Dual-Feedback ECO (`U_CAL OPA189`):**
   - `R_cal_iso = 4.7 Ω`, `C_cal_fb = 47 nF` (to `CAL_DRV`), `R_cal_fb = 1 kΩ` (to `REF_BUF`), and `C_ref_byp1 = 22 µF || C_ref_byp2 = 100 nF` decoupling to `GND`.

---

## Schematic Organization & Running in Qucs-S 26.1.1

Each schematic uses a numbered 10-block modular layout:
1. Power Supplies & Decoupling (`±14.5 V`)
2. Reference Buffer & Bipolar Offset Calibration DAC (`U_REFBUF`, `U_BIP`, `U_CAL` with Task 04 ECO)
3. Differential Input Stimulus (`Vdm` scaled per mode so transient `VOUT` swings `±1 Vpk`)
4. Source Impedance (`50 Ω`) & ESD/EMI Input Filter
5. Stage 1: Kelvin-Tap Differential INA (`U1`, `U2 OPA211`)
6. Stage 2: Differential-to-Single-Ended Subtractor (`U3 OPA211`)
7. Stage 3: Unified Output Buffer (`U4 OPA828`, `R_out_iso = 15 Ω`) & Test Load (`2 kΩ || 50 pF`)
8. Active Triaxial Guard Driver (`X_GUARD OPA211`)
9. Simulation Controllers (`.DC`, `.AC`, `.NOISE`, `.TR`, `<Eqn>`, and `<SPICEINIT>` setting `set ngbehavior=psa` for TI PSpice model compatibility)
10. Live Simulation Plots & Summary Table (AC Bode Gain/Phase, Transient `VOUT`, DC & Integrated Noise)

### Quick Run Instructions
1. Ensure local vendor `.LIB` models (`OPAX211.LIB`, `OPAX828.LIB`, `OPAX189.LIB`) are populated per `design/component_models/VENDOR_MODELS_SETUP.md`.
2. Open any `.sch` file in Qucs-S 26.1.1 and press **`F2`** (`Simulate`) to execute `.DC`, `.AC`, `.NOISE`, and `.TR` and populate the Section 10 diagrams directly on the sheet.
