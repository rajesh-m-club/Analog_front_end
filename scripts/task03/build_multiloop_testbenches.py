"""
AFE-PRD-001 Phase 14 Task 03 — Script 1: Multiloop SPICE Testbench Builder & Runner
Constructs exact SPICE netlists from the unmodified Phase 14 Task 02 Qucs-S exports
for:
  1. Nominal DC/AC/Tran reproduction against Task 02 baseline.
  2. Individual bidirectional Middlebrook (U3 alone, U4 alone, exact radian unwrapping).
  3. Coupled 2-Port Return-Ratio Matrix L(s) = (I + Zo*Yi)^-1 * H via 4-run exact
     voltage/current injection at (U3_OUT, U4_OUT) without altering DC operating points.
  4. Independent Bode Sequential Return Difference cross-check:
     det[I + L(s)] == (1 + T_U3 | U4 closed) * (1 + T_U4 | U3 open AC-choke).
Preserves all Phase 1-13 and Phase 14 Task 01/02 files strictly untouched.
"""
import os
import re
import shutil
import subprocess
import numpy as np

NGSPICE = os.environ.get("NGSPICE_BIN", "ngspice_con")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
T02_NET = os.path.join(ROOT, "design", "netlists", "task02_baseline")
T02_TAB = os.path.join(ROOT, "verification", "results", "tables", "task02")
T03_SIM = os.path.join(ROOT, "verification", "_sim_work", "task03")
T03_TAB = os.path.join(ROOT, "verification", "results", "tables", "task03")


def ensure_simdir(subdir):
    p = os.path.join(T03_SIM, subdir)
    os.makedirs(p, exist_ok=True)
    shutil.copy(os.path.join(ROOT, ".spiceinit"), os.path.join(p, ".spiceinit"))
    return p


def run_ng(cir_path, cwd, timeout=60):
    r = subprocess.run([NGSPICE, "-b", cir_path], cwd=cwd, capture_output=True, text=True, timeout=timeout)
    comb = r.stdout + "\n" + r.stderr
    if r.returncode != 0 or "aborted" in comb.lower() or "Error:" in comb:
        raise RuntimeError(f"ngspice failed on {cir_path}:\n{comb[-600:]}")
    return r.stdout


def load_task02_netlists():
    """Loads exact Task 02 Qucs-S netlists and constructs G1000_WithU4 cleanly."""
    g10 = open(os.path.join(T02_NET, "phase14_task02_afe_G10.cir"), encoding="utf-8").read()
    g100 = open(os.path.join(T02_NET, "phase14_task02_afe_G100.cir"), encoding="utf-8").read()
    g1000_ref = open(os.path.join(T02_NET, "phase14_task02_afe_G1000.cir"), encoding="utf-8").read()

    # Construct G1000 + OPA828 U4 inline identically to Task 02 G100/G10 output buffer
    inc_828 = f'.INCLUDE "{ROOT.replace(os.sep, "/")}/design/component_models/vendor_local/OPAX828.LIB"\n'
    wrap_828 = ".SUBCKT OPAx828_wrap _net0 _net1 _net2 _net3 _net4\nXX1 _net0 _net1 _net2 _net3 _net4 OPAx828\n.ENDS\n"
    g1000_u4 = g1000_ref.replace(".SUBCKT OPAx211_wrap", inc_828 + wrap_828 + ".SUBCKT OPAx211_wrap")
    g1000_u4 = re.sub(r"Rf1\s+INV3\s+VOUT\s+(\S+)", r"Rf1 INV3 U3_OUT \1", g1000_u4)
    g1000_u4 = re.sub(r"R_out_iso\s+U3_OUT\s+VOUT\s+\S+.*", "", g1000_u4)
    buf = (
        "R_u4_pre U3_OUT U4_INP 1.5K tc1=0.0 tc2=0.0\n"
        "C_u4_pre 0 U4_INP 22P\n"
        "XU4 U4_INP U4_INN VCC VEE U4_OUT OPAx828_wrap\n"
        "C_u4_fb U4_INN U4_OUT 22P\n"
        "R_u4_fb U4_INN VOUT 1.5K tc1=0.0 tc2=0.0\n"
        "R_out_iso U4_OUT VOUT 15 tc1=0.0 tc2=0.0\n"
    )
    g1000_u4 = g1000_u4.replace("XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap",
                                "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap\n" + buf)
    abs_vdir = f"{ROOT.replace(os.sep, '/')}/design/component_models/vendor_local/"
    g10 = g10.replace("../../component_models/vendor_local/", abs_vdir)
    g100 = g100.replace("../../component_models/vendor_local/", abs_vdir)
    g1000_ref = g1000_ref.replace("../../component_models/vendor_local/", abs_vdir)
    g1000_u4 = g1000_u4.replace("../../component_models/vendor_local/", abs_vdir)
    return {
        "G10":          {"nom": 10.0,   "fs_v": 0.010,  "has_u4": True,  "txt": g10},
        "G100":         {"nom": 100.0,  "fs_v": 0.001,  "has_u4": True,  "txt": g100},
        "G1000_Ref":    {"nom": 1000.0, "fs_v": 0.0001, "has_u4": False, "txt": g1000_ref},
        "G1000_WithU4": {"nom": 1000.0, "fs_v": 0.0001, "has_u4": True,  "txt": g1000_u4},
    }


def apply_load(txt, cl_pf=50.0, rl_ohm=2000.0, coax_49p9=False):
    t = re.sub(r"(Rload\s+0\s+VOUT\s+)\S+", rf"\g<1>{rl_ohm}", txt)
    t = re.sub(r"(Cload\s+0\s+VOUT\s+)\S+", rf"\g<1>{cl_pf}P", t)
    if coax_49p9:
        t = re.sub(r"Rload\s+0\s+VOUT\s+(\S+)", r"Rload 0 VOUT_COAX \1", t)
        t = re.sub(r"Cload\s+0\s+VOUT\s+(\S+)", r"Cload 0 VOUT_COAX \1\nR_coax_term VOUT VOUT_COAX 49.9", t)
    return t


def scalar_margin(f, t_c):
    """Exact radian-unwrapped UGF, PM, GM, and Sensitivity Peak |1/(1+T)|."""
    mag = np.abs(t_c)
    db = 20.0 * np.log10(np.maximum(mag, 1e-12))
    ph = np.degrees(np.unwrap(np.angle(t_c)))
    if ph[0] > 90.0:
        ph -= 360.0
    elif ph[0] < -90.0:
        ph += 360.0

    # Sensitivity Ms = max |1 / (1 + T)|
    ms_lin = float(np.max(1.0 / np.maximum(np.abs(1.0 + t_c), 1e-12)))
    ms_db = 20.0 * np.log10(ms_lin)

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

    return {
        "DC_T_dB": float(db[0]),
        "UGF_MHz": float(ugf / 1e6) if not np.isnan(ugf) else np.nan,
        "PM_deg": float(pm) if not np.isnan(pm) else np.nan,
        "GM_dB": float(gm) if not np.isnan(gm) else np.nan,
        "Sens_Ms_dB": float(ms_db),
    }, db, ph


def run_single_bidir_mb(vtxt, simdir, drv, outn, subckt_old, tag, f_max="200Meg", open_u3_ac=False):
    """Runs exact bidirectional Middlebrook injection at one op-amp output pin."""
    t = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", "Vdm DM_SRC 0 DC 0", vtxt)
    if open_u3_ac:
        # Preserve exact DC operating point and U3 passive Zo while zeroing U3 diff AC drive (>=1Hz)
        assert outn != "U3_OUT"
        t = t.replace("XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap",
                      "C_open_u3 INV3 NON3 1k\nXU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap")
    assert subckt_old in t, f"Missing subckt line: {subckt_old}"
    t = t.replace(subckt_old, subckt_old.replace(f" {outn} ", f" {drv} "))

    vf, if_ = os.path.join(simdir, f"s_mbv_{tag}.dat"), os.path.join(simdir, f"s_mbi_{tag}.dat")
    for p in (vf, if_):
        if os.path.exists(p):
            os.remove(p)

    nv = t.replace(".control", f"V_brk {outn} {drv} DC 0 AC 1\n.control")
    nv = re.sub(r"\.control.*?\.endc", f".control\nac dec 60 1 {f_max}\nwrdata {os.path.basename(vf)} v({outn})\nquit\n.endc", nv, flags=re.S)
    open(os.path.join(simdir, f"s_mbv_{tag}.cir"), "w").write(nv)
    run_ng(os.path.join(simdir, f"s_mbv_{tag}.cir"), cwd=simdir)

    ni = t.replace(".control", f"V_brk {outn} {drv} DC 0 AC 0\nI_inj 0 {outn} DC 0 AC 1\n.control")
    ni = re.sub(r"\.control.*?\.endc", f".control\nac dec 60 1 {f_max}\nwrdata {os.path.basename(if_)} i(V_brk)\nquit\n.endc", ni, flags=re.S)
    open(os.path.join(simdir, f"s_mbi_{tag}.cir"), "w").write(ni)
    run_ng(os.path.join(simdir, f"s_mbi_{tag}.cir"), cwd=simdir)

    dv, di = np.loadtxt(vf), np.loadtxt(if_)
    f = dv[:, 0]
    vy = dv[:, 1] + 1j * dv[:, 2]
    ix = di[:, 1] + 1j * di[:, 2]
    t_c = 1.0 / (vy + 1.0 - ix) - 1.0
    m, db, ph = scalar_margin(f, t_c)
    return f, t_c, m, db, ph


def run_2port_return_ratio_matrix(vtxt, simdir, tag, f_max="200Meg"):
    """
    Exact 2-Port Coupled Return-Ratio Matrix L(s) around simultaneous breaks at U3 and U4:
      Break 1: XU3 output U3_DRV <-> U3_OUT (V_brk1 U3_OUT U3_DRV)
      Break 2: XU4 output U4_DRV <-> U4_OUT (V_brk2 U4_OUT U4_DRV)
    4 intact-DC runs (V1, V2, I1, I2) yield exact 2x2 matrices:
      VB_V (2x2), Ibrk_V (2x2), VB_I (2x2), Ibrk_I (2x2).
    Exact 2-port identity (proven from v_A = -H v_B + Zo i_A, i_B = Yi v_B):
      Zo = inv(VB_V) @ VB_I
      Yi = -Ibrk_V @ inv(VB_V)
      (I + Zo*Yi + H) = inv(VB_V)
      L(s) = inv(I + Zo @ Yi) @ inv(VB_V) - I
      det[I + L(s)] = det(inv(I + Zo @ Yi) @ inv(VB_V))
    Also returns eigenvalues lam1(s), lam2(s) of L(s) for Generalized Nyquist,
    sensitivity ||(I + L)^-1||_2, and min |1 + lam_k| vector margin!
    """
    t = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", "Vdm DM_SRC 0 DC 0", vtxt)
    t = t.replace("XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap", "XU3 NON3 INV3 VCC VEE U3_DRV OPAx211_wrap")
    t = t.replace("XU4 U4_INP U4_INN VCC VEE U4_OUT OPAx828_wrap", "XU4 U4_INP U4_INN VCC VEE U4_DRV OPAx828_wrap")

    excs = [
        ("V1", "V_brk1 U3_OUT U3_DRV DC 0 AC 1\nV_brk2 U4_OUT U4_DRV DC 0 AC 0"),
        ("V2", "V_brk1 U3_OUT U3_DRV DC 0 AC 0\nV_brk2 U4_OUT U4_DRV DC 0 AC 1"),
        ("I1", "V_brk1 U3_OUT U3_DRV DC 0 AC 0\nV_brk2 U4_OUT U4_DRV DC 0 AC 0\nI_inj1 0 U3_OUT DC 0 AC 1"),
        ("I2", "V_brk1 U3_OUT U3_DRV DC 0 AC 0\nV_brk2 U4_OUT U4_DRV DC 0 AC 0\nI_inj2 0 U4_OUT DC 0 AC 1"),
    ]
    data = {}
    for ex_name, inj_blk in excs:
        dfp = os.path.join(simdir, f"m2p_{tag}_{ex_name}.dat")
        if os.path.exists(dfp):
            os.remove(dfp)
        nc = t.replace(".control", f"{inj_blk}\n.control")
        nc = re.sub(
            r"\.control.*?\.endc",
            f".control\nac dec 60 1 {f_max}\nwrdata {os.path.basename(dfp)} v(U3_OUT) v(U4_OUT) i(V_brk1) i(V_brk2)\nquit\n.endc",
            nc, flags=re.S,
        )
        open(os.path.join(simdir, f"m2p_{tag}_{ex_name}.cir"), "w").write(nc)
        run_ng(os.path.join(simdir, f"m2p_{tag}_{ex_name}.cir"), cwd=simdir)
        d = np.loadtxt(dfp)
        data[ex_name] = {
            "f": d[:, 0],
            "vb1": d[:, 1] + 1j * d[:, 2],
            "vb2": d[:, 4] + 1j * d[:, 5],
            "ib1": d[:, 7] + 1j * d[:, 8],
            "ib2": d[:, 10] + 1j * d[:, 11],
        }

    f = data["V1"]["f"]
    n_f = len(f)
    L_arr = np.zeros((n_f, 2, 2), dtype=complex)
    IplusL_arr = np.zeros((n_f, 2, 2), dtype=complex)
    det_IplusL = np.zeros(n_f, dtype=complex)
    lam1 = np.zeros(n_f, dtype=complex)
    lam2 = np.zeros(n_f, dtype=complex)
    ms_mimo = np.zeros(n_f, dtype=float)
    vec_margin = np.zeros(n_f, dtype=float)
    coupling_mag = np.zeros(n_f, dtype=float)

    eye2 = np.eye(2, dtype=complex)
    for k in range(n_f):
        vb_v = np.array([
            [data["V1"]["vb1"][k], data["V2"]["vb1"][k]],
            [data["V1"]["vb2"][k], data["V2"]["vb2"][k]],
        ], dtype=complex)
        ib_v = np.array([
            [data["V1"]["ib1"][k], data["V2"]["ib1"][k]],
            [data["V1"]["ib2"][k], data["V2"]["ib2"][k]],
        ], dtype=complex)
        vb_i = np.array([
            [data["I1"]["vb1"][k], data["I2"]["vb1"][k]],
            [data["I1"]["vb2"][k], data["I2"]["vb2"][k]],
        ], dtype=complex)

        inv_vb_v = np.linalg.inv(vb_v)
        zo = inv_vb_v @ vb_i
        yi = -ib_v @ inv_vb_v
        i_plus_zoyi = eye2 + zo @ yi
        i_plus_L = np.linalg.inv(i_plus_zoyi) @ inv_vb_v
        L_mat = i_plus_L - eye2

        L_arr[k] = L_mat
        IplusL_arr[k] = i_plus_L
        det_IplusL[k] = np.linalg.det(i_plus_L)

        # Eigenvalues of L(jw) tracked smoothly
        eigs = np.linalg.eigvals(L_mat)
        if k > 0:
            if abs(eigs[0] - lam1[k - 1]) + abs(eigs[1] - lam2[k - 1]) > abs(eigs[1] - lam1[k - 1]) + abs(eigs[0] - lam2[k - 1]):
                eigs = eigs[::-1]
        lam1[k], lam2[k] = eigs[0], eigs[1]

        # Generalized sensitivity norm ||(I + L)^-1||_2 = 1 / sigma_min(I + L)
        svals = np.linalg.svd(i_plus_L, compute_uv=False)
        ms_mimo[k] = 1.0 / max(float(np.min(svals)), 1e-12)
        vec_margin[k] = min(abs(1.0 + lam1[k]), abs(1.0 + lam2[k]))
        coupling_mag[k] = abs(L_mat[0, 1] * L_mat[1, 0]) / max(abs(L_mat[0, 0] * L_mat[1, 1]), 1e-15)

    return {
        "f": f, "L": L_arr, "IplusL": IplusL_arr,
        "det_IplusL": det_IplusL, "lam1": lam1, "lam2": lam2,
        "ms_mimo": ms_mimo, "vec_margin": vec_margin,
        "coupling_ratio": coupling_mag,
    }


def compute_nyquist_encirclements(z_curve):
    """
    Computes net clockwise encirclements of the origin for positive-frequency Nyquist branch
    by tracking exact continuous unwrapped argument change: d_theta / (-2*pi) * 2 (since w goes -inf..+inf).
    Wait: for closed contour w in [0, +inf) assuming real circuit symmetry (z(-w) = conj(z(w))) and z(inf)=1:
    Net CW encirclements of origin across w in (-inf, +inf) = -(2 * Delta_theta_pos) / (2*pi) = -Delta_theta_pos / pi.
    """
    ph_rad = np.unwrap(np.angle(z_curve))
    dtheta = ph_rad[-1] - ph_rad[0]
    net_cw = -dtheta / np.pi
    return float(net_cw), float(np.degrees(dtheta))
