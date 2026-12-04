"""
AFE-PRD-001 Phase 14 Task 03 — Script 6: Work Package E (CMRR & Differential Symmetry Audit)
Directly audits exported Task 02 netlists (G10, G100, G1000_Ref, G1000_WithU4) vs Task 01 G10:
  1. Deterministic CMRR (1 Hz, 1 kHz, 20 kHz, 100 kHz, 1 MHz) cleanly defining reference plane:
     Ep/En driven in-phase by Vcm=1V AC (Vdm=0), measuring VOUT_AFE rejection:
     CMRR_dB = 20*log10(|VOUT_dm / Vdm| / |VOUT_cm / Vcm|).
  2. Checks U4 asymmetry sensitivity (U4 passives +/-5%, REF_BUF = +0.3V DC bias, CM-to-DM check).
  3. Runs N = 1,000 real SPICE Monte Carlo sweeps per architecture/resistor-grade in ngspice
     (chunks of 100 alter iterations), saving full 1,000-sample distributions + summary stats.
"""
import os
import re
import subprocess
import numpy as np
import pandas as pd
from build_multiloop_testbenches import (
    NGSPICE, ROOT, T03_TAB, ensure_simdir, run_ng, load_task02_netlists, apply_load,
)

T01_NET = os.path.join(ROOT, "verification", "_sim_work", "task01")


def prepare_cm_dm_netlist(txt):
    """Adds independent Vcm & Vdm control sources on top of exact exported Task 02 netlist."""
    t = txt.replace(
        "Vdm DM_SRC 0 DC 0 SIN(0 1 1K 0 0 0) AC 1 ACPHASE 0",
        "Vdm DM_SRC 0 DC 0 AC 1\nVcm CM_SRC 0 DC 0 AC 0",
    )
    t = re.sub(r"Ep\s+_net0\s+0\s+DM_SRC\s+0\s+0\.5", "Ep _net0 CM_SRC DM_SRC 0 0.5", t)
    t = re.sub(r"En\s+_net1\s+0\s+DM_SRC\s+0\s+-0\.5", "En _net1 CM_SRC DM_SRC 0 -0.5", t)
    return t


def run_det_cmrr_and_u4_check(modes, simdir):
    t01_g10 = apply_load(open(os.path.join(T01_NET, "G10", "phase14_rev1_afe_G10.cir")).read(), 50.0, 2000.0)
    cases = [
        ("G10_Task01_U3", 10.0, t01_g10, False),
        ("G10_Task02",    10.0, apply_load(modes["G10"]["txt"], 50.0, 2000.0), True),
        ("G100_Task02",  100.0, apply_load(modes["G100"]["txt"], 50.0, 2000.0), True),
        ("G1000_Ref",   1000.0, apply_load(modes["G1000_Ref"]["txt"], 50.0, 2000.0), False),
        ("G1000_WithU4",1000.0, apply_load(modes["G1000_WithU4"]["txt"], 50.0, 2000.0), True),
    ]
    rows = []
    for cname, g_nom, raw_t, has_u4 in cases:
        t = prepare_cm_dm_netlist(raw_t)
        # Run 1: Nominal ideal resistors + balanced inputs
        variants = [("Nominal_IdealR", t)]
        if has_u4:
            # Test extreme +5% / -5% U4 passive tolerance asymmetry & +0.3V cal offset
            tu = re.sub(r"(R_u4_pre\s+\S+\s+\S+\s+)1\.5K", r"\g<1>1.575K", t)
            tu = re.sub(r"(C_u4_pre\s+\S+\s+\S+\s+)22P", r"\g<1>23.1P", tu)
            tu = re.sub(r"(R_u4_fb\s+\S+\s+\S+\s+)1\.5K", r"\g<1>1.425K", tu)
            tu = re.sub(r"(C_u4_fb\s+\S+\s+\S+\s+)22P", r"\g<1>20.9P", tu)
            variants.append(("U4_Passives_pm5pct_Asym", tu))
            tcal = re.sub(r"V_ADR\s+(\S+)\s+0\s+DC\s+0", r"V_ADR \1 0 DC 2.5", t)
            tcal = re.sub(r"V_DAC_UNI\s+(\S+)\s+0\s+DC\s+0", r"V_DAC_UNI \1 0 DC 2.5", tcal)
            variants.append(("Cal_Offset_Plus312mV", tcal))

        for vtag, vt in variants:
            cm_f = os.path.join(simdir, f"det_cm_{cname}_{vtag}.dat")
            dm_f = os.path.join(simdir, f"det_dm_{cname}_{vtag}.dat")
            for p in (cm_f, dm_f):
                if os.path.exists(p):
                    os.remove(p)
            nc = re.sub(
                r"\.control.*?\.endc",
                f""".control
alter Vdm ac = 0
alter Vcm ac = 1
ac dec 10 1 1Meg
wrdata {os.path.basename(cm_f)} v(VOUT) v(U3_OUT)
destroy all
alter Vcm ac = 0
alter Vdm ac = 1
ac dec 10 1 1Meg
wrdata {os.path.basename(dm_f)} v(VOUT)
quit
.endc""",
                vt, flags=re.S,
            )
            open(os.path.join(simdir, f"det_{cname}_{vtag}.cir"), "w").write(nc)
            run_ng(os.path.join(simdir, f"det_{cname}_{vtag}.cir"), cwd=simdir)
            dcm, ddm = np.loadtxt(cm_f), np.loadtxt(dm_f)
            f = dcm[:, 0]
            mcm = np.abs(dcm[:, 1] + 1j * dcm[:, 2])
            mdm = np.abs(ddm[:, 1] + 1j * ddm[:, 2])
            # CMRR referenced to DC DM gain (exact PRD definition)
            cmrr_db = 20.0 * np.log10(mdm[0] / np.maximum(mcm, 1e-12))
            rows.append({
                "Case": cname, "Variant": vtag, "Gain_DM_DC": round(mdm[0], 5),
                "CMRR_DC_1Hz_dB": round(cmrr_db[0], 2),
                "CMRR_1kHz_dB": round(cmrr_db[30], 2),
                "CMRR_20kHz_dB": round(cmrr_db[43], 2),
                "CMRR_100kHz_dB": round(cmrr_db[50], 2),
                "CMRR_1MHz_dB": round(cmrr_db[60], 2),
            })
    df_det = pd.DataFrame(rows)
    df_det.to_csv(os.path.join(T03_TAB, "task03_cmrr_deterministic.csv"), index=False)
    print("=== WP-E: DETERMINISTIC CMRR & U4 ASYMMETRY CHECK ===")
    print(df_det.to_string(index=False))


def _run_cmrr_chunk(task):
    gtag, start, end, cpath, simdir, g_dm_nom = task
    for attempt in range(2):
        run_path = cpath
        if attempt == 1:
            txt = open(cpath).read()
            txt = re.sub(r"(\.options\s+[^\n]*)", r"\1 rshunt=1e12 srcsteps=30", txt, count=1)
            if "rshunt=" not in txt:
                txt = txt.replace(".control", ".options rshunt=1e12 srcsteps=30\n.control", 1)
            run_path = cpath + ".retry.cir"
            open(run_path, "w").write(txt)
        r = subprocess.run([NGSPICE, "-b", run_path], cwd=simdir, capture_output=True, text=True, timeout=240)
        if r.returncode != 0:
            continue
        rows = []
        bad = False
        for ln in r.stdout.splitlines():
            if ln.startswith("CMC "):
                p = ln.split()
                if len(p) < 8:
                    bad = True
                    break
                idx = int(p[1])
                vals = [20.0 * np.log10(g_dm_nom / max(float(x), 1e-12)) for x in p[2:8]]
                rows.append((idx, vals))
        if not bad and len(rows) == (end - start):
            return rows
    raise RuntimeError(f"{gtag} chunk {start}: invalid/incomplete ngspice output after retry (got {len(rows)}/{end-start})")


def run_mc_cmrr(modes, simdir):
    # N = 1,000 SPICE Monte Carlo per group (parallel ngspice chunks)
    mc_groups = [
        ("G10_Task02_Foil0p005",  "G10",          9.99944,  1e-3, 1e-3, 18e-12, 0.00005, 0.10e-12, 0.50e-12, True,  14301),
        ("G10_Task02_LT5400A",    "G10",          9.99944,  1e-3, 1e-3, 18e-12, 0.00010, 0.10e-12, 0.50e-12, True,  14302),
        ("G100_Task02_LT5400A",   "G100",        99.99324,  1e-3, 5e-3, 4.7e-12,0.00010, 0.10e-12, 0.50e-12, True,  14303),
        ("G1000_Ref_LT5400A",     "G1000_Ref",  999.53747,  5e-2, 5e-3, 4.7e-12,0.00010, 0.10e-12, 0.50e-12, False, 14304),
        ("G1000_WithU4_LT5400A",  "G1000_WithU4",999.54507, 5e-2, 5e-3, 4.7e-12,0.00010, 0.10e-12, 0.50e-12, True,  14305),
    ]
    rin_map = {"G10": 2000.0, "G100": 1000.0, "G1000_Ref": 500.0, "G1000_WithU4": 500.0}
    rf_map = {"G10": 1000.0, "G100": 5000.0, "G1000_Ref": 5000.0, "G1000_WithU4": 5000.0}

    sum_rows = []
    raw_rows = []
    for gtag, mkey, g_dm_nom, _, _, cf_val, tol2, sig_dccm, sig_dcoax, has_u4, seed in mc_groups:
        print(f"Running N=1,000 SPICE CMRR MC (seq chunk=50): {gtag}...", flush=True)
        cache_p = os.path.join(simdir, f"cache_{gtag}.csv")
        if os.path.exists(cache_p):
            dfc = pd.read_csv(cache_p)
            if len(dfc) == 1000:
                print(f"  Loaded cached 1,000 samples for {gtag}", flush=True)
                cm_mat = dfc[["CMRR_DC_dB", "CMRR_1k_dB", "CMRR_20k_dB", "CMRR_100k_dB", "CMRR_500k_dB", "CMRR_1M_dB"]].values
                raw_rows.extend(dfc.to_dict("records"))
                y_dc = float(np.mean(cm_mat[:, 0] >= 100.0) * 100.0)
                y_20k = float(np.mean(cm_mat[:, 2] >= 80.0) * 100.0)
                y_1m = float(np.mean(cm_mat[:, 5] >= 60.0) * 100.0)
                sum_rows.append({
                    "Group": gtag, "N": 1000,
                    "DC_Min_dB": round(float(np.min(cm_mat[:, 0])), 2), "DC_Mean_dB": round(float(np.mean(cm_mat[:, 0])), 2),
                    "1kHz_Min_dB": round(float(np.min(cm_mat[:, 1])), 2),
                    "20kHz_Min_dB": round(float(np.min(cm_mat[:, 2])), 2), "20kHz_Mean_dB": round(float(np.mean(cm_mat[:, 2])), 2),
                    "100kHz_Min_dB": round(float(np.min(cm_mat[:, 3])), 2),
                    "1MHz_Min_dB": round(float(np.min(cm_mat[:, 5])), 2), "1MHz_Mean_dB": round(float(np.mean(cm_mat[:, 5])), 2),
                    "Yield_DC_ge100dB_pct": round(y_dc, 2), "Yield_20k_ge80dB_pct": round(y_20k, 2), "Yield_1M_ge60dB_pct": round(y_1m, 2),
                })
                continue

        rin, rf = rin_map[mkey], rf_map[mkey]
        base_t = prepare_cm_dm_netlist(apply_load(modes[mkey]["txt"], 50.0, 2000.0))
        base_t = base_t.replace("Vdm DM_SRC 0 DC 0 AC 1\nVcm CM_SRC 0 DC 0 AC 0", "Vdm DM_SRC 0 DC 0 AC 0\nVcm CM_SRC 0 DC 0 AC 1")
        rng = np.random.default_rng(seed)
        n = 1000
        chunk = 50
        cm_mat = np.zeros((n, 6))
        grp_rows = []

        for start in range(0, n, chunk):
            end = min(start + chunk, n)
            blks = []
            for k in range(start, end):
                # 3-sigma tolerances converted to 1-sigma Gaussians
                dr1a = rng.normal(0, 1e-4 / 3.0)
                dr1b = rng.normal(0, 1e-4 / 3.0)
                drt1 = rng.normal(0, 5e-4 / 3.0)
                drt2 = rng.normal(0, 5e-4 / 3.0)
                drg3 = rng.normal(0, 5e-4 / 3.0)
                dk1 = rng.normal(0, 0.010 / 3.0)   # +/-10 mOhm reed contact mismatch
                dri1 = rng.normal(0, tol2 / 3.0)
                drf1 = rng.normal(0, tol2 / 3.0)
                dri2 = rng.normal(0, tol2 / 3.0)
                drf2 = rng.normal(0, tol2 / 3.0)
                drs = rng.normal(0, 0.005 / 3.0)   # 0.5% source R
                drp = rng.normal(0, 0.01 / 3.0)    # 1% protection R
                dcesd = rng.normal(0, sig_dccm)    # PCB + ESD mismatch ~0.2-0.3pF 3sig
                dcsh = rng.normal(0, sig_dcoax)    # shield leg cap mismatch
                dgrd = rng.normal(0, 0.01 / 3.0)   # guard summing R
                dcf = rng.normal(0, 0.01 / 3.0)    # 1% C0G Cf1/Cf2

                u4_blk = ""
                if has_u4:
                    dup = rng.normal(0, 0.001 / 3.0)
                    duf = rng.normal(0, 0.001 / 3.0)
                    dcp = rng.normal(0, 0.01 / 3.0)
                    dcfu = rng.normal(0, 0.01 / 3.0)
                    driso = rng.normal(0, 0.01 / 3.0)
                    u4_blk = (
                        f"alter R_u4_pre = {1500*(1+dup):.4f}\n"
                        f"alter R_u4_fb = {1500*(1+duf):.4f}\n"
                        f"alter C_u4_pre = {22e-12*(1+dcp):.5e}\n"
                        f"alter C_u4_fb = {22e-12*(1+dcfu):.5e}\n"
                        f"alter R_out_iso = {15*(1+driso):.4f}\n"
                    )

                blks.append(f"""
alter R1a = {499.0*(1+dr1a):.6f}
alter R1b = {499.0*(1+dr1b):.6f}
alter Rtap1 = {21.0105*(1+drt1):.6f}
alter Rtap2 = {21.0105*(1+drt2):.6f}
alter RG3 = {10.5053*(1+drg3):.6f}
alter R_K_on1 = {max(0.01, 0.080+dk1):.5f}
alter R_K_on2 = {max(0.01, 0.080-dk1):.5f}
alter Rin1 = {rin*(1+dri1):.6f}
alter Rf1 = {rf*(1+drf1):.6f}
alter Rin2 = {rin*(1+dri2):.6f}
alter Rf2 = {rf*(1+drf2):.6f}
alter Rs_p = {50.0*(1+drs):.4f}
alter Rs_n = {50.0*(1-drs):.4f}
alter Rp_p = {10.0*(1+drp):.4f}
alter Rp_n = {10.0*(1-drp):.4f}
alter C_esd_p = {max(0.5e-12, 1.5e-12+dcesd):.4e}
alter C_esd_n = {max(0.5e-12, 1.5e-12-dcesd):.4e}
alter C_sh_p = {50.0e-12+dcsh:.4e}
alter C_sh_n = {50.0e-12-dcsh:.4e}
alter R_sum1 = {10000.0*(1+dgrd):.2f}
alter Cf1 = {cf_val*(1+dcf):.4e}
alter Cf2 = {cf_val*(1-dcf):.4e}
{u4_blk}ac dec 10 1 1Meg
let ac0 = abs(v(VOUT))[0]
let ac1 = abs(v(VOUT))[30]
let ac2 = abs(v(VOUT))[43]
let ac3 = abs(v(VOUT))[50]
let ac4 = abs(v(VOUT))[57]
let ac5 = abs(v(VOUT))[60]
echo "CMC {k} $&ac0 $&ac1 $&ac2 $&ac3 $&ac4 $&ac5"
destroy all""")

            ctrl = ".control\n" + "\n".join(blks) + "\nquit\n.endc"
            nc = re.sub(r"\.control.*?\.endc", ctrl, base_t, flags=re.S)
            cpath = os.path.join(simdir, f"mc_{gtag}_{start}.cir")
            open(cpath, "w").write(nc)
            for idx, vals in _run_cmrr_chunk((gtag, start, end, cpath, simdir, g_dm_nom)):
                cm_mat[idx, :] = vals
                rec = {"Group": gtag, "Sample": idx, "CMRR_DC_dB": vals[0], "CMRR_1k_dB": vals[1],
                       "CMRR_20k_dB": vals[2], "CMRR_100k_dB": vals[3], "CMRR_500k_dB": vals[4], "CMRR_1M_dB": vals[5]}
                raw_rows.append(rec)
                grp_rows.append(rec)
        pd.DataFrame(grp_rows).to_csv(cache_p, index=False)

        # Compute summary stats + PRD yields (REQ-17 >= 100dB DC, REQ-18 >= 80dB @20k, REQ-19 >= 60dB @1M)
        y_dc = float(np.mean(cm_mat[:, 0] >= 100.0) * 100.0)
        y_20k = float(np.mean(cm_mat[:, 2] >= 80.0) * 100.0)
        y_1m = float(np.mean(cm_mat[:, 5] >= 60.0) * 100.0)
        sum_rows.append({
            "Group": gtag, "N": n,
            "DC_Min_dB": round(float(np.min(cm_mat[:, 0])), 2), "DC_Mean_dB": round(float(np.mean(cm_mat[:, 0])), 2),
            "1kHz_Min_dB": round(float(np.min(cm_mat[:, 1])), 2),
            "20kHz_Min_dB": round(float(np.min(cm_mat[:, 2])), 2), "20kHz_Mean_dB": round(float(np.mean(cm_mat[:, 2])), 2),
            "100kHz_Min_dB": round(float(np.min(cm_mat[:, 3])), 2),
            "1MHz_Min_dB": round(float(np.min(cm_mat[:, 5])), 2), "1MHz_Mean_dB": round(float(np.mean(cm_mat[:, 5])), 2),
            "Yield_DC_ge100dB_pct": round(y_dc, 2), "Yield_20k_ge80dB_pct": round(y_20k, 2), "Yield_1M_ge60dB_pct": round(y_1m, 2),
        })

    df_raw = pd.DataFrame(raw_rows)
    df_sum = pd.DataFrame(sum_rows)
    df_raw.to_csv(os.path.join(T03_TAB, "task03_cmrr_mc_raw.csv"), index=False)
    df_sum.to_csv(os.path.join(T03_TAB, "task03_cmrr.csv"), index=False)
    print("\n=== WP-E: N=1,000 SPICE CMRR MONTE CARLO SUMMARY ===")
    print(df_sum.to_string(index=False))


def main():
    simdir = ensure_simdir("cmrr_wpe")
    modes = load_task02_netlists()
    run_det_cmrr_and_u4_check(modes, simdir)
    run_mc_cmrr(modes, simdir)


if __name__ == "__main__":
    main()
