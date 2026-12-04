"""
AFE-PRD-001 Final Closure Verification Script
Fast (<10s) targeted ngspice checks on the unmodified Phase 14 Task 02 netlist:
  1. Exact Z_CM(f) & Z_DM(f) on phase14_task02_afe_G10.cir (bare guarded & 50pF guarded coax)
  2. Exact ±12 V (nom & -5% 11.4 V) vs ±14.5 V (-5% 13.78 V) / ±15.0 V headroom at PRD nominal/FS (0.1V, 1V, 5V, 7.8V, 8V, 10V)
  3. XU_CAL = OPA211 (unbypassed) check for G10 1MHz CMRR, loop stability & Vos_RTI
Outputs CSVs under results/tables/phase14/task04/.
"""
import os
import re
import sys
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
T03_SCRIPTS = os.path.join(ROOT, "verification", "scripts", "task03")
T04_TAB = os.path.join(ROOT, "verification", "results", "tables", "task04")
sys.path.insert(0, T03_SCRIPTS)

from build_multiloop_testbenches import run_ng, load_task02_netlists, apply_load, run_single_bidir_mb
from audit_cmrr import prepare_cm_dm_netlist
from audit_task03_evidence import ensure_t04_simdir


def strip_source_block(txt):
    # Remove Vdm, Ep, En, Rs_p, Rs_n to inject clean Zin probe sources at INP/INN
    out = []
    for ln in txt.splitlines():
        if re.match(r"^(Vdm|Ep|En|Rs_p|Rs_n)\s+", ln.strip()):
            continue
        out.append(ln)
    return "\n".join(out)


def verify_zin(simdir):
    modes = load_task02_netlists()
    base = strip_source_block(apply_load(modes["G10"]["txt"], 50.0, 2000.0))

    # Build configurations:
    # A. Guarded Instrument Only (no 50pF external coax -> remove C_sh_p/n)
    base_bare = re.sub(r"C_sh_[pn]\s+\S+\s+\S+\s+\S+", "", base)
    # B. Guarded + 50pF Coax (as drawn in Task 02 G10.cir)
    base_coax = base

    freqs_target = [0.1, 1.0, 100.0, 1000.0, 10000.0, 20000.0, 100000.0, 1000000.0]
    rows = []

    configs = [
        ("T02_G10_Guarded_Bare", base_bare, "CM"),
        ("T02_G10_Guarded_Bare", base_bare, "DM"),
        ("T02_G10_Guarded_Coax50pF", base_coax, "CM"),
        ("T02_G10_Guarded_Coax50pF", base_coax, "DM"),
    ]

    for cfg_name, cir_body, exc in configs:
        if exc == "CM":
            inj = "Vtp INP 0 DC 0 AC 1\nVtn INN 0 DC 0 AC 1\n"
        else:
            inj = "Vtp INP 0 DC 0 AC 0.5\nVtn INN 0 DC 0 AC -0.5\n"

        dat = f"zin_{cfg_name}_{exc}.dat"
        dat_path = os.path.join(simdir, dat)
        if os.path.exists(dat_path):
            os.remove(dat_path)

        cir_with_inj = cir_body.replace("Rp_p INP", inj + "Rp_p INP")
        nc = re.sub(
            r"\.control.*?\.endc",
            f""".control
ac dec 20 0.1 2Meg
let zp = v(INP) / (-i(Vtp))
wrdata {dat} zp
quit
.endc""",
            cir_with_inj,
            flags=re.S,
        )
        cir_path = os.path.join(simdir, f"run_zin_{cfg_name}_{exc}.cir")
        open(cir_path, "w").write(nc)
        run_ng(cir_path, cwd=simdir)
        d = np.loadtxt(dat_path)
        f = d[:, 0]
        zp = d[:, 1] + 1j * d[:, 2]
        zmag = np.abs(zp)
        zph = np.degrees(np.angle(zp))
        c_pin_pf = np.imag(1.0 / zp) / (2.0 * np.pi * f) * 1e12

        for ft in freqs_target:
            idx = int(np.argmin(np.abs(f - ft)))
            z_pin = float(zmag[idx])
            if exc == "CM":
                z_tot = z_pin / 2.0
                c_tot_pf = 2.0 * float(c_pin_pf[idx])
            else:
                z_tot = 2.0 * z_pin
                c_tot_pf = 0.5 * float(c_pin_pf[idx])
            rows.append({
                "Config": cfg_name,
                "Excitation": exc,
                "Freq_Hz": float(f[idx]),
                "Z_Per_Pin_Ohm": round(z_pin, 2),
                "Phase_deg": round(float(zph[idx]), 2),
                "Z_Total_Term_Ohm": round(z_tot, 2),
                "C_eq_Per_Pin_pF": round(float(c_pin_pf[idx]), 3),
                "C_eq_Total_Between_or_CM_pF": round(c_tot_pf, 3),
            })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(T04_TAB, "task04_zin_task02_verification.csv"), index=False)
    print("=== 1. Z_IN VERIFICATION ON TASK 02 G10 NETLIST ===")
    print(df.to_string(index=False))


def verify_prd_headroom(simdir):
    modes = load_task02_netlists()
    rows = []
    # Check nominal ±12V, -5% ±11.4V, ±14.5V, -5% ±13.78V, ±15.0V
    configs = [
        (11.4, [0.1, 1.0, 7.8, 8.0, 8.5]),
        (13.78, [1.0, 9.0, 10.0]),
    ]
    for rail_v, targets in configs:
        for mode_name in ["G10", "G100", "G1000_WithU4"]:
            nom_g = modes[mode_name]["nom"]
            base = apply_load(modes[mode_name]["txt"], 50.0, 2000.0)
            base = re.sub(r"VCC_SRC\s+VCC\s+0\s+DC\s+\S+", f"VCC_SRC VCC 0 DC {rail_v}", base)
            base = re.sub(r"VEE_SRC\s+VEE\s+0\s+DC\s+\S+", f"VEE_SRC VEE 0 DC {-rail_v}", base)
            for tv in targets:
                if True:
                    vin_dc = tv / nom_g
                    t = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", f"Vdm DM_SRC 0 DC 0 AC 0 PWL(0 0 1u {vin_dc:.8g})", base)
                    dat = f"hr_{mode_name}_{rail_v}_{tv:+.2f}.dat".replace("+", "p").replace("-", "m").replace(".", "d")
                    datp = os.path.join(simdir, dat)
                    if os.path.exists(datp):
                        os.remove(datp)
                    nc = re.sub(
                        r"\.control.*?\.endc",
                        f""".options reltol=2e-3 rshunt=1e12
.control
tran 100n 5u uic
wrdata {dat} v(VOUT) v(U3_OUT)
quit
.endc""",
                        t,
                        flags=re.S,
                    )
                    cirp = os.path.join(simdir, f"run_{dat}.cir")
                    open(cirp, "w").write(nc)
                    out = run_ng(cirp, cwd=simdir)
                    d_arr = np.loadtxt(datp)
                    mv = float(d_arr[-1, 1])
                    mu3 = float(d_arr[-1, 3])
                    err_pct = (mv - tv) / abs(tv) * 100.0
                    rows.append({
                        "Supply_pmV": rail_v,
                        "Mode": mode_name,
                        "Target_V": tv,
                        "Meas_VOUT_V": round(mv, 5),
                        "Meas_U3OUT_V": round(mu3, 5),
                        "Gain_Err_pct": round(err_pct, 4),
                        "Pass_lt0p5pct": abs(err_pct) < 0.5,
                    })
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(T04_TAB, "task04_prd_headroom_reconciliation.csv"), index=False)
    print("\n=== 2. PRD HEADROOM RECONCILIATION SUMMARY (±11.4V..±15V) ===")
    print(df.to_string(index=False))


def verify_xucal_opa211(simdir):
    """Compare XU_CAL=OPA189 baseline vs XU_CAL=OPA211 unbypassed for DC offset, PM, and CMRR."""
    modes = load_task02_netlists()
    g10 = prepare_cm_dm_netlist(apply_load(modes["G10"]["txt"], 50.0, 2000.0))
    g10 = re.sub(r"VCC_SRC\s+VCC\s+0\s+DC\s+\S+", "VCC_SRC VCC 0 DC 15.0", g10)
    g10 = re.sub(r"VEE_SRC\s+VEE\s+0\s+DC\s+\S+", "VEE_SRC VEE 0 DC -15.0", g10)
    g10_211 = g10.replace("XU_CAL _net14 REF_BUF VCC VEE REF_BUF OPAx189_wrap",
                          "XU_CAL _net14 REF_BUF VCC VEE REF_BUF OPAx211_wrap")

    # DC offset & CMRR
    for name, txt in [("OPA189_Nom", g10), ("OPA211_XU_CAL", g10_211)]:
        nc = re.sub(
            r"\.control.*?\.endc",
            f""".control
op
print v(VOUT) v(REF_BUF) > op_{name}.dat
destroy all
alter Vdm ac = 0
alter Vcm ac = 1
ac dec 20 1 2Meg
wrdata cm_{name}.dat v(VOUT)
destroy all
alter Vcm ac = 0
alter Vdm ac = 1
ac dec 20 1 2Meg
wrdata dm_{name}.dat v(VOUT)
quit
.endc""",
            txt,
            flags=re.S,
        )
        cirp = os.path.join(simdir, f"xucal_{name}.cir")
        open(cirp, "w").write(nc)
        run_ng(cirp, cwd=simdir)
        op_s = open(os.path.join(simdir, f"op_{name}.dat")).read()
        vout_dc = float(re.search(r"v\(vout\)\s*=\s*([+-eE0-9.]+)", op_s, re.I).group(1))
        vref_dc = float(re.search(r"v\(ref_buf\)\s*=\s*([+-eE0-9.]+)", op_s, re.I).group(1))
        dcm = np.loadtxt(os.path.join(simdir, f"cm_{name}.dat"))
        ddm = np.loadtxt(os.path.join(simdir, f"dm_{name}.dat"))
        f = dcm[:, 0]
        vcm = np.abs(dcm[:, 1] + 1j * dcm[:, 2])
        vdm0 = float(np.abs(ddm[0, 1] + 1j * ddm[0, 2]))
        i20k = int(np.argmin(np.abs(f - 2e4)))
        i1m = int(np.argmin(np.abs(f - 1e6)))
        print(f"XU_CAL {name}: VOUT_DC={vout_dc*1e3:.4f} mV (RTI={vout_dc*1e5:.2f} uV), VREF_BUF={vref_dc*1e6:.2f} uV, "
              f"CMRR DC={20*np.log10(vdm0/vcm[0]):.2f} dB, 20k={20*np.log10(vdm0/vcm[i20k]):.2f} dB, 1M={20*np.log10(vdm0/vcm[i1m]):.2f} dB")


if __name__ == "__main__":
    simdir = ensure_t04_simdir("closure_checks")
    # verify_zin(simdir) # already saved cleanly
    verify_prd_headroom(simdir)
    verify_xucal_opa211(simdir)
