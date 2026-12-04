# Third-Party Vendor SPICE Models — Download & `ngspice-46` Patch Instructions

Per manufacturer copyright terms (**`All rights reserved`**, no third-party public redistribution grant), proprietary TI and ADI `.LIB` files are **not** included in this GitHub repository. To run SPICE netlists locally, obtain the official vendor files and place them in `design/component_models/vendor_local/`.

## 1. Official Download Sources

| Part | Subcircuit | Official Vendor Archive | Target Local Filename |
|---|---|---|---|
| **TI OPA211** | `OPAx211` | `https://www.ti.com/lit/zip/sbombw8` (`OPAx211.LIB`) | `vendor_local/OPAX211.LIB` |
| **TI OPA828** | `OPAx828` | `https://www.ti.com/lit/zip/sbomaj0` (`OPAx828.LIB`) | `vendor_local/OPAX828.LIB` |
| **TI OPA189** | `OPAx189` | `https://www.ti.com/lit/zip/sbomae9` (`OPAx189.LIB`) | `vendor_local/OPAX189.LIB` |
| **ADI LT5400** *(opt.)* | `LT5400-1..-6` | Included in Analog Devices **LTspice** (`lib/sub/LT5400.lib`) | `vendor_local/LT5400.lib` |

*(Optional comparison models evaluated during architecture screening: `INA849` `sbombj7`, `OPA1612` `sbom396`, `OPAx210` `sbomat3`, `THS4551` `sbomb92`.)*

## 2. Mandatory `ngspice-46` Compatibility Patch (`T_ABS=-273.15` -> `NOISY=0`)

TI Green-Williams-Lis PSpice macromodels suppress helper resistor noise using `.MODEL R_NOISELESS RES (T_ABS=-273.15)`. `ngspice-46` ignores `T_ABS` on `.MODEL RES` cards, inflating simulated op-amp voltage noise from `1.1 nV/rtHz` to `~56 nV/rtHz`.

After placing the extracted `.LIB` files inside `design/component_models/vendor_local/`, run:
```bash
python design/component_models/patch_vendor_models.py
```
This script replaces `T_ABS=-273.15` with `NOISY=0` automatically in `vendor_local/` and ensures `.spiceinit` PSpice compatibility (`set ngbehavior=psa`).

## 3. True `±20%` GBW Corner Note (`Task 04` Audit)
If running `±20%` GBW corner audits, scale the main Miller integrator capacitor **`C_C5` (`CLAMP` to `MID`: `10.70N` in OPAX211, `38.43N` in OPAX828)** by `1.25×` / `0.833×` (`±20%` GBW shift), NOT `C_C1` (`19.89F`), which leaves GBW invariant.
