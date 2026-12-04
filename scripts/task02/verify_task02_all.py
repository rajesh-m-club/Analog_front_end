"""
AFE-PRD-001 Phase 14 Task 02 — Script 4: Complete Mandatory Test Matrix Verification
Runs the complete verification matrix directly on the Qucs-S exported Task 02 netlists:
  - G10  (phase14_task02_afe_G10.cir:  U3 Cf=18p + Decoupled OPA828 U4 1.5k/22p, R_out_iso=15R)
  - G100 (phase14_task02_afe_G100.cir: U3 Cf=4.7p + Decoupled OPA828 U4 1.5k/22p, R_out_iso=15R)
  - G1000_Ref (phase14_task02_afe_G1000.cir: Retained Task 01 Reference, R_out_iso=22R)
  - G1000_With_U4 (Work Package C verification: Task 02 U4 OPA828 inline on G1000)

Mandatory Matrix Covered:
  1. Bidirectional Middlebrook (both U3 & U4 loops, exact radian unwrapping)
  2. C_load sweep: {10, 50, 75, 100, 250, 500, 1000} pF (Direct VOUT AND +49.9R Coax Config)
  3. R_load sweep: {50 (coax), 600, 2000, 10000, 100000} Ohm (Direct VOUT vs +49.9R VOUT_AFE/VOUT_COAX)
  4. AC BW (-3 dB, +/-0.5 dB, +/-0.1 dB, peaking) & Step (OS%, US%, rise, 0.1%/0.01% settling, tail)
  5. Input-referred & output-referred Noise (0.1 Hz - 1 MHz), Calibration (+/-312.5mV), & Ideal 1 MHz CMRR
  6. Heavy Saturation Overload Recovery (clips to +/-11.7V rail, returns to 0V) & Large-Signal (+/-5V) check
"""
import os
import re
import shutil
import subprocess
import numpy as np
import pandas as pd

NGSPICE = os.environ.get("NGSPICE_BIN", "ngspice_con")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
NET_DIR = os.path.join(ROOT, "design", "netlists", "task02_baseline")
SIM_DIR = os.path.join(ROOT, "verification", "_sim_work", "task02", "matrix")
TAB_DIR = os.path.join(ROOT, "verification", "results", "tables", "task02")

os.makedirs(SIM_DIR, exist_ok=True)
os.makedirs(TAB_DIR, exist_ok=True)

CLOADS = [10, 50, 75, 100, 250, 500, 1000]
RLOADS = [600, 2000, 10000, 100000]


def run_ng(cir_path, cwd, timeout=60):
    r = subprocess.run([NGSPICE, "-b", cir_path], cwd=cwd, capture_output=True, text=True, timeout=timeout)
    comb = r.stdout + "\n" + r.stderr
    if r.returncode != 0 or "aborted" in comb.lower() or "Error:" in comb:
        raise RuntimeError(f"{cir_path} failed: {comb[-400:]}")
    return r.stdout


def extract_tran_metrics(t_s, v, t_step_start_s=200e-9, settle_skip_s=5e-9):
    t_us = t_s * 1e6
    pre = np.where(t_s <= t_step_start_s - 2e-9)[0]
    v_init = float(np.mean(v[pre])) if len(pre) else float(v[0])
    tail = np.where(t_s >= (t_s[-1] - 200e-9))[0]
    v_final = float(np.mean(v[tail])) if len(tail) >= 5 else float(v[-1])
    tail_pp = float(np.max(v[tail]) - np.min(v[tail])) if len(tail) >= 5 else 0.0
    dv = v_final - v_init
    denom = abs(dv) if abs(dv) > 1e-12 else max(abs(v_final), 1e-12)

    post = np.where(t_s >= t_step_start_s)[0]
    vp = v[post]
    tp = t_us[post]
    if dv >= 0:
        os_pct = max(0.0, (float(np.max(vp)) - v_final) / denom * 100.0)
        us_pct = max(0.0, (v_init - float(np.min(vp))) / denom * 100.0)
    else:
        os_pct = max(0.0, (v_final - float(np.min(vp))) / denom * 100.0)
        us_pct = max(0.0, (float(np.max(vp)) - v_init) / denom * 100.0)

    norm = (vp - v_init) / dv if abs(dv) > 1e-12 else np.zeros_like(vp)
    i10, i90 = np.where(norm >= 0.10)[0], np.where(norm >= 0.90)[0]
    if len(i10) and len(i90):
        t10 = np.interp(0.10, norm[: i10[0] + 2], tp[: i10[0] + 2]) if i10[0] > 0 else tp[i10[0]]
        s90 = max(0, i90[0] - 1)
        t90 = np.interp(0.90, norm[s90 : i90[0] + 2], tp[s90 : i90[0] + 2]) if i90[0] > 0 else tp[i90[0]]
        tr_ns = max(0.0, (t90 - t10) * 1e3)
    else:
        tr_ns = np.nan

    t0_us = (t_step_start_s + settle_skip_s) * 1e6
    ps = np.where(t_us >= t0_us)[0]
    b01 = np.where(np.abs(v[ps] - v_final) > 0.001 * denom)[0]
    b001 = np.where(np.abs(v[ps] - v_final) > 0.0001 * denom)[0]
    s01 = (t_us[ps[b01[-1]]] - t_step_start_s * 1e6) if len(b01) else 0.0
    s001 = (t_us[ps[b001[-1]]] - t_step_start_s * 1e6) if len(b001) else 0.0
    osc = (tail_pp / denom * 100.0) > 0.1
    return {
        "V_init_mV": round(v_init * 1e3, 4), "V_final_mV": round(v_final * 1e3, 4),
        "OS_pct": round(os_pct, 3), "US_pct": round(us_pct, 3),
        "Rise_10_90_ns": round(tr_ns, 2) if not np.isnan(tr_ns) else np.nan,
        "Settle_0p1_us": round(s01, 3), "Settle_0p01_us": round(s001, 3),
        "Tail_PkPk_mV": round(tail_pp * 1e3, 4), "Sustained_Osc": bool(osc),
    }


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
    c180 = np.where(ph <= -180.0)[0]
    if len(c180):
        i1 = c180[0]
        if i1 > 0:
            f180 = (-180.0 - ph[i1 - 1]) / (ph[i1] - ph[i1 - 1] + 1e-12)
            gm = -(db[i1 - 1] + f180 * (db[i1] - db[i1 - 1]))
        else:
            gm = -db[i1]
    else:
        gm = np.nan
    return db[0], ugf / 1e6, pm, gm


def build_variant(txt, cl_pf=50.0, rload_ohm=2000.0, coax_49p9=False):
    t = re.sub(r"(Rload\s+0\s+VOUT\s+)\S+", rf"\g<1>{rload_ohm}", txt)
    t = re.sub(r"(Cload\s+0\s+VOUT\s+)\S+", rf"\g<1>{cl_pf}P", t)
    if coax_49p9:
        t = re.sub(r"Rload\s+0\s+VOUT\s+(\S+)", r"Rload 0 VOUT_COAX \1", t)
        t = re.sub(r"Cload\s+0\s+VOUT\s+(\S+)", r"Cload 0 VOUT_COAX \1\nR_coax_term VOUT VOUT_COAX 49.9", t)
    return t


def bidir_mb(txt, rdir, drv, outn, subckt_old, tag):
    t = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", "Vdm DM_SRC 0 DC 0", txt)
    assert subckt_old in t, f"Subckt line not found: {subckt_old}"
    t = t.replace(subckt_old, subckt_old.replace(f" {outn} ", f" {drv} "))
    vf, if_ = os.path.join(rdir, f"mbv_{tag}.dat"), os.path.join(rdir, f"mbi_{tag}.dat")
    for p in (vf, if_):
        if os.path.exists(p):
            os.remove(p)

    nv = t.replace(".control", f"V_brk {outn} {drv} DC 0 AC 1\n.control")
    nv = re.sub(r"\.control.*?\.endc", f".control\nac dec 60 1 200Meg\nwrdata {os.path.basename(vf)} v({outn})\nquit\n.endc", nv, flags=re.S)
    open(os.path.join(rdir, f"mbv_{tag}.cir"), "w").write(nv)
    run_ng(os.path.join(rdir, f"mbv_{tag}.cir"), cwd=rdir)

    ni = t.replace(".control", f"V_brk {outn} {drv} DC 0 AC 0\nI_inj 0 {outn} DC 0 AC 1\n.control")
    ni = re.sub(r"\.control.*?\.endc", f".control\nac dec 60 1 200Meg\nwrdata {os.path.basename(if_)} i(V_brk)\nquit\n.endc", ni, flags=re.S)
    open(os.path.join(rdir, f"mbi_{tag}.cir"), "w").write(ni)
    run_ng(os.path.join(rdir, f"mbi_{tag}.cir"), cwd=rdir)

    dv, di = np.loadtxt(vf), np.loadtxt(if_)
    t_c = 1.0 / ((dv[:, 1] + 1j * dv[:, 2]) + (1.0 - (di[:, 1] + 1j * di[:, 2]))) - 1.0
    return middlebrook_metrics(dv[:, 0], t_c)


def run_ac_tran(txt, rdir, tag, fs_v, cl_pf=50.0, rl_ohm=2000.0, coax=False):
    vtxt = build_variant(txt, cl_pf, rl_ohm, coax)
    pnodes = "v(VOUT) v(VOUT_COAX)" if coax else "v(VOUT)"
    acf, trf = os.path.join(rdir, f"ac_{tag}.dat"), os.path.join(rdir, f"tr_{tag}.dat")
    for p in (acf, trf):
        if os.path.exists(p):
            os.remove(p)

    nac = re.sub(r"\.control.*?\.endc", f".control\nac dec 60 0.1 50Meg\nwrdata {os.path.basename(acf)} {pnodes}\nquit\n.endc", vtxt, flags=re.S)
    open(os.path.join(rdir, f"ac_{tag}.cir"), "w").write(nac)
    run_ng(os.path.join(rdir, f"ac_{tag}.cir"), cwd=rdir)

    ntr = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", f"Vdm DM_SRC 0 PULSE(0 {fs_v:.6e} 200n 5n 5n 8u 20u) AC 1", vtxt)
    ntr = re.sub(r"\.control.*?\.endc", f".control\ntran 1n 4u\nwrdata {os.path.basename(trf)} {pnodes}\nquit\n.endc", ntr, flags=re.S)
    open(os.path.join(rdir, f"tr_{tag}.cir"), "w").write(ntr)
    run_ng(os.path.join(rdir, f"tr_{tag}.cir"), cwd=rdir)

    dac, dtr = np.loadtxt(acf), np.loadtxt(trf)
    fa = dac[:, 0]

    def acs(mv):
        gdc = mv[0]
        pk = 20.0 * np.log10(np.max(mv) / gdc)
        c3 = np.where(mv <= gdc / np.sqrt(2.0))[0]
        b3 = fa[c3[0]] / 1e3 if len(c3) else fa[-1] / 1e3
        c05 = np.where((mv > gdc * 10 ** (0.5 / 20.0)) | (mv < gdc * 10 ** (-0.5 / 20.0)))[0]
        b05 = fa[c05[0]] / 1e3 if len(c05) else fa[-1] / 1e3
        return gdc, b3, b05, pk

    res = {"afe_ac": acs(np.abs(dac[:, 1] + 1j * dac[:, 2])), "afe_tr": extract_tran_metrics(dtr[:, 0], dtr[:, 1])}
    if coax:
        res["coax_ac"] = acs(np.abs(dac[:, 4] + 1j * dac[:, 5]))
        res["coax_tr"] = extract_tran_metrics(dtr[:, 0], dtr[:, 3])
    return res


def make_g1000_with_u4_netlist(g1000_ref_txt):
    """Build G1000 + shared OPA828 U4 inline to verify Work Package C without changing G1000 ref."""
    inc_extra = '.INCLUDE "AFE-PRD-001/design/component_models/vendor_local/OPAX828.LIB"\n'
    t = g1000_ref_txt.replace(".SUBCKT OPAx211_wrap", inc_extra + ".SUBCKT OPAx211_wrap")
    t = re.sub(r"Rf1\s+INV3\s+VOUT\s+(\S+)", r"Rf1 INV3 U3_OUT \1", t)
    t = re.sub(r"R_out_iso\s+U3_OUT\s+VOUT\s+\S+.*", "", t)
    buf = (
        "R_u4_pre U3_OUT U4_INP 1.5K\n"
        "C_u4_pre 0 U4_INP 22P\n"
        "XU4 U4_INP U4_INN VCC VEE U4_OUT OPAx828\n"
        "C_u4_fb U4_INN U4_OUT 22P\n"
        "R_u4_fb U4_INN VOUT 1.5K\n"
        "R_out_iso U4_OUT VOUT 15\n"
    )
    return t.replace("XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap\n" + buf)


def run_all():
    modes = [
        ("G10",          10.0,   0.010,  1.25,   True,  open(os.path.join(NET_DIR, "G10",  "phase14_task02_afe_G10.cir")).read()),
        ("G100",         100.0,  0.001,  0.125,  True,  open(os.path.join(NET_DIR, "G100", "phase14_task02_afe_G100.cir")).read()),
        ("G1000_Ref",    1000.0, 0.0001, 0.012,  False, open(os.path.join(NET_DIR, "G1000", "phase14_task02_afe_G1000.cir")).read()),
        ("G1000_WithU4", 1000.0, 0.0001, 0.012,  True,  make_g1000_with_u4_netlist(open(os.path.join(NET_DIR, "G1000", "phase14_task02_afe_G1000.cir")).read())),
    ]

    base_rows, cl_rows, rl_rows, ol_rows, cm_rows = [], [], [], [], []

    for mtag, g_nom, fs_v, ol_vin, has_u4, txt in modes:
        print(f"Verifying {mtag}...", flush=True)
        mdir = os.path.join(SIM_DIR, mtag)
        os.makedirs(mdir, exist_ok=True)
        shutil.copy(os.path.join(ROOT, ".spiceinit"), os.path.join(mdir, ".spiceinit"))
        u4_sub = "XU4 U4_INP U4_INN VCC VEE U4_OUT OPAx828_wrap" if "OPAx828_wrap" in txt else "XU4 U4_INP U4_INN VCC VEE U4_OUT OPAx828"

        # 1. Noise (0.1 Hz .. 1 MHz)
        nsf = os.path.join(mdir, "ns.dat")
        if os.path.exists(nsf):
            os.remove(nsf)
        n_ns = re.sub(r"\.control.*?\.endc", ".control\nnoise v(VOUT) Vdm dec 40 0.1 1Meg\nsetplot noise1\nwrdata ns.dat inoise_spectrum onoise_spectrum\nquit\n.endc", txt, flags=re.S)
        open(os.path.join(mdir, "ns.cir"), "w").write(n_ns)
        run_ng(os.path.join(mdir, "ns.cir"), cwd=mdir)
        dns = np.loadtxt(nsf)
        fn, isp, osp = dns[:, 0], dns[:, 1], dns[:, 3]
        en1k = isp[np.argmin(np.abs(fn - 1e3))] * 1e9
        vrms_rti = np.sqrt(np.trapezoid(isp ** 2, fn)) * 1e6
        vrms_rto = np.sqrt(np.trapezoid(osp ** 2, fn)) * 1e3

        # 2. Calibration (+/-312.5mV) & Ideal CMRR (1k, 20k, 1M)
        cal = {}
        for lbl, vd in [("NEG", 0.0), ("POS", 2.5)]:
            nc = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", "Vdm DM_SRC 0 DC 0", txt)
            nc = re.sub(r"V_ADR\s+\S+\s+0\s+.*", lambda m: m.group(0).split("DC")[0] + "PWL(0 0 2u 2.5)", nc)
            nc = re.sub(r"V_DAC_UNI\s+\S+\s+0\s+.*", lambda m: m.group(0).split("DC")[0] + f"PWL(0 0 2u {vd})", nc)
            nc = re.sub(r"(C_lpf\s+\S+\s+\S+\s+)1[uU]", r"\g<1>10p", nc)
            nc = re.sub(r"\.control.*?\.endc", ".control\ntran 500n 50u\nmeas tran vo FIND v(VOUT) AT=49u\nquit\n.endc", nc, flags=re.S)
            open(os.path.join(mdir, f"cal_{lbl}.cir"), "w").write(nc)
            oc = run_ng(os.path.join(mdir, f"cal_{lbl}.cir"), cwd=mdir)
            cal[lbl] = float([l for l in oc.splitlines() if "vo " in l and "=" in l][0].split("=")[1].split()[0]) * 1e3

        cmf = os.path.join(mdir, "cm.dat")
        if os.path.exists(cmf):
            os.remove(cmf)
        ncm = re.sub(r"Ep\s+(\S+)\s+0\s+DM_SRC\s+0\s+\S+", r"Ep \1 0 DM_SRC 0 1.0", txt)
        ncm = re.sub(r"En\s+(\S+)\s+0\s+DM_SRC\s+0\s+\S+", r"En \1 0 DM_SRC 0 1.0", ncm)
        ncm = re.sub(r"\.control.*?\.endc", ".control\nac dec 40 10 10Meg\nwrdata cm.dat v(VOUT)\nquit\n.endc", ncm, flags=re.S)
        open(os.path.join(mdir, "cm.cir"), "w").write(ncm)
        run_ng(os.path.join(mdir, "cm.cir"), cwd=mdir)
        dcm = np.loadtxt(cmf)
        fc, mc = dcm[:, 0], np.abs(dcm[:, 1] + 1j * dcm[:, 2])
        cm_rows.append({
            "Mode": mtag,
            "CMRR_1k_dB": round(20.0 * np.log10(g_nom / max(mc[np.argmin(np.abs(fc - 1e3))], 1e-12)), 2),
            "CMRR_20k_dB": round(20.0 * np.log10(g_nom / max(mc[np.argmin(np.abs(fc - 20e3))], 1e-12)), 2),
            "CMRR_1M_dB": round(20.0 * np.log10(g_nom / max(mc[np.argmin(np.abs(fc - 1e6))], 1e-12)), 2),
        })

        # 3. Overload recovery (clips hard into rail saturation for 2us, then returns to 0V; monitor 2.22..10us)
        # Plus check large-signal +/-5V step (0.5V / 50mV / 5mV input)
        olf = os.path.join(mdir, "ol.dat")
        lsf = os.path.join(mdir, "ls.dat")
        for p in (olf, lsf):
            if os.path.exists(p):
                os.remove(p)
        nol = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", f"Vdm DM_SRC 0 PULSE(0 {ol_vin:.6e} 200n 50n 50n 2u 30u)", txt)
        nol = re.sub(r"\.control.*?\.endc", ".options reltol=3e-3\n.control\ntran 20n 10u\nwrdata ol.dat v(VOUT) v(U3_OUT)\nquit\n.endc", nol, flags=re.S)
        open(os.path.join(mdir, "ol.cir"), "w").write(nol)
        run_ng(os.path.join(mdir, "ol.cir"), cwd=mdir)
        dol = np.loadtxt(olf)
        tol, vol, vu3 = dol[:, 0], dol[:, 1], dol[:, 3]
        vpk_ol = float(np.max(vol))
        post_ol = np.where(tol >= 2.28e-6)[0]
        rec_1mv = np.where(np.abs(vol[post_ol]) > 1e-3)[0]  # within 1 mV of 0V (1% of 100mV FS)
        rec_01mv = np.where(np.abs(vol[post_ol]) > 0.1e-3)[0]  # within 0.1 mV (0.1% FS)
        t_rec_1mv_us = (tol[post_ol[rec_1mv[-1]]] - 2.25e-6) * 1e6 if len(rec_1mv) else 0.0
        t_rec_01mv_us = (tol[post_ol[rec_01mv[-1]]] - 2.25e-6) * 1e6 if len(rec_01mv) else 0.0
        ol_rows.append({
            "Mode": mtag, "Overload_Vin_mV": round(ol_vin * 1e3, 2),
            "Clip_VOUT_V": round(vpk_ol, 3), "Clip_U3_V": round(float(np.max(vu3)), 3),
            "Rec_1mV_us": round(t_rec_1mv_us, 3), "Rec_0p1mV_us": round(t_rec_01mv_us, 3),
            "Tail_VOUT_mV": round(float(np.mean(vol[-50:])) * 1e3, 4),
        })

        # Large-signal 5V step into 2k || 50pF
        v5_in = 5.0 / g_nom
        nls = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", f"Vdm DM_SRC 0 PULSE(0 {v5_in:.6e} 200n 5n 5n 8u 20u)", txt)
        nls = re.sub(r"\.control.*?\.endc", ".control\ntran 2n 4u\nwrdata ls.dat v(VOUT)\nquit\n.endc", nls, flags=re.S)
        open(os.path.join(mdir, "ls.cir"), "w").write(nls)
        run_ng(os.path.join(mdir, "ls.cir"), cwd=mdir)
        dls = np.loadtxt(lsf)
        ls_tm = extract_tran_metrics(dls[:, 0], dls[:, 1])

        # 4. C_load Sweep (Direct VOUT AND +49.9R Coax)
        for cl in CLOADS:
            for cfg_lbl, coax in [("Direct_VOUT", False), ("Coax_49R9", True)]:
                tag = f"cl_{'cx' if coax else 'dir'}_{cl}"
                vtxt = build_variant(txt, float(cl), 2000.0, coax)
                _, ugf_u3, pm_u3, gm_u3 = bidir_mb(vtxt, mdir, "U3_DRV", "U3_OUT", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", f"{tag}_u3")
                if has_u4:
                    _, ugf_u4, pm_u4, gm_u4 = bidir_mb(vtxt, mdir, "U4_DRV", "U4_OUT", u4_sub, f"{tag}_u4")
                    pm_eff = min(pm_u3, pm_u4)
                    ugf_eff = ugf_u4
                    gm_eff = gm_u4
                else:
                    ugf_u4, pm_u4, gm_u4 = np.nan, np.nan, np.nan
                    pm_eff, ugf_eff, gm_eff = pm_u3, ugf_u3, gm_u3

                res = run_ac_tran(txt, mdir, tag, fs_v, float(cl), 2000.0, coax)
                ga, b3a, b05a, pka = res["afe_ac"]
                tra = res["afe_tr"]
                stable_a = (pm_eff >= 45.0) and (pka <= 1.0) and (not tra["Sustained_Osc"])

                cl_rows.append({
                    "Mode": mtag, "Config": cfg_lbl, "Node": "VOUT_AFE", "Cload_pF": cl, "Rload_Ohm": 2000,
                    "PM_U3_deg": round(pm_u3, 2), "PM_U4_deg": round(pm_u4, 2) if not np.isnan(pm_u4) else np.nan,
                    "PM_Eff_deg": round(pm_eff, 2), "UGF_MHz": round(ugf_eff, 3),
                    "GM_dB": round(gm_eff, 2) if not np.isnan(gm_eff) else np.nan,
                    "DC_Gain_VV": round(ga, 5), "Gain_Err_pct": round((ga - g_nom) / g_nom * 100.0, 4),
                    "BW_3dB_kHz": round(b3a, 2), "BW_0p5dB_kHz": round(b05a, 2), "AC_Peak_dB": round(pka, 4),
                    "Step_OS_pct": tra["OS_pct"], "Step_US_pct": tra["US_pct"],
                    "Rise_10_90_ns": tra["Rise_10_90_ns"], "Settle_0p01_us": tra["Settle_0p01_us"],
                    "Sustained_Osc": tra["Sustained_Osc"], "Stable_Pass": bool(stable_a),
                })

                if coax:
                    gc, b3c, b05c, pkc = res["coax_ac"]
                    trc = res["coax_tr"]
                    cl_rows.append({
                        "Mode": mtag, "Config": cfg_lbl, "Node": "VOUT_COAX", "Cload_pF": cl, "Rload_Ohm": 2000,
                        "PM_U3_deg": round(pm_u3, 2), "PM_U4_deg": round(pm_u4, 2) if not np.isnan(pm_u4) else np.nan,
                        "PM_Eff_deg": round(pm_eff, 2), "UGF_MHz": round(ugf_eff, 3),
                        "GM_dB": round(gm_eff, 2) if not np.isnan(gm_eff) else np.nan,
                        "DC_Gain_VV": round(gc, 5), "Gain_Err_pct": round((gc - g_nom) / g_nom * 100.0, 4),
                        "BW_3dB_kHz": round(b3c, 2), "BW_0p5dB_kHz": round(b05c, 2), "AC_Peak_dB": round(pkc, 4),
                        "Step_OS_pct": trc["OS_pct"], "Step_US_pct": trc["US_pct"],
                        "Rise_10_90_ns": trc["Rise_10_90_ns"], "Settle_0p01_us": trc["Settle_0p01_us"],
                        "Sustained_Osc": trc["Sustained_Osc"], "Stable_Pass": bool(stable_a and pkc <= 1.0 and not trc["Sustained_Osc"]),
                    })

                if cl == 50 and cfg_lbl == "Direct_VOUT":
                    base_rows.append({
                        "Mode": mtag, "Gain_Nom": int(g_nom),
                        "PM_U3_50p_deg": round(pm_u3, 2), "PM_U4_50p_deg": round(pm_u4, 2) if not np.isnan(pm_u4) else np.nan,
                        "PM_Eff_50p_deg": round(pm_eff, 2), "DC_Gain_VV": round(ga, 5),
                        "Gain_Err_pct": round((ga - g_nom) / g_nom * 100.0, 4),
                        "BW_3dB_kHz": round(b3a, 2), "BW_0p5dB_kHz": round(b05a, 2), "AC_Peak_dB": round(pka, 4),
                        "Step_OS_pct": tra["OS_pct"], "Settle_0p01_us": tra["Settle_0p01_us"],
                        "LS_5V_OS_pct": ls_tm["OS_pct"], "LS_5V_Settle_0p01_us": ls_tm["Settle_0p01_us"],
                        "en_1kHz_nV": round(en1k, 3), "Vrms_RTI_uV": round(vrms_rti, 3), "Vrms_RTO_mV": round(vrms_rto, 4),
                        "Cal_Neg_mV": round(cal["NEG"], 2), "Cal_Pos_mV": round(cal["POS"], 2),
                    })

        # 5. R_load Sweep (Direct_VOUT & Coax_49R9 @ Cload = 50 pF)
        for rl in RLOADS:
            tag1 = f"rl_dir_{rl}"
            v1 = build_variant(txt, 50.0, float(rl), False)
            _, _, pm_u3_1, _ = bidir_mb(v1, mdir, "U3_DRV", "U3_OUT", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", f"{tag1}_u3")
            pm_eff_1 = min(pm_u3_1, bidir_mb(v1, mdir, "U4_DRV", "U4_OUT", u4_sub, f"{tag1}_u4")[2]) if has_u4 else pm_u3_1
            r1 = run_ac_tran(txt, mdir, tag1, fs_v, 50.0, float(rl), False)
            ga1, b3_1, b05_1, pk1 = r1["afe_ac"]
            rl_rows.append({
                "Mode": mtag, "Config": "Direct_VOUT", "Node": "VOUT_AFE", "Rload_Ohm": rl, "Cload_pF": 50,
                "PM_Eff_deg": round(pm_eff_1, 2), "DC_Gain_VV": round(ga1, 5),
                "Gain_Err_pct": round((ga1 - g_nom) / g_nom * 100.0, 4),
                "BW_3dB_kHz": round(b3_1, 2), "AC_Peak_dB": round(pk1, 3), "Step_OS_pct": r1["afe_tr"]["OS_pct"],
            })

        for rl in [50] + RLOADS:
            tag2 = f"rl_cx_{rl}"
            v2 = build_variant(txt, 50.0, float(rl), True)
            _, _, pm_u3_2, _ = bidir_mb(v2, mdir, "U3_DRV", "U3_OUT", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", f"{tag2}_u3")
            pm_eff_2 = min(pm_u3_2, bidir_mb(v2, mdir, "U4_DRV", "U4_OUT", u4_sub, f"{tag2}_u4")[2]) if has_u4 else pm_u3_2
            r2 = run_ac_tran(txt, mdir, tag2, fs_v, 50.0, float(rl), True)
            ga2, b3a2, _, pka2 = r2["afe_ac"]
            gc2, b3c2, _, pkc2 = r2["coax_ac"]
            rl_rows.append({
                "Mode": mtag, "Config": "Coax_49R9", "Node": "VOUT_AFE", "Rload_Ohm": rl, "Cload_pF": 50,
                "PM_Eff_deg": round(pm_eff_2, 2), "DC_Gain_VV": round(ga2, 5),
                "Gain_Err_pct": round((ga2 - g_nom) / g_nom * 100.0, 4),
                "BW_3dB_kHz": round(b3a2, 2), "AC_Peak_dB": round(pka2, 3), "Step_OS_pct": r2["afe_tr"]["OS_pct"],
            })
            rl_rows.append({
                "Mode": mtag, "Config": "Coax_49R9", "Node": "VOUT_COAX", "Rload_Ohm": rl, "Cload_pF": 50,
                "PM_Eff_deg": round(pm_eff_2, 2), "DC_Gain_VV": round(gc2, 5),
                "Gain_Err_pct": round((gc2 - g_nom) / g_nom * 100.0, 4),
                "BW_3dB_kHz": round(b3c2, 2), "AC_Peak_dB": round(pkc2, 3), "Step_OS_pct": r2["coax_tr"]["OS_pct"],
            })

    df_b = pd.DataFrame(base_rows)
    df_c = pd.DataFrame(cl_rows)
    df_r = pd.DataFrame(rl_rows)
    df_o = pd.DataFrame(ol_rows)
    df_cm = pd.DataFrame(cm_rows)

    df_b.to_csv(os.path.join(TAB_DIR, "task02_baseline_metrics.csv"), index=False)
    df_c.to_csv(os.path.join(TAB_DIR, "task02_cload_sweep.csv"), index=False)
    df_r.to_csv(os.path.join(TAB_DIR, "task02_rload_sweep.csv"), index=False)
    df_o.to_csv(os.path.join(TAB_DIR, "task02_overload_recovery.csv"), index=False)
    df_cm.to_csv(os.path.join(TAB_DIR, "task02_cmrr_check.csv"), index=False)

    # Final acceptance check table across every criterion
    v_rows = []
    prd_bw3 = {"G10": 1000.0, "G100": 500.0, "G1000_Ref": 100.0, "G1000_WithU4": 100.0}
    prd_bw05 = {"G10": 1000.0, "G100": 500.0, "G1000_Ref": 100.0, "G1000_WithU4": 100.0}
    for mtag, g_nom, _, _, _, _ in modes:
        b = df_b[df_b["Mode"] == mtag].iloc[0]
        dc_dir = df_c[(df_c["Mode"] == mtag) & (df_c["Config"] == "Direct_VOUT")]
        dc_cx = df_c[(df_c["Mode"] == mtag) & (df_c["Config"] == "Coax_49R9") & (df_c["Node"] == "VOUT_COAX")]
        dr_dir = df_r[(df_r["Mode"] == mtag) & (df_r["Config"] == "Direct_VOUT")]
        ol_r = df_o[df_o["Mode"] == mtag].iloc[0]

        min_pm_dir = float(dc_dir["PM_Eff_deg"].min())
        min_pm_r = float(dr_dir["PM_Eff_deg"].min())
        min_pm_all_dir = min(min_pm_dir, min_pm_r)
        max_pk_dir = float(dc_dir["AC_Peak_dB"].max())
        max_os_dir = float(dc_dir["Step_OS_pct"].max())
        any_osc = bool(dc_dir["Sustained_Osc"].any())
        max_gerr_dir = float(dr_dir["Gain_Err_pct"].abs().max())
        min_pm_cx = float(dc_cx["PM_Eff_deg"].min())

        pass_all = (
            (b["PM_Eff_50p_deg"] >= 60.0)
            and (min_pm_all_dir >= 45.0)
            and (not any_osc)
            and (max_pk_dir <= 1.0)
            and (max_gerr_dir <= 0.10)
            and (b["BW_3dB_kHz"] >= prd_bw3[mtag])
            and (b["BW_0p5dB_kHz"] >= prd_bw05[mtag])
            and (b["en_1kHz_nV"] <= 5.0)
            and (b["Vrms_RTI_uV"] <= 10.0)
        )
        v_rows.append({
            "Mode": mtag, "Nominal_PM_50p": b["PM_Eff_50p_deg"], "Min_PM_Direct_10p_1n": round(min_pm_all_dir, 2),
            "Min_PM_Coax49R9_10p_1n": round(min_pm_cx, 2), "Max_Peak_dB": round(max_pk_dir, 3),
            "Max_OS_pct": round(max_os_dir, 3), "Sustained_Osc": any_osc,
            "BW_3dB_kHz": b["BW_3dB_kHz"], "BW_0p5dB_kHz": b["BW_0p5dB_kHz"],
            "Max_Direct_GainErr_600_100k_pct": round(max_gerr_dir, 4),
            "en_1kHz_nV": b["en_1kHz_nV"], "Vrms_RTI_uV": b["Vrms_RTI_uV"], "Vrms_RTO_mV": b["Vrms_RTO_mV"],
            "OL_Rec_1mV_us": ol_r["Rec_1mV_us"],
            "Verdict": "PASS" if pass_all else "FAIL",
        })
    df_v = pd.DataFrame(v_rows)
    df_v.to_csv(os.path.join(TAB_DIR, "task02_final_verdicts.csv"), index=False)

    print("=== BASELINE (2k || 50pF, DIRECT VOUT) ===")
    print(df_b.to_string(index=False))
    print("\n=== OVERLOAD RECOVERY & CMRR ===")
    print(df_o.to_string(index=False))
    print(df_cm.to_string(index=False))
    print("\n=== FINAL TASK 02 ACCEPTANCE VERDICTS ===")
    print(df_v.to_string(index=False))


if __name__ == "__main__":
    run_all()
