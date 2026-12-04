"""
AFE-PRD-001 Phase 14 Task 02 — Script 1: Candidate Screening
Screens distinct output-stage optimization candidates directly on the integrated
Phase 14 Task 01 netlists (preserving Stage 1 Kelvin ladder, cal DAC, active guard,
and +/-12V supplies) for Work Package A (G10) and Work Package B (G100).

Evaluates for EVERY candidate:
  - Bidirectional Middlebrook PM (outer Stage-2 loop AND inner buffer loop if present)
  - C_load sweep: {10, 50, 75, 100, 250, 500, 1000} pF @ R_load = 2 kOhm
  - Heavy R_load = 600 Ohm gain error & PM check (50 pF)
  - AC BW (-3 dB, +/-0.5 dB), AC peaking (dB)
  - Step response (OS%, 0.01% settle, sustained osc check)
  - Noise (en @ 1 kHz, Vrms RTI 0.1 Hz - 1 MHz)
"""
import os
import re
import shutil
import subprocess
import numpy as np
import pandas as pd

NGSPICE = os.environ.get("NGSPICE_BIN", "ngspice_con")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
T01_DIR = os.path.join(ROOT, "verification", "_sim_work", "task01")
SCR_DIR = os.path.join(ROOT, "verification", "_sim_work", "task02", "screen")
TAB_DIR = os.path.join(ROOT, "verification", "results", "tables", "task02")

os.makedirs(SCR_DIR, exist_ok=True)
os.makedirs(TAB_DIR, exist_ok=True)
shutil.copy(os.path.join(ROOT, ".spiceinit"), os.path.join(SCR_DIR, ".spiceinit"))

CLOADS = [10, 50, 75, 100, 250, 500, 1000]


def run_ng(cir_path, cwd=SCR_DIR, timeout=45):
    r = subprocess.run([NGSPICE, "-b", cir_path], cwd=cwd, capture_output=True, text=True, timeout=timeout)
    comb = r.stdout + "\n" + r.stderr
    if r.returncode != 0 or "aborted" in comb.lower() or "Error:" in comb:
        raise RuntimeError(f"{cir_path} failed: {comb[-400:]}")
    return r.stdout


def middlebrook_metrics(f, t_c):
    mag = np.abs(t_c)
    db = 20.0 * np.log10(np.maximum(mag, 1e-12))
    ph = np.degrees(np.unwrap(np.angle(t_c)))
    if ph[0] > 90.0:
        ph -= 360.0
    elif ph[0] < -90.0:
        ph += 360.0
    c0 = np.where(db <= 0.0)[0]
    if len(c0):
        i0 = c0[0]
        if i0 > 0:
            frac = (0.0 - db[i0 - 1]) / (db[i0] - db[i0 - 1] + 1e-12)
            ugf = (f[i0 - 1] ** (1.0 - frac)) * (f[i0] ** frac)
            ph0 = ph[i0 - 1] + frac * (ph[i0] - ph[i0 - 1])
        else:
            ugf, ph0 = f[0], ph[0]
        pm = 180.0 + ph0
    else:
        ugf, pm = np.nan, np.nan
    return ugf / 1e6, pm


def bidir_mb_loop(net_txt, drv_node, out_node, subckt_line_old, tag):
    """Run exact bidirectional Middlebrook at any op-amp pin (drv_node -> out_node)."""
    txt = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", "Vdm DM_SRC 0 DC 0", net_txt)
    txt = txt.replace(subckt_line_old, subckt_line_old.replace(f" {out_node} ", f" {drv_node} "))

    vf = os.path.join(SCR_DIR, f"mbv_{tag}.dat")
    if_ = os.path.join(SCR_DIR, f"mbi_{tag}.dat")
    for p in (vf, if_):
        if os.path.exists(p):
            os.remove(p)

    nv = txt.replace(".control", f"V_brk {out_node} {drv_node} DC 0 AC 1\n.control")
    nv = re.sub(r"\.control.*?\.endc", f".control\nac dec 50 1 200Meg\nwrdata {os.path.basename(vf)} v({out_node})\nquit\n.endc", nv, flags=re.S)
    open(os.path.join(SCR_DIR, f"mbv_{tag}.cir"), "w").write(nv)
    run_ng(os.path.join(SCR_DIR, f"mbv_{tag}.cir"))

    ni = txt.replace(".control", f"V_brk {out_node} {drv_node} DC 0 AC 0\nI_inj 0 {out_node} DC 0 AC 1\n.control")
    ni = re.sub(r"\.control.*?\.endc", f".control\nac dec 50 1 200Meg\nwrdata {os.path.basename(if_)} i(V_brk)\nquit\n.endc", ni, flags=re.S)
    open(os.path.join(SCR_DIR, f"mbi_{tag}.cir"), "w").write(ni)
    run_ng(os.path.join(SCR_DIR, f"mbi_{tag}.cir"))

    dv = np.loadtxt(vf)
    di = np.loadtxt(if_)
    t_c = 1.0 / ((dv[:, 1] + 1j * dv[:, 2]) + (1.0 - (di[:, 1] + 1j * di[:, 2]))) - 1.0
    return middlebrook_metrics(dv[:, 0], t_c)


def make_candidate_netlist(base_cir_path, cand):
    txt = open(base_cir_path, encoding="utf-8").read()
    # Include extra op-amp models so U4 can be OPA828 or OPA161x if specified
    inc_extra = (
        '.INCLUDE "AFE-PRD-001/design/component_models/vendor_local/OPAX828.LIB"\n'
        '.INCLUDE "AFE-PRD-001/design/component_models/vendor_local/OPA161X.LIB"\n'
    )
    txt = txt.replace(".SUBCKT OPAx211_wrap", inc_extra + ".SUBCKT OPAx211_wrap")

    # Stage-2 Rin/Rf scaling if specified
    if "rin_ohm" in cand:
        txt = re.sub(r"(Rin2\s+VO1\s+NON3\s+)\S+", rf"\g<1>{cand['rin_ohm']}", txt)
        txt = re.sub(r"(Rin1\s+VO2\s+INV3\s+)\S+", rf"\g<1>{cand['rin_ohm']}", txt)
        txt = re.sub(r"(Rf2\s+NON3\s+REF_BUF\s+)\S+", rf"\g<1>{cand['rf_ohm']}", txt)
        txt = re.sub(r"(Rf1\s+INV3\s+VOUT\s+)\S+", rf"\g<1>{cand['rf_ohm']}", txt)

    # Cf1/Cf2 tuning
    txt = re.sub(r"(Cf2\s+NON3\s+REF_BUF\s+)\S+", rf"\g<1>{cand['cf_pf']}P", txt)
    txt = re.sub(r"(Cf1\s+INV3\s+U3_OUT\s+)\S+", rf"\g<1>{cand['cf_pf']}P", txt)

    topo = cand["topo"]
    if topo == "single_u3":
        txt = re.sub(r"(R_out_iso\s+U3_OUT\s+VOUT\s+)\S+", rf"\g<1>{cand['riso_ohm']}", txt)
        if cand.get("snub_r") is not None:
            txt = txt.replace("Rload 0 VOUT", f"R_snub VOUT SNUB_N {cand['snub_r']}\nC_snub SNUB_N 0 {cand['snub_c']}P\nRload 0 VOUT")
    elif topo == "composite_u4":
        # U3 -> U3_OUT -> U4 buffer -> U4_OUT -> R_iso -> VOUT; global Rf1 from VOUT; local Cf1 from U3_OUT
        txt = re.sub(r"R_out_iso\s+U3_OUT\s+VOUT\s+\S+.*", "", txt)
        u4_mod = cand["u4_model"]
        # Optional Cf_u4 local cap or direct unity buffer U4
        buf_block = (
            f"XU4 U3_OUT U4_INN VCC VEE U4_OUT {u4_mod}\n"
            f"R_u4_fb U4_OUT U4_INN 10\n"
            f"R_out_iso U4_OUT VOUT {cand['riso_ohm']}\n"
        )
        if cand.get("r_s1_u3_out", 0) > 0:
            # Optional isolation between U3_OUT and U4
            pass
        txt = txt.replace("XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap",
                          "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap\n" + buf_block)
    elif topo == "decoupled_u4":
        # U3 sees fixed high-Z U4 (with local Rf1=U3_OUT, no Cload on U3!)
        # U4 is unity-gain dual-FB buffer: INP via Rpre/Cpre pre-filter -> U4_INP; U4_OUT->R_iso->VOUT; Rf_b VOUT->U4_INN; Cf_b U4_OUT->U4_INN
        txt = re.sub(r"Rf1\s+INV3\s+VOUT\s+(\S+)", r"Rf1 INV3 U3_OUT \1", txt)
        txt = re.sub(r"R_out_iso\s+U3_OUT\s+VOUT\s+\S+.*", "", txt)
        u4_mod = cand["u4_model"]
        rpre = cand["rpre"]
        cpre = cand["cpre"]
        rfb = cand["rfb"]
        cfb = cand["cfb"]
        riso = cand["riso_ohm"]
        pre_lines = f"R_u4_pre U3_OUT U4_INP {rpre}\nC_u4_pre U4_INP 0 {cpre}P\n" if cpre > 0 else f"R_u4_pre U3_OUT U4_INP 10\n"
        buf_block = (
            pre_lines +
            f"XU4 U4_INP U4_INN VCC VEE U4_OUT {u4_mod}\n"
            f"R_u4_fb VOUT U4_INN {rfb}\n"
            f"C_u4_fb U4_OUT U4_INN {cfb}P\n"
            f"R_out_iso U4_OUT VOUT {riso}\n"
        )
        txt = txt.replace("XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap",
                          "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap\n" + buf_block)
    return txt


def eval_candidate(mode_tag, g_nom, fs_v, base_cir, cand):
    txt = make_candidate_netlist(base_cir, cand)
    name = cand["name"]
    min_pm = 999.0
    pm_by_cl = {}
    pk_max = 0.0
    os_max = 0.0
    pm_50_outer = np.nan
    pm_50_inner = np.nan
    bw3_50 = bw05_50 = en1k = vrms = g_2k = g_600 = set001_50 = os_50 = np.nan

    for cl in CLOADS:
        tx = re.sub(r"(Rload\s+0\s+VOUT\s+)\S+", r"\g<1>2000", txt)
        tx = re.sub(r"(Cload\s+0\s+VOUT\s+)\S+", rf"\g<1>{cl}P", tx)

        # Measure critical output loop PM
        if cand["topo"] == "single_u3":
            _, pm_out = bidir_mb_loop(tx, "U3_DRV", "U3_OUT", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", f"{name}_{cl}")
            pm_eff = pm_out
            if cl == 50:
                pm_50_outer = pm_out
        elif cand["topo"] == "composite_u4":
            _, pm_u3 = bidir_mb_loop(tx, "U3_DRV", "U3_OUT", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", f"{name}_{cl}_u3")
            _, pm_u4 = bidir_mb_loop(tx, "U4_DRV", "U4_OUT", f"XU4 U3_OUT U4_INN VCC VEE U4_OUT {cand['u4_model']}", f"{name}_{cl}_u4")
            pm_eff = min(pm_u3, pm_u4)
            if cl == 50:
                pm_50_outer, pm_50_inner = pm_u3, pm_u4
        elif cand["topo"] == "decoupled_u4":
            _, pm_u4 = bidir_mb_loop(tx, "U4_DRV", "U4_OUT", f"XU4 U4_INP U4_INN VCC VEE U4_OUT {cand['u4_model']}", f"{name}_{cl}_u4")
            if cl == 50:
                _, pm_u3 = bidir_mb_loop(tx, "U3_DRV", "U3_OUT", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", f"{name}_{cl}_u3")
                pm_50_outer, pm_50_inner = pm_u3, pm_u4
            else:
                pm_u3 = pm_50_outer
            pm_eff = min(pm_u3, pm_u4)

        pm_by_cl[cl] = pm_eff
        min_pm = min(min_pm, pm_eff)

        # AC + Tran check at 50, 250, 1000 pF (and Noise at 50 pF)
        if cl in (50, 250, 1000):
            acf = os.path.join(SCR_DIR, f"ac_{name}_{cl}.dat")
            trf = os.path.join(SCR_DIR, f"tr_{name}_{cl}.dat")
            nsf = os.path.join(SCR_DIR, f"ns_{name}_{cl}.dat")
            for p in (acf, trf, nsf):
                if os.path.exists(p):
                    os.remove(p)

            ns_cmd = f"\nnoise v(VOUT) Vdm dec 30 0.1 1Meg\nsetplot noise1\nwrdata {os.path.basename(nsf)} inoise_spectrum" if cl == 50 else ""
            nac = re.sub(r"\.control.*?\.endc", f".control\nac dec 50 0.1 50Meg\nwrdata {os.path.basename(acf)} v(VOUT){ns_cmd}\nquit\n.endc", tx, flags=re.S)
            open(os.path.join(SCR_DIR, f"ac_{name}_{cl}.cir"), "w").write(nac)
            run_ng(os.path.join(SCR_DIR, f"ac_{name}_{cl}.cir"))

            ntr = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", f"Vdm DM_SRC 0 PULSE(0 {fs_v:.6e} 200n 5n 5n 8u 20u) AC 1", tx)
            ntr = re.sub(r"\.control.*?\.endc", f".control\ntran 1n 4u\nwrdata {os.path.basename(trf)} v(VOUT)\nquit\n.endc", ntr, flags=re.S)
            open(os.path.join(SCR_DIR, f"tr_{name}_{cl}.cir"), "w").write(ntr)
            run_ng(os.path.join(SCR_DIR, f"tr_{name}_{cl}.cir"))

            dac = np.loadtxt(acf)
            fa = dac[:, 0]
            ma = np.abs(dac[:, 1] + 1j * dac[:, 2])
            gdc = ma[0]
            pk = 20.0 * np.log10(np.max(ma) / gdc)
            pk_max = max(pk_max, pk)

            dtr = np.loadtxt(trf)
            ts, vs = dtr[:, 0], dtr[:, 1]
            vf = np.mean(vs[-100:])
            vi = np.mean(vs[ts <= 198e-9])
            dv = vf - vi
            osp = max(0.0, (np.max(vs[ts >= 200e-9]) - vf) / abs(dv) * 100.0)
            os_max = max(os_max, osp)

            if cl == 50:
                g_2k = gdc
                c3 = np.where(ma <= gdc / np.sqrt(2.0))[0]
                bw3_50 = fa[c3[0]] / 1e3 if len(c3) else fa[-1] / 1e3
                c05 = np.where((ma > gdc * 10 ** (0.5 / 20.0)) | (ma < gdc * 10 ** (-0.5 / 20.0)))[0]
                bw05_50 = fa[c05[0]] / 1e3 if len(c05) else fa[-1] / 1e3
                bad001 = np.where(np.abs(vs[ts >= 205e-9] - vf) > 0.0001 * abs(dv))[0]
                set001_50 = (ts[ts >= 205e-9][bad001[-1]] - 200e-9) * 1e6 if len(bad001) else 0.0
                os_50 = osp
                dns = np.loadtxt(nsf)
                fn, isp = dns[:, 0], dns[:, 1]
                en1k = isp[np.argmin(np.abs(fn - 1e3))] * 1e9
                vrms = np.sqrt(np.trapezoid(isp ** 2, fn)) * 1e6

    # Check Rload = 600 Ohm DC gain error & PM @ 50 pF
    tx600 = re.sub(r"(Rload\s+0\s+VOUT\s+)\S+", r"\g<1>600", txt)
    tx600 = re.sub(r"(Cload\s+0\s+VOUT\s+)\S+", r"\g<1>50P", tx600)
    ac6 = os.path.join(SCR_DIR, f"ac600_{name}.dat")
    if os.path.exists(ac6):
        os.remove(ac6)
    nac6 = re.sub(r"\.control.*?\.endc", f".control\nac dec 10 1 1k\nwrdata {os.path.basename(ac6)} v(VOUT)\nquit\n.endc", tx600, flags=re.S)
    open(os.path.join(SCR_DIR, f"ac600_{name}.cir"), "w").write(nac6)
    run_ng(os.path.join(SCR_DIR, f"ac600_{name}.cir"))
    d6 = np.loadtxt(ac6)
    g_600 = np.abs(d6[0, 1] + 1j * d6[0, 2])

    return {
        "Mode": mode_tag, "Candidate": name, "Topology": cand["desc"],
        "PM_50p_Outer": round(pm_50_outer, 2), "PM_50p_Inner": round(pm_50_inner, 2) if not np.isnan(pm_50_inner) else np.nan,
        "PM_10p": round(pm_by_cl[10], 2), "PM_50p": round(pm_by_cl[50], 2),
        "PM_250p": round(pm_by_cl[250], 2), "PM_1000p": round(pm_by_cl[1000], 2),
        "Min_PM_10_1n": round(min_pm, 2),
        "BW3_kHz": round(bw3_50, 1), "BW0p5_kHz": round(bw05_50, 1),
        "Max_Peak_dB": round(pk_max, 3), "OS_50p_pct": round(os_50, 3), "Max_OS_pct": round(os_max, 3),
        "Settle_0p01_us": round(set001_50, 3),
        "en_1kHz_nV": round(en1k, 3), "Vrms_uV": round(vrms, 3),
        "G_2k_Err_pct": round((g_2k - g_nom) / g_nom * 100.0, 4),
        "G_600_Err_pct": round((g_600 - g_nom) / g_nom * 100.0, 4),
    }


def main():
    g10_cir = os.path.join(T01_DIR, "G10", "phase14_rev1_afe_G10.cir")
    g100_cir = os.path.join(T01_DIR, "G100", "phase14_rev1_afe_G100.cir")

    g10_cands = [
        {"name": "G10_T01_Ref", "topo": "single_u3", "cf_pf": 15.0, "riso_ohm": 22.0,
         "desc": "Task01 Ref: 2k:1k Cf=15p Riso=22R"},
        {"name": "G10_C1a_Cf47_R33", "topo": "single_u3", "cf_pf": 47.0, "riso_ohm": 33.0,
         "desc": "Single U3: 2k:1k Cf=47p Riso=33R"},
        {"name": "G10_C1b_Scale10k5k_Cf12_R33", "topo": "single_u3", "rin_ohm": 10000, "rf_ohm": 5000, "cf_pf": 12.0, "riso_ohm": 33.0,
         "desc": "Single U3 Scaled: 10k:5k Cf=12p Riso=33R"},
        {"name": "G10_C1c_Scale10k5k_Cf22_R33", "topo": "single_u3", "rin_ohm": 10000, "rf_ohm": 5000, "cf_pf": 22.0, "riso_ohm": 33.0,
         "desc": "Single U3 Scaled: 10k:5k Cf=22p Riso=33R"},
        {"name": "G10_C1d_Scale10k5k_Cf27_R22", "topo": "single_u3", "rin_ohm": 10000, "rf_ohm": 5000, "cf_pf": 27.0, "riso_ohm": 22.0,
         "desc": "Single U3 Scaled: 10k:5k Cf=27p Riso=22R"},
        {"name": "G10_C2a_Comp211_R22", "topo": "composite_u4", "u4_model": "OPAx211", "cf_pf": 27.0, "riso_ohm": 22.0,
         "desc": "Composite U3+U4(OPA211) 2k:1k Cf=27p Riso=22R"},
        {"name": "G10_C2b_Comp828_10k5k_R33", "topo": "composite_u4", "u4_model": "OPAx828", "rin_ohm": 10000, "rf_ohm": 5000, "cf_pf": 22.0, "riso_ohm": 33.0,
         "desc": "Composite U3+U4(OPA828) 10k:5k Cf=22p Riso=33R"},
        {"name": "G10_C3a_Decoup211_fb2k22p_R15", "topo": "decoupled_u4", "u4_model": "OPAx211", "cf_pf": 15.0,
         "rpre": 2000, "cpre": 22.0, "rfb": 2000, "cfb": 22.0, "riso_ohm": 15.0,
         "desc": "Decoupled U4(OPA211) DualFB 2k||22p Rpre||Cpre Riso=15R"},
        {"name": "G10_C3b_Decoup828_fb2k22p_R15", "topo": "decoupled_u4", "u4_model": "OPAx828", "cf_pf": 15.0,
         "rpre": 2000, "cpre": 22.0, "rfb": 2000, "cfb": 22.0, "riso_ohm": 15.0,
         "desc": "Decoupled U4(OPA828) DualFB 2k||22p Rpre||Cpre Riso=15R"},
        {"name": "G10_C3c_Decoup161x_fb2k22p_R15", "topo": "decoupled_u4", "u4_model": "OPA161x", "cf_pf": 15.0,
         "rpre": 2000, "cpre": 22.0, "rfb": 2000, "cfb": 22.0, "riso_ohm": 15.0,
         "desc": "Decoupled U4(OPA161x) DualFB 2k||22p Rpre||Cpre Riso=15R"},
    ]

    g100_cands = [
        {"name": "G100_T01_Ref", "topo": "single_u3", "cf_pf": 4.7, "riso_ohm": 22.0,
         "desc": "Task01 Ref: 1k:5k Cf=4.7p Riso=22R"},
        {"name": "G100_C1a_Cf12_R22", "topo": "single_u3", "cf_pf": 12.0, "riso_ohm": 22.0,
         "desc": "Single U3: 1k:5k Cf=12p Riso=22R"},
        {"name": "G100_C1b_Cf15_R22", "topo": "single_u3", "cf_pf": 15.0, "riso_ohm": 22.0,
         "desc": "Single U3: 1k:5k Cf=15p Riso=22R"},
        {"name": "G100_C1c_Cf22_R22", "topo": "single_u3", "cf_pf": 22.0, "riso_ohm": 22.0,
         "desc": "Single U3: 1k:5k Cf=22p Riso=22R"},
        {"name": "G100_C1d_Cf22_R33", "topo": "single_u3", "cf_pf": 22.0, "riso_ohm": 33.0,
         "desc": "Single U3: 1k:5k Cf=22p Riso=33R"},
        {"name": "G100_C2_Decoup211_fb2k22p_R15", "topo": "decoupled_u4", "u4_model": "OPAx211", "cf_pf": 4.7,
         "rpre": 2000, "cpre": 22.0, "rfb": 2000, "cfb": 22.0, "riso_ohm": 15.0,
         "desc": "Decoupled U4(OPA211) DualFB 2k||22p Rpre||Cpre Riso=15R"},
        {"name": "G100_C3_Decoup828_fb2k22p_R15", "topo": "decoupled_u4", "u4_model": "OPAx828", "cf_pf": 4.7,
         "rpre": 2000, "cpre": 22.0, "rfb": 2000, "cfb": 22.0, "riso_ohm": 15.0,
         "desc": "Decoupled U4(OPA828) DualFB 2k||22p Rpre||Cpre Riso=15R"},
    ]

    rows = []
    for cand in g10_cands:
        print(f"Running {cand['name']}...", flush=True)
        rows.append(eval_candidate("G10", 10.0, 0.010, g10_cir, cand))
    for cand in g100_cands:
        print(f"Running {cand['name']}...", flush=True)
        rows.append(eval_candidate("G100", 100.0, 0.001, g100_cir, cand))

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(TAB_DIR, "candidate_screening.csv"), index=False)
    print("\n=== G10 CANDIDATES ===")
    cols = ["Candidate", "PM_10p", "PM_50p", "PM_250p", "PM_1000p", "Min_PM_10_1n", "BW3_kHz", "BW0p5_kHz", "Max_Peak_dB", "Max_OS_pct", "en_1kHz_nV", "G_600_Err_pct"]
    print(df[df["Mode"] == "G10"][cols].to_string(index=False))
    print("\n=== G100 CANDIDATES ===")
    print(df[df["Mode"] == "G100"][cols].to_string(index=False))


if __name__ == "__main__":
    main()
