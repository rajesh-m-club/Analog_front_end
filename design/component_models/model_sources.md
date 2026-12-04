# SPICE Model Sources, Verification & Compatibility Notes

All active manufacturer SPICE macromodels are stored locally in `models/opamp_models/` and `models/resistor_models/` to guarantee offline reproducibility.

## 1. Raw Downloaded / Extracted Official Models (`models/opamp_models/`)

| Model File | Subcircuit Name | Pin Order | Source | Release Date |
|---|---|---|---|---|
| `OPA161X.LIB` | `OPA161x` | `IN+ IN- VCC VEE OUT` | TI `sbom396` (`https://www.ti.com/lit/zip/sbom396`) | 24-Aug-2022 |
| `OPAX211.LIB` | `OPAx211` | `IN+ IN- VCC VEE OUT` | TI `sbombw8` (`https://www.ti.com/lit/zip/sbombw8`) | 15-Jun-2022 |
| `OPAX210.LIB` | `OPAx210` | `IN+ IN- VCC VEE OUT` | TI `sbomat3` (`https://www.ti.com/lit/zip/sbomat3`) | 04-May-2022 |
| `OPAX828.LIB` | `OPAx828` | `IN+ IN- VCC VEE OUT` | TI `sbomaj0` (`https://www.ti.com/lit/zip/sbomaj0`) | 02-Sep-2022 |
| `OPAX189.LIB` | `OPAx189` | `IN+ IN- VCC VEE OUT` | TI `sbomae9` (`https://www.ti.com/lit/zip/sbomae9`) | 21-Jun-2022 |
| `INA849.LIB` | `INA849` | `IN+ IN- VCC VEE OUT REF RG+ RG-` | TI `sbombj7` (`https://www.ti.com/lit/zip/sbombj7`) | 18-Jul-2022 |
| `THS4551.LIB` | `THS4551` | `IN+ IN- OUT+ OUT- VOCM VCC VEE` | TI `sbomb92` (`https://www.ti.com/lit/zip/sbomb92`) | 10-Jun-2021 |
| `AD8675.LIB` | `AD8675` | `IN+ IN- VCC VEE OUT` | Extracted from pre-existing ADI `LTspiceXVII/lib/sub/ADI.lib` | ADI Legacy |
| `LT5400.lib` | `LT5400-1..-6` | `1..8` (4 isolated resistors) | Copied from pre-existing ADI `LTspiceXVII/lib/sub/LT5400.lib` | 2012 |

## 2. Critical `ngspice-46` Compatibility Patch (`models/opamp_models/ngspice/`)

During Phase 2 model verification (`python/verify_models.py`), running the unpatched TI Green-Williams-Lis macromodels in `ngspice-46` revealed an important simulator dialect mismatch:
- **Issue:** TI PSpice models declare internal noiseless helper resistors using `.MODEL R_NOISELESS RES (T_ABS=-273.15)`. While PSpice suppresses thermal noise when `T_ABS=-273.15`, `ngspice-46` ignores `T_ABS` on resistor `.MODEL` cards and evaluates thermal noise at the global circuit temperature ($300.15\text{ K}$), inflating simulated op-amp noise from $1.1\text{ nV}/\sqrt{\text{Hz}}$ to $\sim 56\text{ nV}/\sqrt{\text{Hz}}$.
- **Fix:** In `models/opamp_models/ngspice/`, each `.LIB` has `T_ABS=-273.15` replaced with `NOISY=0` (`.MODEL R_NOISELESS RES (NOISY=0)`), verified via `simulations/smoke_test/nl_test.cir` to yield exact zero thermal noise for helper resistors while leaving `VNSE` and `FEMT` noise generators active.
- **Additional Startup Requirement:** `.spiceinit` and `spice.rc` in `AFE_PRD_001/` set `set ngbehavior=psa` before netlist parsing so PSpice `VALUE={...}`, `TEMP`, `VSWITCH`, and `POLY(...)` constructs parse cleanly.

## 3. Verified `ngspice-46` Model Smoke-Test Results ($G=10, R_f=900\text{ }\Omega, R_g=100\text{ }\Omega, V_S=\pm 5\text{ V}$ unless noted)

| Model | $V_S$ (V) | $V_{out,DC}$ ($\mu\text{V}$) | $G_{DC}$ (V/V) | $f_{-3\text{dB}}$ (MHz) | Total RTI Noise @1kHz ($\text{nV}/\sqrt{\text{Hz}}$) | Extracted Op-Amp $e_n$ ($\text{nV}/\sqrt{\text{Hz}}$) | Datasheet $e_n$ ($\text{nV}/\sqrt{\text{Hz}}$) |
|---|---|---:|---:|---:|---:|---:|---:|
| `OPA161x` | $\pm 5$ | +1013.5 | 10.000 | 10.00 | 1.755 | 1.260 | 1.1 |
| `OPAx211` | $\pm 5$ | +208.4 | 10.000 | 10.00 | 1.750 | 1.254 | 1.1 |
| `OPAx210` | $\pm 5$ | +40.2 | 10.000 | 2.00 | 2.577 | 2.269 | 2.2 |
| `OPAx828` | $\pm 5$ | +217.5 | 10.000 | 5.01 | 4.184 | 4.002 | 4.0 |
| `OPAx189` | $\pm 5$ | -12.4 | 10.000 | 0.794 | 5.340 | 5.199 | 5.2 |
| `AD8675` | $\pm 5$ | -1111.0 | 10.000 | 1.26 | 3.066 | 2.813 | 2.8 |
| `INA849` | $\pm 5$ | +110.0 | 10.000 | 25.12 | 5.768 | 5.768 (incl. out stage) | ~5.8 (at G=10) |
| `THS4551` | $\pm 2.5$ | +223.1 | 10.000 | 14.13 | 4.704 | 3.3 (after $R_g$ removal) | 3.3 |

*Note on Analog Devices Web Downloads:* Direct CLI download from `analog.com` timed out due to CDN bot filtering; therefore ADI models are represented via `AD8675.LIB` and `LT5400.lib` from the verified local `LTspiceXVII` installation, while `ADA4898-1`, `AD8421`, `ADA4528-1`, `AD797`, and `ADA4945-1` are evaluated via verified published datasheet parameters in Python analytical models.
