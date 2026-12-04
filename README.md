# AFE-PRD-001 — Wideband Precision Differential Analog Front End

**Selected Architecture:** **Option B** — Unified 3-Stage Precision INA (`U1–U3` `OPA211` + Active Triax Guard + Inline `U4` `OPA828` Dual-Feedback Output Buffer across `G10, G100, G1000` + `AD5542A` Bipolar Offset Calibration + Task 04 `±14.5 V / +5.0 V` Split LDO & `REF_BUF` `1 MHz` CMRR ECO)  
**Design Freeze Verdict:** **`Architecture conditionally frozen with documented deviations`**

> **Verification Boundary (`HARDWARE-VERIFIED = NONE`):**
> All electrical performance metrics reported in this repository are **simulated (`ngspice-46`)**, **analytically derived**, **Monte Carlo statistical (`N = 500` / `N = 1,000`)**, or **datasheet-supported**. No physical PCB has been fabricated or measured in hardware. **`REQ-16` (THD)** and **`REQ-20` (`0–50 °C` full silicon behavior)** remain **`NOT VERIFIED`** pending Rev 1 hardware bench testing.

---

## Key Verified Performance Summary (`Option B` + Task 04 ECOs)

| Parameter | Target (`PRD Rev 0.2`) | Verified Result (`G10` / `G100` / `G1000_WithU4`) | Evidence & Status |
|---|---|---|---|
| **DC / AC Gain (`REQ-06..08`)** | `10, 100, 1000 V/V ±0.1%` | `9.99944` (`-0.0056%`) / `99.99324` (`-0.0068%`) / `999.54514` (`-0.0455%`) | `SIMULATED` + `MC` (**PASS**, `100%` post-cal) |
| **Flatness BW `±0.5 dB` / `-3 dB`** | `≥ 1.0 MHz / 500 kHz / 100 kHz` | `1.248 / 3.139 MHz`, `1.112 / 2.797 MHz`, `289.5 / 817.4 kHz` | `SIMULATED` + `MC` (**PASS**, `100%` yield) |
| **RTI Noise @ `1 kHz` (`R_s = 100 Ω`)** | `≤ 5.0 nV/√Hz` (`≤ 10 µVrms`) | `2.732 / 2.464 / 2.299 nV/√Hz`; `2.717 / 2.441 / 2.275 µVrms` | `SIMULATED` + `ANALYTIC` (**PASS ≤1 kΩ**, **CR-002** @ `10 kΩ`: `17.93 nV`) |
| **CMRR (`DC / 20 kHz / 1 MHz`)** | `≥ 100 / 80 / 60 dB` | `100%` `N=1000` @ `DC` & `20 kHz`; **`99.8%`** `G10 @ 1 MHz` (`REF_BUF` ECO), `99.9%` `G100`, `100%` `G1000` | `SIMULATED` + `MC` (**PASS w/ Task 04 `REF_BUF` ECO**) |
| **MIMO Stability (`10 pF – 1 nF`)** | `PM ≥ 45°`, `Peak ≤ 1 dB` | `≥ 56.88°` nom, `≥ 56.43°` true-`-20%` GBW (`C_C5`), `0` CW encirclements, `0.000 dB` peak | `SIMULATED` + `ANALYTIC` (**PASS**, incl. `50 Ω \|\| 1 nF`) |
| **Input Impedance (`REQ-04`)** | `≥ 10 MΩ` across BW | Bare CM: `45.37 MΩ @ 1k`, `45.37 kΩ @ 1M` (`3.5 pF`); DM: `6.06 MΩ @ 1k`, `6.00 kΩ @ 1M` (`26.25 pF`) | `SIMULATED` + `ANALYTIC` (**FAIL -> `CR-001`**, `15.9 fF` limit) |
| **Supply Rails & Output Swing** | `±1 Vpk FS` (`±10 V` ext) | **`±14.5 V` (`LT3045/LT3094`) + `+5.0 V` (`AD5542A`)**: passes `±10.0 V` at `-5%` (`±13.78 V`), `Tj ≤ 57.3 °C` | `SIMULATED` + `DS` (**PASS**) |
| **THD & `0–50 °C` Silicon (`REQ-16, 20`)** | `≤ 0.1%`, `0–50 °C` | Behavioral `.LIB` models omit Class-AB THD and `Ib(T)/GBW(T)/CMRR(T)/Ileak(T)` | **`NOT VERIFIED`** (Mandatory Rev 1 Bench Gate) |

---

## Repository Organization

```
AFE-PRD-001/
├── README.md, LICENSE, .gitignore, .spiceinit
├── requirements/              # Frozen PRD Rev 0.2, verification matrix & formal CR-001/CR-002
├── design/
│   ├── schematics/            # Task 02 Qucs-S .sch schematics + symbol wrappers + Task 04 ECO delta note
│   ├── netlists/              # Portable SPICE .cir decks (task02_baseline & final_optionB_14p5V)
│   ├── component_models/      # Redistributable behavioral cal lib + vendor download/patch setup
│   ├── design_configuration/  # Frozen Option B parameters, split rails, and Task 04 ECO spec
│   └── bom/                   # Authoritative Rev 1 prototype BOM (CSV)
├── verification/
│   ├── scripts/               # Task 02, Task 03, and Task 04 Python/ngspice verification suites
│   ├── results/               # Verified CSV tables (N=1000 MC, MIMO stability, Task 04 audits) & plots
│   └── reports/               # Task 02, Task 03, and Final Closure deliverables
├── engineering_analysis/      # First-principles mathematical derivations (INA, noise, CMRR, BW)
├── pcb/                       # 4-layer PCB constraints, critical nets, layout checklist & ECO addendum
└── documentation/
    └── learning_guide/        # Complete 55-page Engineering Learning Guide (PDF + Markdown + 12 figures)
```

---

## Reproducing SPICE Simulations Locally

> **Notice on Proprietary Vendor Models:** Texas Instruments (`OPAx211`, `OPAx828`, `OPAx189`) and Analog Devices (`LT5400`) SPICE `.LIB` files carry *"All rights reserved"* copyright headers and are **excluded** from GitHub. Follow `design/component_models/VENDOR_MODELS_SETUP.md` first to populate `design/component_models/vendor_local/` from official manufacturer websites (~2 minutes).

### Prerequisites
* **Qucs-S / ngspice-46** (`ngspice_con` available on `PATH` or set `NGSPICE_BIN`)
* **Python 3.10+** with `numpy`, `scipy`, `pandas`, `matplotlib`

### Quick Verification Steps
1. **Fetch & Patch Vendor Models Locally:**
   Follow [design/component_models/VENDOR_MODELS_SETUP.md](design/component_models/VENDOR_MODELS_SETUP.md) and run:
   ```bash
   python design/component_models/patch_vendor_models.py
   ```
2. **Run Final Frozen Option B Netlists (`±14.5 V`, unified `U4`, `REF_BUF` ECO):**
   From `AFE-PRD-001/design/netlists/final_optionB_14p5V/`:
   ```bash
   ngspice_con -b phase14_final_optionB_afe_G10.cir
   ngspice_con -b phase14_final_optionB_afe_G100.cir
   ngspice_con -b phase14_final_optionB_afe_G1000.cir
   ```
   *(Ensure `AFE-PRD-001/.spiceinit` is copied or referenced in the working directory so `set ngbehavior=psa` is active.)*
3. **Inspection of Frozen Results Without Re-Running SPICE:**
   All pre-verified simulation metrics, ablation studies, and Monte Carlo CSVs reside under `verification/results/tables/` and are summarized in `verification/reports/final/AFE_PRD_001_Final_Engineering_Report.md`.
