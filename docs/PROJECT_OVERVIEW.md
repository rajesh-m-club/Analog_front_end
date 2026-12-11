# Project Overview — AFE-PRD-001

## 1. Motivation & Problem Statement

Benchtop power analyzers, precision data-acquisition modules, and battery/motor diagnostic instruments routinely measure differential signals spanning **$100\;\mu\text{V}$ to $10\;\text{mV}$** superimposed on large AC/DC common-mode voltages ($\ge \pm 0.5\;\text{V}$) from DC out to **$1\;\text{MHz}$**.

A conventional single-op-amp difference amplifier or integrated instrumentation amplifier forces at least one fatal compromise across this matrix:
- Integrated JFET/CMOS instrumentation amplifiers cannot hit $\le 5.0\;\text{nV}/\sqrt{\text{Hz}}$ across $100\;\Omega$ sources (`OPA828`/`INA` alternatives yielded $5.8\text{–}6.1\;\text{nV}/\sqrt{\text{Hz}}$ in architecture screening).
- Integrated bipolar INAs lack independent three-mode bandwidth control, active triaxial shielding, and isolated wideband capacitive-load drive across $10\;\text{pF}\text{–}1\;\text{nF}$.
- Unbuffered bipolar precision outputs (`OPA211`) become marginally stable or under-damped when driving shielded cables directly without a composite loop isolation strategy.

## 2. Project Scope & System Boundaries

### Included in Scope
- Differential triaxial input protection, RF interference filtering, and shunt zero-calibration switching (`TMUX6112`).
- Three-stage precision instrumentation amplifier (`OPA211`) with Kelvin feedback-tap gain steering (`SIL05` reed relays) for `G10`, `G100`, and `G1000`.
- Active common-mode triaxial guard amplifier (`X_GUARD = OPA211`).
- Unified composite dual-feedback output buffer (`U4 = OPA828`) for load-invariant gain and `10 pF – 1 nF` capacitive drive.
- Bipolar `16-bit` offset calibration subsystem (`AD5542A`, `ADR4525B`, `OPA189` + `Task 04 REF_BUF ECO`).
- Analog linear power management (`LT3045` / `LT3094` `±14.5 V` rails + isolated `+5.0 V` digital/relay/reference supply + star RC PDN damping).
- Multiloop stability, Monte Carlo tolerance/CMRR, thermal/PSRR analytical modeling, and PCB layout rules.

### Explicitly Excluded
- ADC silicon selection, anti-alias driver past the AFE BNC boundary, FPGA/MCU firmware, DSP algorithms, host GUI software, and physical PCB fabrication/bench testing (`HARDWARE-VERIFIED = NONE`).

## 3. Evolution From PRD Rev 0.2 to Option B Rev 1

1. **Phases 1–9 (Topology Screening):** Evaluated 5 candidate topologies (`3-op-amp INA`, `2-op-amp INA`, `INA849`, `THS4551 FDA`, `diff amp`) and selected `OPA211` three-op-amp architecture (`G1=20×G2=0.5`, `20×5`, `100×10`) with Kelvin tap steering.
2. **Phases 10–13 (Guard, Calibration, RFI & First Stability Audit):** Added triaxial active guard, `AD5542A` bipolar calibration, and `10 Ω / 22 pF` differential RFI network; exposed voltage-only loop-break over-optimism (`68.5°` artifact vs. `41.85°` true bidirectional Middlebrook `PM` at `G10 / 50 pF`).
3. **Phase 14 Tasks 01–02 (Output Stage Redesign):** Added dedicated `OPA828` dual-feedback output buffer (`U4`) with `15 Ω` isolation resistor for `G10` and `G100`.
4. **Phase 14 Task 03 (Multiloop Matrix & Headroom Audit):** Proved genuine coupled MIMO stability (`det[I + L(s)]`), exposed `OPA828` `±8.87 V` clipping on `±12 V` rails, exposed `G1000_Ref` marginal `41.9°–45.5°` worst-case corner without `U4`, and uncovered the `G10` `1 MHz` `25.8%` CMRR Monte Carlo failure caused by unbypassed `OPA189` reference buffer output impedance.
5. **Phase 14 Task 04 & Unified Release (Option B Rev 1 Freeze):** Unified `U4` across all three gains (`Option B`), upgraded analog rails to **`±14.5 V` (`LT3045/LT3094`)**, fixed `G10` `1 MHz` CMRR via the `REF_BUF` dual-feedback + `22 µF` bypass ECO (`99.8%` MC yield), documented physical limits [`CR-001` & `CR-002`](../requirements/AFE_PRD_001_Change_Requests_CR001_CR002.md), and assembled the unified switch-selectable [`AFE_PRD_001_Rev1_Total.sch`](../design/schematics/AFE_PRD_001_Rev1_Total.sch).

Supporting closure summaries and interview/portfolio briefs are archived under [`../reports/final/`](../reports/final/).
