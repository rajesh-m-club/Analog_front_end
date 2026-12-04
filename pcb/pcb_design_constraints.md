# AFE-PRD-001 Rev 1 Prototype PCB Architecture & Layout Specification

**Target Tooling:** KiCad 8 / Altium Designer (`4-Layer FR4 / Isola 370HR`, 1.6 mm thickness, ENIG finish, 1 oz Cu outer / 0.5 oz inner)  
**Companion Data:** [critical_net_classification.csv](pcb/phase13/critical_net_classification.csv), [layout_review_checklist.csv](pcb/phase13/layout_review_checklist.csv)

---

## 1. PCB Architecture Block Diagram & Functional Partitioning (10 Zones)

```
+---------------------------------------------------------------------------------------------------+
| ZONE 10: Power Reg & Filter   [LT3045 (+12V), LT3094 (-12V), LT3045 (+5V_DAC)]  -> PGND / AGND   |
+---------------------------------------------------------------------------------------------------+
  | ±12V Analog Bus                                                      | +5.0V_DAC + SPI (DGND)
  v                                                                      v
+-----------------------+    +----------------------+    +-------------------------+    +----------+
| ZONE 1: Input Triax   |--->| ZONE 2: High-Z U1/U2 |--->| ZONE 4: Stage-2 U3 Diff |--->| ZONE 9:  |
| & ESD/RFI Protection  |    | & ZONE 7: Guard Drv  |    | + LT5400-6 + Cf Cutouts |    | Output   |
| (CHASSIS/Triax Guard) |    | (Guard Rings L1/L2)  |    | + R_out_iso (22R/49.9R) |    | & BNC/ADC|
+-----------------------+    +----------------------+    +-------------------------+    +----------+
                                  |           ^                       ^
                                  v           |                       | REF_BUF
                       +--------------------+ |         +-------------------------+
                       | ZONE 3: Kelvin Tap | |         | ZONE 5 & 6: Cal & Ref   |
                       | Gain Ladder &      |-+         | ADR4525B -> OPA189 ->   |
                       | SIL05-1A72 Relays  |           | AD5542A -> 7k:1k ->     |
                       +--------------------+           | 10k/1uF WIMA -> OPA189  |
                                  ^                     +-------------------------+
                                  | Coil Drive (PGND, >=15mm from Zone 1/2)
                       +----------------------------------------------------------+
                       | ZONE 8: Digital Control / Relay Drivers / SPI Isolation  |
                       +----------------------------------------------------------+
```

---

## 2. 4-Layer Stackup & Grounding/Shielding Architecture

| Layer | Assignment | Zone 1–2 (`INP/INN`) Rule | Zone 3–6 (`Stage-2 & Cal`) Rule | Zone 8/10 (`Relay Coils / SPI / PSU`) |
| :--- | :--- | :--- | :--- | :--- |
| **L1 (Top)** | Precision Signal + Driven `SHLD_GUARD` Rings | Symmetric diff traces (`0.20 mm`, `0.50 mm` gap) surrounded by continuous unmasked `SHLD_GUARD` ring | Short feedback routing (`Cf` right across `Rf`); `WIMA 1uF` film LPF isolated from SPI | Relay coil & SPI routing confined to board bottom/right edge |
| **L2 (Inner 1)** | Continuous `AGND` Reference Plane | **MANDATORY `AGND` CUTOUT** under `INP/INN` + replace with solid `SHLD_GUARD` shield island! | Solid `AGND` EXCEPT **`0.8x1.5 mm` anti-pad cutouts directly under `U3` Pin 2 (`INV3`) & Pin 3 (`NON3`)** | `PGND`/`DGND` separated by `>= 2 mm` moat except star tie under `U_DAC` & LDO entry |
| **L3 (Inner 2)** | Split Analog Power Rails (`+12V`, `-12V`, `+5V_DAC`) | Cut back `1.5 mm` from input Triax zone | Star power buses under `U1..U3`, `U_CAL` w/ `100 nF` decoupling at `< 2 mm` | Separate `+5V_COIL` plane away from analog signal core |
| **L4 (Bottom)** | Return / Test Points / Thermal Slugs | Clean guard shield under L2 | Tie `LT5400` Exposed Pads (`MS8E`) directly to `AGND` w/ 4-via thermal grid | BNC chassis ground stud connects to `CHASSIS_GND` ONLY at enclosure entry |

### Grounding Architecture Rules (No Discriminate Ties!)
1. **`AGND` (Analog Signal Ground):** Clean quiet return for `R_div2`, `C_lpf`, `C_esd` (or clamp reference), `R_bias = 1 GOhm`, `Rf2` (via `XU_CAL`), and `Rload` return.
2. **`SHLD_GUARD` (Bootstrapped Driven Guard):** Driven by `X_GUARD` through `R_giso = 47 Ohm` (`C_gbw = 470 pF`). Connects **ONLY** to the middle triaxial connector shells (`J_INP, J_INN`) and PCB guard rings around `INP_EXT/INN_EXT/INP_F/INN_F`. **NEVER tie `SHLD_GUARD` to `AGND` or `CHASSIS_GND`.**
3. **`CHASSIS_GND` (Enclosure Earth):** Connects to outer coaxial shields of `J_INP`, `J_INN`, and `J_OUT` at the front panel bulkhead. Bonds to `AGND` through a **single star tie** (`0 Ohm` link / optional `10 nF // 100 Ohm` HF shunt jumper) at the rear LDO entry to prevent input ground loops (`50/60 Hz` hum).
4. **`PGND` / `DGND`:** Carries `10 mA` reed relay coil currents (`SIL05-1A72`) and `AD5542A` SPI edges; returns strictly to the PSU entry star point without crossing beneath `Zone 1` or `Zone 2`.

---

## 3. Critical Quantitative Layout Constraints

1. **Differential Trace Symmetry (`DeltaC_cm <= 0.2 pF`, Length `DeltaL <= 0.2 mm`):** Physical MC (`cmrr_pcb_physical_mc.csv`) proved `1 MHz` CMRR passes `100%` (`63.0 dB` min) at `DeltaC_cm <= 0.2 pF`, but **drops to `93.2%` (`53.5 dB` min, FAIL)** at `0.5 pF` asymmetry. Route `INP` and `INN` strictly symmetric (`0.20 mm` width, `>= 0.50 mm` clearance — standard 4/4 mil fab safe) with mirror-matched ESD/TMUX pads.
2. **Stage-2 Feedback Stray Control (`C_fb_stray ~ 0.4 pF`, `Cf_disc = 1.8 pF` in Mode 2):** Keep `INV3`/`Rf1`/`Cf1` and `NON3`/`Rf2`/`Cf2` trace lengths `<= 6 mm`, cut `L2 AGND` directly under `U3` Pins 2 & 3, and populate **`1.8 pF` (`1%` C0G)** in Mode 2 (`2.2 pF` total nominal).
3. **Output Load Stability Guardrail:** Keep direct PCB trace from `U3 VOUT` to ADC driver `< 50 pF`, **OR** populate **`R_out_iso = 22 Ohm`** inside dual-feedback loop (`PM >= 68°` up to `100 pF`) — and place a **`49.9 Ohm` series isolation pad** before any external BNC jack (`J_OUT`) so connecting a `250 pF–1 nF` coax cable cannot trigger the unisolated `17.4 MHz` oscillation discovered in Audit 1.
4. **Relay Thermal EMF & Decoupling:** Keep reed relays (`SIL05-1A72-71D`) **`>= 15 mm`** from Zone 1/2 input nodes and place symmetrically so coil heating induces zero differential thermocouple gradient across `R1a/R1b` or `INP/INN`.
5. **No-Clean Flux / Guard Keepout:** Use ultra-low-residue solder flux + deionized rinse, and place soldermask keepout + machined guard slots between `INP/INN` (`1 GOhm` bias) and surrounding ground/supply traces.

---

## 4. Test-Point Plan (Non-Intrusive Prototype Debug Access)
- **Active Probe Pads (Low-Cap Ground Springs on Top Layer):** `TP_INP`, `TP_INN` (**ONLY via `100 kOhm` isolated test stub or depopulated jumper — NEVER leave permanent hanging test-point metal on high-Z input!**), `TP_VO1`, `TP_VO2`, `TP_SHLD`, `TP_MID_CM`, `TP_VOUT` (via `49.9 Ohm` probe isolation!).
- **Low-Speed / DC DMM Grabbers:** `TP_VREF_2V5`, `TP_V_BIP`, `TP_V_LPF` (buffered post-`XU_CAL` at `TP_REF_BUF` ONLY — **do NOT probe high-Z `V_LPF_NODE` directly with a `10 MOhm` DMM!**), `TP_VCC_12P`, `TP_VEE_12N`, `TP_VDD_5V`, `TP_AGND_STAR`.
