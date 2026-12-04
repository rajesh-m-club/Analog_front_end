"""
AFE-PRD-001 Phase 14 Task 02 — Script 2: Fine-Tuning & Work Package C Check
  1. Fixes 10 pF decoupled outer-PM bug cleanly and sweeps Decoup828 (Rfb/Rpre, Cfb/Cpre, R_iso)
     on G10 to maximize BW +/-0.5dB (>= 1.0 MHz margin) + PM_50p (>= 60 deg) + Min_PM_10_1n (>= 55 deg).
  2. Checks whether any single-U3 G100 option (Cf=14..18p, R_iso=27..33R) meets all criteria
     vs identical shared Decoup828 output buffer stage.
  3. Checks G1000 preserved Task 01 reference AND G1000 with Decoup828 inline (Work Package C).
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
TUN_DIR = os.path.join(ROOT, "verification", "_sim_work", "task02", "tune")
TAB_DIR = os.path.join(ROOT, "verification", "results", "tables", "task02")

os.makedirs(TUN_DIR, exist_ok=True)
shutil.copy(os.path.join(ROOT, ".spiceinit"), os.path.join(TUN_DIR, ".spiceinit"))

CLOADS = [10, 50, 75, 100, 250, 500, 1000]


def run_ng(cir_path, cwd=TUN_DIR, timeout=45):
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
    txt = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", "Vdm DM_SRC 0 DC 0", net_txt)
    txt = txt.replace(subckt_line_old, subckt_line_old.replace(f" {out_node} ", f" {drv_node} "))
    vf = os.path.join(TUN_DIR, f"mbv_{tag}.dat")
    if_ = os.path.join(TUN_DIR, f"mbi_{tag}.dat")
    for p in (vf, if_):
        if os.path.exists(p):
            os.remove(p)

    nv = txt.replace(".control", f"V_brk {out_node} {drv_node} DC 0 AC 1\n.control")
    nv = re.sub(r"\.control.*?\.endc", f".control\nac dec 50 1 200Meg\nwrdata {os.path.basename(vf)} v({out_node})\nquit\n.endc", nv, flags=re.S)
    open(os.path.join(TUN_DIR, f"mbv_{tag}.cir"), "w").write(nv)
    run_ng(os.path.join(TUN_DIR, f"mbv_{tag}.cir"))

    ni = txt.replace(".control", f"V_brk {out_node} {drv_node} DC 0 AC 0\nI_inj 0 {out_node} DC 0 AC 1\n.control")
    ni = re.sub(r"\.control.*?\.endc", f".control\nac dec 50 1 200Meg\nwrdata {os.path.basename(if_)} i(V_brk)\nquit\n.endc", ni, flags=re.S)
    open(os.path.join(TUN_DIR, f"mbi_{tag}.cir"), "w").write(ni)
    run_ng(os.path.join(TUN_DIR, f"mbi_{tag}.cir"))

    dv = np.loadtxt(vf)
    di = np.loadtxt(if_)
    t_c = 1.0 / ((dv[:, 1] + 1j * dv[:, 2]) + (1.0 - (di[:, 1] + 1j * di[:, 2]))) - 1.0
    return middlebrook_metrics(dv[:, 0], t_c)


def make_net(base_cir_path, cfg):
    txt = open(base_cir_path, encoding="utf-8").read()
    inc_extra = '.INCLUDE "AFE-PRD-001/design/component_models/vendor_local/OPAX828.LIB"\n'
    txt = txt.replace(".SUBCKT OPAx211_wrap", inc_extra + ".SUBCKT OPAx211_wrap")
    txt = re.sub(r"(Cf2\s+NON3\s+REF_BUF\s+)\S+", rf"\g<1>{cfg['cf_pf']}P", txt)
    txt = re.sub(r"(Cf1\s+INV3\s+U3_OUT\s+)\S+", rf"\g<1>{cfg['cf_pf']}P", txt)
    if cfg["topo"] == "single_u3":
        txt = re.sub(r"(R_out_iso\s+U3_OUT\s+VOUT\s+)\S+", rf"\g<1>{cfg['riso']}", txt)
    else:
        txt = re.sub(r"Rf1\s+INV3\s+VOUT\s+(\S+)", r"Rf1 INV3 U3_OUT \1", txt)
        txt = re.sub(r"R_out_iso\s+U3_OUT\s+VOUT\s+\S+.*", "", txt)
        buf = (
            f"R_u4_pre U3_OUT U4_INP {cfg['rpre']}\n"
            f"C_u4_pre U4_INP 0 {cfg['cpre']}P\n"
            f"XU4 U4_INP U4_INN VCC VEE U4_OUT OPAx828\n"
            f"R_u4_fb VOUT U4_INN {cfg['rfb']}\n"
            f"C_u4_fb U4_OUT U4_INN {cfg['cfb']}P\n"
            f"R_out_iso U4_OUT VOUT {cfg['riso']}\n"
        )
        txt = txt.replace("XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap",
                          "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap\n" + buf)
    return txt


def eval_cfg(mode_tag, g_nom, fs_v, base_cir, cfg):
    txt = make_net(base_cir, cfg)
    nm = cfg["name"]

    # Measure U3 PM cleanly at 50 pF (also decoupled -> independent of Cload)
    tx50 = re.sub(r"(Rload\s+0\s+VOUT\s+)\S+", r"\g<1>2000", txt)
    tx50 = re.sub(r"(Cload\s+0\s+VOUT\s+)\S+", r"\g<1>50P", tx50)
    _, pm_u3 = bidir_mb_loop(tx50, "U3_DRV", "U3_OUT", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", f"{nm}_u3")

    pms = {}
    pk_max = 0.0
    os_max = 0.0
    bw3 = bw05 = en1k = np.nan
    for cl in CLOADS:
        tx = re.sub(r"(Rload\s+0\s+VOUT\s+)\S+", r"\g<1>2000", txt)
        tx = re.sub(r"(Cload\s+0\s+VOUT\s+)\S+", rf"\g<1>{cl}P", tx)
        if cfg["topo"] == "single_u3":
            _, pm_c = bidir_mb_loop(tx, "U3_DRV", "U3_OUT", "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", f"{nm}_{cl}")
            pms[cl] = pm_c
        else:
            _, pm_u4 = bidir_mb_loop(tx, "U4_DRV", "U4_OUT", "XU4 U4_INP U4_INN VCC VEE U4_OUT OPAx828", f"{nm}_{cl}")
            pms[cl] = min(pm_u3, pm_u4)

        if cl in (50, 250, 1000):
            acf = os.path.join(TUN_DIR, f"ac_{nm}_{cl}.dat")
            trf = os.path.join(TUN_DIR, f"tr_{nm}_{cl}.dat")
            nsf = os.path.join(TUN_DIR, f"ns_{nm}_{cl}.dat")
            for p in (acf, trf, nsf):
                if os.path.exists(p):
                    os.remove(p)
            ns_c = f"\nnoise v(VOUT) Vdm dec 30 0.1 1Meg\nsetplot noise1\nwrdata {os.path.basename(nsf)} inoise_spectrum" if cl == 50 else ""
            nac = re.sub(r"\.control.*?\.endc", f".control\nac dec 50 0.1 50Meg\nwrdata {os.path.basename(acf)} v(VOUT){ns_c}\nquit\n.endc", tx, flags=re.S)
            open(os.path.join(TUN_DIR, f"ac_{nm}_{cl}.cir"), "w").write(nac)
            run_ng(os.path.join(TUN_DIR, f"ac_{nm}_{cl}.cir"))

            ntr = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", f"Vdm DM_SRC 0 PULSE(0 {fs_v:.6e} 200n 5n 5n 8u 20u) AC 1", tx)
            ntr = re.sub(r"\.control.*?\.endc", f".control\ntran 1n 4u\nwrdata {os.path.basename(trf)} v(VOUT)\nquit\n.endc", ntr, flags=re.S)
            open(os.path.join(TUN_DIR, f"tr_{nm}_{cl}.cir"), "w").write(ntr)
            run_ng(os.path.join(TUN_DIR, f"tr_{nm}_{cl}.cir"))

            dac = np.loadtxt(acf)
            fa, ma = dac[:, 0], np.abs(dac[:, 1] + 1j * dac[:, 2])
            gdc = ma[0]
            pk_max = max(pk_max, 20.0 * np.log10(np.max(ma) / gdc))
            dtr = np.loadtxt(trf)
            ts, vs = dtr[:, 0], dtr[:, 1]
            vf = np.mean(vs[-100:])
            vi = np.mean(vs[ts <= 198e-9])
            os_max = max(os_max, (np.max(vs[ts >= 200e-9]) - vf) / abs(vf - vi) * 100.0)
            if cl == 50:
                c3 = np.where(ma <= gdc / np.sqrt(2.0))[0]
                bw3 = fa[c3[0]] / 1e3 if len(c3) else fa[-1] / 1e3
                c05 = np.where((ma > gdc * 10 ** (0.5 / 20.0)) | (ma < gdc * 10 ** (-0.5 / 20.0)))[0]
                bw05 = fa[c05[0]] / 1e3 if len(c05) else fa[-1] / 1e3
                dns = np.loadtxt(nsf)
                en1k = dns[np.argmin(np.abs(dns[:, 0] - 1e3)), 1] * 1e9

    return {
        "Mode": mode_tag, "Name": nm, "PM_U3_50p": round(pm_u3, 2),
        "PM_10p": round(pms[10], 2), "PM_50p": round(pms[50], 2),
        "PM_250p": round(pms[250], 2), "PM_1000p": round(pms[1000], 2),
        "Min_PM": round(min(pms.values()), 2),
        "BW3_kHz": round(bw3, 1), "BW0p5_kHz": round(bw05, 1),
        "Max_Peak_dB": round(pk_max, 3), "Max_OS_pct": round(os_max, 3),
        "en_1k_nV": round(en1k, 3),
    }


def main():
    g10 = os.path.join(T01_DIR, "G10", "phase14_rev1_afe_G10.cir")
    g100 = os.path.join(T01_DIR, "G100", "phase14_rev1_afe_G100.cir")
    g1000 = os.path.join(T01_DIR, "G1000", "phase14_rev1_afe_G1000.cir")

    cfgs = [
        # G10 tuning of Decoup828 (shared U4 values!)
        ("G10", 10.0, 0.010, g10, {"name": "G10_828_2k22p_R15_Cf15", "topo": "decoup", "cf_pf": 15.0, "rpre": 2000, "cpre": 22.0, "rfb": 2000, "cfb": 22.0, "riso": 15.0}),
        ("G10", 10.0, 0.010, g10, {"name": "G10_828_1k5_22p_R15_Cf18", "topo": "decoup", "cf_pf": 18.0, "rpre": 1500, "cpre": 22.0, "rfb": 1500, "cfb": 22.0, "riso": 15.0}),
        ("G10", 10.0, 0.010, g10, {"name": "G10_828_1k5_22p_R22_Cf18", "topo": "decoup", "cf_pf": 18.0, "rpre": 1500, "cpre": 22.0, "rfb": 1500, "cfb": 22.0, "riso": 22.0}),
        ("G10", 10.0, 0.010, g10, {"name": "G10_828_2k_22p_R22_Cf22", "topo": "decoup", "cf_pf": 22.0, "rpre": 2000, "cpre": 22.0, "rfb": 2000, "cfb": 22.0, "riso": 22.0}),
        # G100 single-U3 sweet spot vs identical U4 shared buffer!
        ("G100", 100.0, 0.001, g100, {"name": "G100_S3_Cf15_R27", "topo": "single_u3", "cf_pf": 15.0, "riso": 27.0}),
        ("G100", 100.0, 0.001, g100, {"name": "G100_S3_Cf18_R30", "topo": "single_u3", "cf_pf": 18.0, "riso": 30.0}),
        ("G100", 100.0, 0.001, g100, {"name": "G100_828_1k5_22p_R15_Cf4p7", "topo": "decoup", "cf_pf": 4.7, "rpre": 1500, "cpre": 22.0, "rfb": 1500, "cfb": 22.0, "riso": 15.0}),
        ("G100", 100.0, 0.001, g100, {"name": "G100_828_1k5_22p_R22_Cf4p7", "topo": "decoup", "cf_pf": 4.7, "rpre": 1500, "cpre": 22.0, "rfb": 1500, "cfb": 22.0, "riso": 22.0}),
        # Work package C: G1000 preserved ref vs G1000 with Decoup828 inline
        ("G1000", 1000.0, 0.0001, g1000, {"name": "G1000_T01_PreservedRef", "topo": "single_u3", "cf_pf": 4.7, "riso": 22.0}),
        ("G1000", 1000.0, 0.0001, g1000, {"name": "G1000_828_1k5_22p_R15", "topo": "decoup", "cf_pf": 4.7, "rpre": 1500, "cpre": 22.0, "rfb": 1500, "cfb": 22.0, "riso": 15.0}),
    ]

    rows = []
    for m, g, fs, bc, c in cfgs:
        print(f"Tuning {c['name']}...", flush=True)
        rows.append(eval_cfg(m, g, fs, bc, c))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(TAB_DIR, "candidate_fine_tuning.csv"), index=False)
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
