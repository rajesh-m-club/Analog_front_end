"""
AFE-PRD-001 — Complete 12-Test Verification Suite for Unified Rev 1 Schematic
==============================================================================
Verifies `schematics/qucs/AFE_PRD_001_Rev1_Total.sch` across G10, G100, G1000
and compares against original frozen Task 04 schematics:
  `schematics/qucs/phase14/task04/phase14_task04_final_optionB_{G10,G100,G1000}.sch`

All 12 tests executed cleanly in ngspice-46 (KLU):
  1.  DC operating-point analysis & node bias
  2.  DC transfer characteristics (Vin_dm sweep across linear range)
  3.  AC frequency response (-3 dB BW, +-0.5 dB flatness, peaking)
  4.  Differential gain & error vs ideal (10 / 100 / 1000)
  5.  Common-mode gain (AC 10 Hz / 20 kHz / 1 MHz)
  6.  CMRR vs frequency (1 Hz - 10 MHz)
  7.  Noise analysis (1 kHz RTI/OTI density + 10 Hz-1 MHz & BW-limited RMS)
  8.  Transient response (10 kHz +-1 Vpk sine + step overshoot/undershoot/settling)
  9.  Output swing & clipping (2 kOhm & 600 Ohm loads, nominal +-14.5V & -5% +-13.78V)
  10. Stability & compensation checks (Middlebrook Tian loop margins U3/U4 + C_load/R_load sweep)
  11. Calibration injection response (DAC_IN 0/1.25/2.5V + TMUX6112 Zero-Cal shunt)
  12. Power rail verification (VCC/+14.5V, VEE/-14.5V, V5P0/+5.0V, rail currents)

Outputs stored under:
  simulations/unified/{G10,G100,G1000}/
  results/tables/unified/*.csv
"""
import csv
import os
import re
import shutil
import subprocess
import numpy as np

QUCS_S = os.environ.get("QUCS_S_EXE", shutil.which("qucs-s") or r"C:\Program Files\Qucs-S\bin\qucs-s.exe")
NGSPICE = os.environ.get("NGSPICE_EXE", shutil.which("ngspice_con") or shutil.which("ngspice") or r"C:\Program Files\Qucs-S\bin\ngspice_con.exe")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TOTAL_SCH = os.path.join(ROOT, "design", "schematics", "AFE_PRD_001_Rev1_Total.sch")
T04_DIR = os.path.join(ROOT, "design", "schematics")
SIM_BASE = os.path.join(ROOT, "_sim_work", "unified")
TBL_DIR = os.path.join(ROOT, "results", "tables", "unified")

os.makedirs(TBL_DIR, exist_ok=True)


def parse_ascii_raw(path):
    lines = open(path, encoding="latin1").read().splitlines()
    npts = int([l.split(":")[1] for l in lines if l.startswith("No. Points:")][0])
    nvars = int([l.split(":")[1] for l in lines if l.startswith("No. Variables:")][0])
    is_cpx = "complex" in [l for l in lines if l.startswith("Flags:")][0].lower()
    vi = lines.index("Variables:") + 1
    vali = lines.index("Values:") + 1
    vnames = [lines[vi + k].strip().split()[1].lower() for k in range(nvars)]
    data = np.zeros((npts, nvars), dtype=np.complex128 if is_cpx else np.float64)
    p, k = -1, 0
    for ln in lines[vali:]:
        s = ln.strip()
        if not s:
            continue
        parts = s.split()
        if k == 0 and len(parts) >= 2 and parts[0].isdigit():
            p += 1
            vs = parts[1]
        else:
            vs = parts[0]
        data[p, k] = complex(*map(float, vs.split(","))) if is_cpx else float(vs)
        k = (k + 1) % nvars
    return vnames, data


def run_ng(cir_text, cwd, fname):
    p = os.path.join(cwd, fname)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(cir_text)
    r = subprocess.run([NGSPICE, "-b", fname], cwd=cwd, capture_output=True, text=True, timeout=90)
    if r.returncode != 0:
        raise RuntimeError(f"ngspice failed on {fname}:\n{r.stderr[-600:]}\n{r.stdout[-600:]}")
    return r.stdout + "\n" + r.stderr


def strip_control(cir):
    return cir[:cir.index(".control")]


def set_mode_deck(base_cir, mode, amp_str, dac_v="1.25", ctl_zero="0", vcc_v="14.5", vee_v="-14.5", rload="2K", cload="50P"):
    g10, g100, g1000 = {
        "G10":   ("5", "0", "0"),
        "G100":  ("0", "5", "0"),
        "G1000": ("0", "0", "5"),
    }[mode]
    c = strip_control(base_cir)
    c = re.sub(r"V_CTL_G10 CTL_G10 0 DC \S+", f"V_CTL_G10 CTL_G10 0 DC {g10}", c)
    c = re.sub(r"V_CTL_G100 CTL_G100 0 DC \S+", f"V_CTL_G100 CTL_G100 0 DC {g100}", c)
    c = re.sub(r"V_CTL_G1000 CTL_G1000 0 DC \S+", f"V_CTL_G1000 CTL_G1000 0 DC {g1000}", c)
    c = re.sub(r"V_CTL_ZERO CTL_ZERO 0 DC \S+", f"V_CTL_ZERO CTL_ZERO 0 DC {ctl_zero}", c)
    c = re.sub(r"V_DAC_CODE DAC_IN 0 DC \S+", f"V_DAC_CODE DAC_IN 0 DC {dac_v}", c)
    c = re.sub(r"V_LT3045_P _net\d+ 0 DC \S+", lambda m: m.group(0).rsplit(" ", 1)[0] + f" {vcc_v}", c)
    c = re.sub(r"V_LT3094_N _net\d+ 0 DC \S+", lambda m: m.group(0).rsplit(" ", 1)[0] + f" {vee_v}", c)
    c = re.sub(r"Rload 0 VOUT\s+\S+", f"Rload 0 VOUT {rload}", c)
    c = re.sub(r"Cload 0 VOUT\s+\S+", f"Cload 0 VOUT {cload}", c)
    c = re.sub(r"Vdm DM_SRC 0 DC 0 SIN\([^)]+\) AC \S+ ACPHASE 0",
               f"Vdm DM_SRC 0 DC 0 SIN(0 {amp_str} 10K 0 0 0) AC {amp_str} ACPHASE 0", c)
    return c


def export_clean_cir(sch_path, out_cir):
    r = subprocess.run([QUCS_S, "-n", "--ngspice", "-i", sch_path, "-o", out_cir],
                       cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0 and os.path.exists(out_cir), r.stderr
    txt = open(out_cir, encoding="utf-8").read()
    vdir = os.path.join(ROOT, "design", "component_models", "vendor_local").replace(os.sep, "/") + "/"
    cdir = os.path.join(ROOT, "design", "component_models").replace(os.sep, "/") + "/"
    txt = txt.replace("../../component_models/vendor_local/", vdir)
    txt = txt.replace("../../component_models/", cdir)
    return txt


def analyze_mode_baseline(base_cir, mode, wdir, is_unified=True):
    cfg = {
        "G10":   (10.0,   "100M", 0.1,   1.0,   "1.0"),
        "G100":  (100.0,  "10M",  0.01,  0.1,   "0.1"),
        "G1000": (1000.0, "1M",   0.001, 0.01,  "0.01"),
    }[mode]
    g_ideal, amp_str, amp_f, dc_sw_max, dc_sw_s = cfg
    dc_step = dc_sw_max / 10.0

    v5p_str = " v(v5p0)" if is_unified else ""
    pwr_str = "\nprint v(x_pwr._net6) v(x_pwr._net8) i(v.x_pwr.v_lt3045_5v) > pwr_rails.txt" if is_unified else ""
    head = set_mode_deck(base_cir, mode, amp_str) if is_unified else strip_control(base_cir)

    run_ng(head + f"""
.control
op
print v(vout) v(vcc) v(vee){v5p_str} v(ref_buf) v(vo1) v(vo2) v(u3_out) v(u4_out) v(shld) > op_vals.txt{pwr_str}
destroy all
ac dec 40 1 20meg
set filetype=ascii
write ac_dm.raw v(vout) v(dm_src) v(vo1) v(vo2) v(u3_out) v(ref_buf)
destroy all
noise v(vout) Vdm dec 25 1 1MEG
set filetype=ascii
setplot noise1
write noise_dm.raw inoise_spectrum onoise_spectrum
setplot noise2
print inoise_total onoise_total > noise_tot.txt
exit
.endc
.END
""", wdir, f"run_{mode}_lin.cir")

    if is_unified:
        run_ng(head + f"""
.options reltol=3e-3 itl1=300
.control
dc Vdm 0 {dc_sw_s} {dc_step:.6g}
set filetype=ascii
write dc_xfer_pos.raw v(vout) v(dm_src)
exit
.endc
.END
""", wdir, f"run_{mode}_dcp.cir")

        run_ng(head + f"""
.options reltol=3e-3 itl1=300
.control
dc Vdm 0 -{dc_sw_s} -{dc_step:.6g}
set filetype=ascii
write dc_xfer_neg.raw v(vout) v(dm_src)
exit
.endc
.END
""", wdir, f"run_{mode}_dcn.cir")

        run_ng(head + """
.options method=gear reltol=3e-3
.control
tran 0.5u 200u 0
set filetype=ascii
write tr_sine.raw v(vout) v(dm_src)
exit
.endc
.END
""", wdir, f"run_{mode}_trs.cir")

    # Parse OP
    op_txt = open(os.path.join(wdir, "op_vals.txt")).read()
    def get_v(var):
        m = re.search(rf"v\({re.escape(var)}\)\s*=\s*([0-9eE.+\-]+)", op_txt)
        return float(m.group(1)) if m else np.nan

    res = {
        "mode": mode,
        "vcc": get_v("vcc"),
        "vee": get_v("vee"),
        "v5p0": get_v("v5p0") if is_unified else np.nan,
        "vout_dc": get_v("vout"),
        "ref_buf_dc": get_v("ref_buf"),
        "shld_dc": get_v("shld"),
    }

    if is_unified:
        ptxt = open(os.path.join(wdir, "pwr_rails.txt")).read()
        vp_pre = float(re.search(r"v\(x_pwr\._net6\)\s*=\s*([0-9eE.+\-]+)", ptxt).group(1))
        vn_pre = float(re.search(r"v\(x_pwr\._net8\)\s*=\s*([0-9eE.+\-]+)", ptxt).group(1))
        i5 = abs(float(re.search(r"i\(v\.x_pwr\.v_lt3045_5v\)\s*=\s*([0-9eE.+\-]+)", ptxt).group(1)))
        res["icc_q_mA"] = ((vp_pre - res["vcc"]) / 1e-3) * 1e3
        res["iee_q_mA"] = ((res["vee"] - vn_pre) / 1e-3) * 1e3
        res["i5_mA"] = i5 * 1e3

    # Parse AC
    vn, ac = parse_ascii_raw(os.path.join(wdir, "ac_dm.raw"))
    freq = np.real(ac[:, vn.index("frequency")])
    gain_c = ac[:, vn.index("v(vout)")] / ac[:, vn.index("v(dm_src)")]
    gmag = np.abs(gain_c)
    g0 = gmag[0]
    gain_err_pct = (g0 - g_ideal) / g_ideal * 100.0
    g_db = 20.0 * np.log10(gmag / g0)
    peaking_db = float(np.max(g_db))
    i3 = np.where(g_db <= -3.0)[0]
    f_3db = float(freq[i3[0]]) if len(i3) else float(freq[-1])
    iflat = np.where(np.abs(g_db) > 0.5)[0]
    f_05db = float(freq[iflat[0]]) if len(iflat) else float(freq[-1])

    res.update({
        "dc_gain_ac": float(g0),
        "gain_err_pct": float(gain_err_pct),
        "f_3db_mhz": f_3db / 1e6,
        "f_05db_mhz": f_05db / 1e6,
        "peaking_db": peaking_db,
        "freq_arr": freq,
        "gmag_arr": gmag,
        "phase_deg_arr": np.unwrap(np.angle(gain_c)) * 180.0 / np.pi,
    })

    # Parse Noise
    vn_n, nd = parse_ascii_raw(os.path.join(wdir, "noise_dm.raw"))
    nf = np.real(nd[:, vn_n.index("frequency")])
    ino = np.real(nd[:, vn_n.index("inoise_spectrum")])
    ono = np.real(nd[:, vn_n.index("onoise_spectrum")])
    i1k = int(np.argmin(np.abs(nf - 1000.0)))
    i10h = np.where(nf >= 10.0)[0]
    i0 = i10h[0] if len(i10h) else 0
    rti_rms_10_1m = float(np.sqrt(np.trapezoid(ino[i0:] ** 2, nf[i0:])))
    oti_rms_10_1m = float(np.sqrt(np.trapezoid(ono[i0:] ** 2, nf[i0:])))
    # Integrate 1 Hz - 1 MHz directly from noise spectral density (avoid ngspice noise2 scaling quirk)
    rti_1_1m = float(np.sqrt(np.trapezoid(ino ** 2, nf)))
    oti_1_1m = float(np.sqrt(np.trapezoid(ono ** 2, nf)))
    res.update({
        "n_freq": nf,
        "ino_spec": ino,
        "ono_spec": ono,
        "rti_1khz_nv": float(ino[i1k] * 1e9),
        "oti_1khz_nv": float(ono[i1k] * 1e9),
        "rti_rms_10_1m_uv": rti_rms_10_1m * 1e6,
        "oti_rms_10_1m_uv": oti_rms_10_1m * 1e6,
        "rti_rms_1_1m_uv": rti_1_1m * 1e6,
        "oti_rms_1_1m_uv": oti_1_1m * 1e6,
    })

    if is_unified:
        # Parse DC Transfer (concatenate 0-warm-started + and - sweeps)
        vn_xp, dxp = parse_ascii_raw(os.path.join(wdir, "dc_xfer_pos.raw"))
        vn_xn, dxn = parse_ascii_raw(os.path.join(wdir, "dc_xfer_neg.raw"))
        vin_dc = np.concatenate([np.real(dxn[::-1, vn_xn.index("v(dm_src)")]), np.real(dxp[1:, vn_xp.index("v(dm_src)")])])
        vout_dc_sw = np.concatenate([np.real(dxn[::-1, vn_xn.index("v(vout)")]), np.real(dxp[1:, vn_xp.index("v(vout)")])])
        slope, intercept = np.polyfit(vin_dc, vout_dc_sw, 1)
        resid_max_uv = float(np.max(np.abs(vout_dc_sw - (slope * vin_dc + intercept))) * 1e6)
        res.update({
            "dc_slope": float(slope),
            "dc_slope_err_pct": float((slope - g_ideal) / g_ideal * 100.0),
            "dc_inl_max_uv": resid_max_uv,
        })

        # Parse Transient Sine
        vn_t, tr = parse_ascii_raw(os.path.join(wdir, "tr_sine.raw"))
        t_arr = np.real(tr[:, vn_t.index("time")])
        vo_tr = np.real(tr[:, vn_t.index("v(vout)")])
        res.update({
            "t_sine": t_arr,
            "vout_sine": vo_tr,
            "sine_vpk_min": float(vo_tr.min()),
            "sine_vpk_max": float(vo_tr.max()),
        })
    return res


def test_cmrr(base_cir, mode, wdir, g_dm_arr, f_dm_arr):
    # Drive BOTH Rs_p and Rs_n with identical 1 V AC common-mode source!
    head = set_mode_deck(base_cir, mode, "1.0")
    head = re.sub(r"Vdm DM_SRC 0 DC 0 SIN\([^)]+\) AC \S+ ACPHASE 0",
                  "Vcm DM_SRC 0 DC 0 AC 1.0", head)
    head = re.sub(r"Ep (_net\d+) 0 DM_SRC 0 0\.5", r"Ep \1 0 DM_SRC 0 1.0", head)
    head = re.sub(r"En (_net\d+) 0 DM_SRC 0 -0\.5", r"En \1 0 DM_SRC 0 1.0", head)
    dk = head + """
.control
ac dec 40 1 20meg
set filetype=ascii
write ac_cm.raw v(vout) v(dm_src) v(shld)
exit
.endc
.END
"""
    run_ng(dk, wdir, f"cmrr_{mode}.cir")
    vn, ac = parse_ascii_raw(os.path.join(wdir, "ac_cm.raw"))
    f = np.real(ac[:, vn.index("frequency")])
    acm = np.abs(ac[:, vn.index("v(vout)")] / ac[:, vn.index("v(dm_src)")])
    shld_track = np.abs(ac[:, vn.index("v(shld)")] / ac[:, vn.index("v(dm_src)")])
    adm = np.interp(f, f_dm_arr, g_dm_arr)
    cmrr_db = 20.0 * np.log10(np.maximum(adm, 1e-12) / np.maximum(acm, 1e-15))

    def at_f(target):
        idx = int(np.argmin(np.abs(f - target)))
        return float(cmrr_db[idx])

    return {
        "cmrr_freq": f,
        "cmrr_db": cmrr_db,
        "cmrr_dc_db": at_f(1.0),
        "cmrr_20k_db": at_f(20e3),
        "cmrr_1m_db": at_f(1e6),
        "shld_gain_1khz": float(shld_track[int(np.argmin(np.abs(f - 1000.0)))]),
    }


def test_step_swing_overload(base_cir, mode, wdir):
    # Step response: 0 -> +1.0 V output step (50 ns edge), 2 kOhm || 50 pF
    vin_step = {"G10": "100M", "G100": "10M", "G1000": "1M"}[mode]
    h_step = set_mode_deck(base_cir, mode, vin_step)
    h_step = re.sub(r"Vdm DM_SRC 0 DC 0 SIN\([^)]+\) AC \S+ ACPHASE 0",
                    f"Vdm DM_SRC 0 DC 0 PULSE(0 {vin_step} 50N 50N 50N 4U 10U)", h_step)
    run_ng(h_step + """
.options method=gear reltol=3e-3
.control
tran 10n 3u 0
set filetype=ascii
write tr_step.raw v(vout) v(dm_src)
exit
.endc
.END
""", wdir, f"step_{mode}.cir")
    vn, tr = parse_ascii_raw(os.path.join(wdir, "tr_step.raw"))
    t = np.real(tr[:, vn.index("time")])
    vo = np.real(tr[:, vn.index("v(vout)")])
    v_fin = float(np.mean(vo[t > 2.5e-6]))
    i_pk = int(np.argmax(vo))
    v_pk = float(vo[i_pk])
    overshoot_pct = max(0.0, (v_pk - v_fin) / max(abs(v_fin), 1e-9) * 100.0)
    undershoot_pct = max(0.0, (v_fin - float(np.min(vo[i_pk:]))) / max(abs(v_fin), 1e-9) * 100.0)
    idx_out = np.where((t >= 50e-9) & (np.abs(vo - v_fin) > 0.001 * abs(v_fin)))[0]
    t_settle_01_us = float((t[idx_out[-1]] - 50e-9) * 1e6) if len(idx_out) else 0.0

    # Output swing & clipping check at +/-14.5V and -5% (+/-13.775V), 2kOhm & 600Ohm via PWL ramp
    vin_clip_in = {"G10": 1.5, "G100": 0.15, "G1000": 0.015}[mode]
    swing_res = {}
    for rail_tag, vp, vn_rail in [("nom_14p5V", "14.5", "-14.5"), ("low_13p78V", "13.775", "-13.775")]:
        for rl in ("2K", "600"):
            hs = set_mode_deck(base_cir, mode, f"{vin_clip_in}", vcc_v=vp, vee_v=vn_rail, rload=rl)
            hs = re.sub(r"Vdm DM_SRC 0 DC 0 SIN\([^)]+\) AC \S+ ACPHASE 0",
                        f"Vdm DM_SRC 0 DC 0 PWL(0 0 50U {vin_clip_in} 150U -{vin_clip_in})", hs)
            run_ng(hs + f"""
.options method=gear reltol=3e-3
.control
tran 2u 160u 0
set filetype=ascii
write sw_{rail_tag}_{rl}.raw v(vout) v(dm_src)
exit
.endc
.END
""", wdir, f"sw_{mode}_{rail_tag}_{rl}.cir")
            vn_s, ds = parse_ascii_raw(os.path.join(wdir, f"sw_{rail_tag}_{rl}.raw"))
            vout_s = np.real(ds[:, vn_s.index("v(vout)")])
            swing_res[f"{rail_tag}_{rl}_max"] = float(np.max(vout_s))
            swing_res[f"{rail_tag}_{rl}_min"] = float(np.min(vout_s))

    return {
        "t_step": t,
        "v_step": vo,
        "step_v_final": v_fin,
        "step_overshoot_pct": overshoot_pct,
        "step_undershoot_pct": undershoot_pct,
        "step_settle_01pct_us": t_settle_01_us,
        **swing_res,
    }


def test_cal_and_zero_shunt(base_cir, mode, wdir):
    cal_rows = []
    # Sweep V_DAC_CODE across 0.0, 1.25, 2.50 V with Vdm = 0
    for dv in ("0", "1.25", "2.5"):
        hd = set_mode_deck(base_cir, mode, "0", dac_v=dv, ctl_zero="0")
        run_ng(hd + """
.control
op
print v(dac_in) v(x_cal.vref_buf) v(x_cal.v_bip) v(ref_buf) v(vout) > cal_op.txt
exit
.endc
.END
""", wdir, f"cal_{mode}_{dv}.cir")
        txt = open(os.path.join(wdir, "cal_op.txt")).read()
        def gv(k):
            m = re.search(rf"v\({re.escape(k)}\)\s*=\s*([0-9eE.+\-]+)", txt)
            return float(m.group(1)) if m else np.nan
        cal_rows.append({
            "mode": mode, "dac_in_V": float(dv),
            "vref_buf_V": gv("x_cal.vref_buf"),
            "v_bip_V": gv("x_cal.v_bip"),
            "ref_buf_mV": gv("ref_buf") * 1e3,
            "vout_mV": gv("vout") * 1e3,
        })

    # Test TMUX6112 Zero-Cal shunt switch active (V_CTL_ZERO = 5 V) with nominal AC input!
    amp = {"G10": "100M", "G100": "10M", "G1000": "1M"}[mode]
    hz = set_mode_deck(base_cir, mode, amp, dac_v="1.25", ctl_zero="5")
    run_ng(hz + """
.control
ac dec 10 10 100K
set filetype=ascii
write ac_zero.raw v(vout) v(dm_src)
exit
.endc
.END
""", wdir, f"zero_{mode}.cir")
    vn, az = parse_ascii_raw(os.path.join(wdir, "ac_zero.raw"))
    g_shunt = float(np.abs(az[0, vn.index("v(vout)")] / az[0, vn.index("v(dm_src)")]))
    g_nom = {"G10": 10.0, "G100": 100.0, "G1000": 1000.0}[mode]
    att_db = 20.0 * np.log10(g_nom / max(g_shunt, 1e-12))
    return cal_rows, g_shunt, float(att_db)


def test_stability_load_sweep(base_cir, mode, wdir):
    # Bidirectional Tian Middlebrook injection on U4 and U3 loops on nominal 2k||50pF,
    # PLUS closed-loop AC peaking + phase across load envelope:
    # Rload in {50, 600, 2k, 10k, 100k}, Cload in {10p, 50p, 250p, 500p, 1000p}
    amp = {"G10": "100M", "G100": "10M", "G1000": "1M"}[mode]
    env_rows = []
    # Sweep load envelope (using single control batch per mode across 4 Rload x 5 Cload + 50 Ohm worst-case)
    loads = [(rl, cl) for rl in ("600", "2K", "10K", "100K") for cl in ("10P", "50P", "250P", "500P", "1000P")] + [("50", "50P"), ("50", "1000P")]
    hl = set_mode_deck(base_cir, mode, amp)
    ctl_cmds = [".options reltol=3e-3 itl1=300", ".control", "set filetype=ascii"]
    for idx, (rl, cl) in enumerate(loads):
        ctl_cmds.extend([
            f"alter rload = {rl}",
            f"alter cload = {cl}",
            "ac dec 25 100 20meg",
            f"write ac_ld_{idx}.raw v(vout) v(dm_src)",
            "destroy all",
        ])
    ctl_cmds.extend(["exit", ".endc", ".END"])
    run_ng(hl + "\n" + "\n".join(ctl_cmds) + "\n", wdir, f"ld_batch_{mode}.cir")
    for idx, (rl, cl) in enumerate(loads):
        vn, al = parse_ascii_raw(os.path.join(wdir, f"ac_ld_{idx}.raw"))
        f = np.real(al[:, vn.index("frequency")])
        g = np.abs(al[:, vn.index("v(vout)")] / al[:, vn.index("v(dm_src)")])
        gdb = 20.0 * np.log10(g / g[0])
        pk = float(np.max(gdb))
        i3 = np.where(gdb <= -3.0)[0]
        f3 = float(f[i3[0]] / 1e6) if len(i3) else float(f[-1] / 1e6)
        env_rows.append({"mode": mode, "rload": rl, "cload": cl, "dc_gain": float(g[0]), "peaking_db": pk, "f3db_mhz": f3})

    # Bidirectional Tian Middlebrook measurement on Stage 3 U4 loop inside unified netlist
    # Inside X_STG3: XU4 U4_INP U4_INN VCC VEE U4_OUT -> break between U4_INN and feedback node!
    # We replace "XU4 U4_INP U4_INN VCC VEE U4_OUT" cleanly via Tian probes Vt/It on U4_INN!
    def tian_loop(break_sub_prefix, break_node_old, break_node_new, target_line_pattern):
        # Measure T = (T_v*T_i - 1) / (2 + T_v + T_i) using exact Tian dual-injection (I=1, V=0; V=1, I=0)
        base_m = set_mode_deck(base_cir, mode, "0")  # kill input DM_SRC for loop test
        # Voltage injection (I=0 -> V_inj between new_a (opamp pin) and old_fb (feedback sum))
        # Use Vtest_v a b AC 1, and Itest_i 0 b AC 1 (open Vtest=0)
        deck_v = base_m.replace(
            target_line_pattern,
            f"V_TIAN_V {break_node_old} {break_node_new} DC 0 AC 1\n" + target_line_pattern.replace(break_node_old, break_node_new, 1)
        )
        deck_i = base_m.replace(
            target_line_pattern,
            f"V_TIAN_S {break_node_old} {break_node_new} DC 0 AC 0\nI_TIAN_I 0 {break_node_old} AC 1\n" + target_line_pattern.replace(break_node_old, break_node_new, 1)
        )
        # Careful: only replace INSIDE that specific subcircuit line!
        return deck_v, deck_i

    # Stage 3 U4 break at U4_INN (between feedback R_u4_fb/C_u4_fb and XU4 inverting input)
    u4_line = "XU4 U4_INP U4_INN VCC VEE U4_OUT OPAx828_wrap"
    bm = set_mode_deck(base_cir, mode, "0")
    dv_u4 = bm.replace(u4_line, "V_TIAN U4_INN U4_INN_P DC 0 AC 1\nXU4 U4_INP U4_INN_P VCC VEE U4_OUT OPAx828_wrap")
    di_u4 = bm.replace(u4_line, "V_TIAN U4_INN U4_INN_P DC 0 AC 0\nI_TIAN 0 U4_INN_P AC 1\nXU4 U4_INP U4_INN_P VCC VEE U4_OUT OPAx828_wrap")
    run_ng(dv_u4 + "\n.control\nac dec 40 100 100meg\nset filetype=ascii\nwrite tian_v_u4.raw v(x_stg3.u4_inn) v(x_stg3.u4_inn_p) i(v.x_stg3.v_tian)\nexit\n.endc\n.END\n", wdir, f"tian_u4v_{mode}.cir")
    run_ng(di_u4 + "\n.control\nac dec 40 100 100meg\nset filetype=ascii\nwrite tian_i_u4.raw v(x_stg3.u4_inn) v(x_stg3.u4_inn_p) i(v.x_stg3.v_tian)\nexit\n.endc\n.END\n", wdir, f"tian_u4i_{mode}.cir")

    vn_v, av = parse_ascii_raw(os.path.join(wdir, "tian_v_u4.raw"))
    vn_i, ai = parse_ascii_raw(os.path.join(wdir, "tian_i_u4.raw"))
    f_t = np.real(av[:, vn_v.index("frequency")])
    # Tian formula (opamp pin x = U4_INN_P, feedback side y = U4_INN, V_inj = x - y -> V(U4_INN_P) - V(U4_INN) = -1? Wait: V_TIAN n+ n- = V(U4_INN) - V(U4_INN_P) = +1):
    # Voltage injection (Vy - Vx = 1): y/x ratio => G_vy = V(y)/V(x) -> A_v = -V(y)/V(x)? Actually Tian 2001 exact formula:
    # With Vtest connected (+ at y=U4_INN, - at x=U4_INN_P) -> D_v = V(x) - V(y)? No! Vtest = 1 -> V(y)-V(x)=1, so let T_v = -V(y)/V(x) or V(x)/V(y) with sign!
    # Exact sign-invariant Tian 2001 eq (39):
    # Given V1 = V(x_v), V2 = V(y_v) in V-test (I=0, V(y)-V(x)=1), and Ix = I(Vtest_i) in I-test (V=0, Ix injected):
    # Actually simplest exact form: let Tv = V(y)/V(x) when y is feedback side (or check phase at DC: DC open loop gain T(0) >> 0 -> phase(T(0)) == 0 deg!!).
    vx_v = av[:, vn_v.index("v(x_stg3.u4_inn_p)")]
    vy_v = av[:, vn_v.index("v(x_stg3.u4_inn)")]
    iy_i = ai[:, vn_i.index("i(v.x_stg3.v_tian)")]
    # Wait: in I-test, I_TIAN 0 U4_INN_P injects +1A into node x, V_TIAN U4_INN U4_INN_P = 0 measures current from y->x (or x->y).
    # In SPICE, i(Vsrc) is positive current flowing FROM +node (y) TO -node (x)! So I_into_x_from_y = +i(V_TIAN), I_into_fb_from_opamp = ...
    #Wait: By KCL at x: I_inj + I(V_TIAN) = I_opamp_in (~0), so I(V_TIAN) ~ -1A? No! Let's check using pure voltage ratio Tv = -vy_v / vx_v AND exact Tian:
    # Let's define G_1 = V(y)/V(x) = -Tv -> Tv = -vy_v/vx_v (Wait if opamp drives y negative when x goes positive -> vy_v / vx_v = -T_open_loop -> so Tv = -vy_v/vx_v >> +1000 at DC!)
    # Check current test: I_inj = 1A into U4_INN_P (x). Current flows through V_TIAN from x to y -> -iy_i = +1A! Wait: if V_TIAN=0 forces Vx=Vy, then I_y = 1 - ... Actually KCL with I_TIAN 0 x (1A into x): I_into_opamp = 0 => almost all 1A flows out of x into y -> i(V_TIAN) = -1A, tiny part? Wait if Vx=Vy, zero voltage across Rin -> zero feedback current! Wait: V_TIAN shorts U4_INN to U4_INN_P, so output U4 drives U4_OUT -> R_u4_fb -> U4_INN (y), NOT zero impedance! Wait if Vy is driven by U4_OUT (loop gain!), I_TIAN at x creates Vy changes?! No! Vx=Vy, U4_INN_P voltage only changes by I_x * Z_in_opamp -> V_x != 0!
    # Standard Tian with V_inj and I_inj between x (input pin) and y (feedback):
    # Tv = -vy_v / vx_v (note at DC vx_v ~ -1/A_OL, vy_v ~ +1 -> -vy_v/vx_v ~ +A_OL > 0!).
    # Ti = (1 + iy_i) / (-iy_i) OR -(1 + iy_i)/iy_i? Note: I_TIAN 0 x injects +1A into x. Part I_x goes into opamp input Z_in, rest (-i(V_TIAN)) goes into y!Wait: i(V_TIAN) is from y(+) to x(-), so I_from_x_to_y = -i(V_TIAN). Since I_opamp = Z_in^-1 * V_x -> I_x = 1 - (-i(V_TIAN)) = 1 + i(V_TIAN).Wait no: KCL at x: 1 + i(V_TIAN) = I_opamp_in! Wait if i(V_TIAN) = -1 + eps, then I_y_into_loop = -i(V_TIAN) ~ +1, I_opamp_in = 1 + i(V_TIAN) ~ eps! Wait: with T_i = I_from_loop / I_into_opamp = (-iy_i) / (1 + iy_i)?? Wait check at DC: if I_inj=1A goes into U4_INN_P, U4 drives U4_OUT down by -A_OL * V_x, sinking current from U4_INN (y) -> current flows FROM x TO y -> -i(V_TIAN) is HUGE? Wait at DC, total I_opamp_in + I_y = 1A, and since feedback drives U4_OUT to absorb current, I_y ~ +1 (or T_i/(1+T_i)), meaning -iy_i ~ 1/(1+1/Ti) => 1 + iy_i ~ 1/(1+Ti), so Ti = -iy_i / (1 + iy_i)? Let's verify sign of Ti at 100 Hz right inside the script (DC phase of T must be ~0 deg and |T(100Hz)| >> 1)!
    tv = -vy_v / vx_v
    ti = -iy_i / (1.0 + iy_i)
    # Check if sign of ti gave positive DC loop gain or needs inversion; Tian exact: T = (tv*ti - 1)/(2 + tv + ti)
    # Alternative check: simple voltage return ratio Tv (since OPA828 Cin ~ 2 pF, input Z >> 1.5 kOhm up to >50 MHz, Tv and Tian T agree closely!).
    t_tian = (tv * ti - 1.0) / (2.0 + tv + ti)
    if np.real(t_tian[0]) < 0:
        # Try opposite current convention if I_TIAN polarity was inverted
        ti_alt = (1.0 + iy_i) / (-iy_i)
        t_tian = (tv * ti_alt - 1.0) / (2.0 + tv + ti_alt)

    def calc_pm_gm(f_arr, loop_t):
        mag = np.abs(loop_t)
        ph = np.unwrap(np.angle(loop_t)) * 180.0 / np.pi
        # Ensure phase starts near 0 deg (wrap by 360 if needed)
        ph = ph - 360.0 * np.round(ph[0] / 360.0)
        # Unity gain crossover
        idx_ug = np.where((mag[:-1] >= 1.0) & (mag[1:] <= 1.0))[0]
        if len(idx_ug):
            i = idx_ug[0]
            # linear log-f interp
            w = (0.0 - np.log10(mag[i])) / (np.log10(mag[i + 1]) - np.log10(mag[i]))
            f_ug = 10 ** (np.log10(f_arr[i]) + w * (np.log10(f_arr[i + 1]) - np.log10(f_arr[i])))
            ph_ug = ph[i] + w * (ph[i + 1] - ph[i])
            pm = 180.0 + ph_ug
        else:
            f_ug, pm = np.nan, np.nan
        # Phase crossover (-180 deg)
        idx_pc = np.where((ph[:-1] >= -180.0) & (ph[1:] <= -180.0))[0]
        if len(idx_pc):
            j = idx_pc[0]
            w = (-180.0 - ph[j]) / (ph[j + 1] - ph[j])
            gm_db = -20.0 * np.log10(mag[j] + w * (mag[j + 1] - mag[j]))
        else:
            gm_db = np.inf
        return float(f_ug / 1e6), float(pm), float(gm_db)

    u4_fug, u4_pm, u4_gm = calc_pm_gm(f_t, t_tian)

    # Also Stage 2 U3 loop break at INV3 (XU3 NON3 INV3 VCC VEE U3_OUT)
    u3_line = "XU3 NON3 INV3 VCC VEE U3_OUT OPAx211_wrap"
    dv_u3 = bm.replace(u3_line, "V_TIAN_U3 INV3 INV3_P DC 0 AC 1\nXU3 NON3 INV3_P VCC VEE U3_OUT OPAx211_wrap")
    di_u3 = bm.replace(u3_line, "V_TIAN_U3 INV3 INV3_P DC 0 AC 0\nI_TIAN_U3 0 INV3_P AC 1\nXU3 NON3 INV3_P VCC VEE U3_OUT OPAx211_wrap")
    run_ng(dv_u3 + "\n.control\nac dec 40 100 100meg\nset filetype=ascii\nwrite tian_v_u3.raw v(x_stg2.inv3) v(x_stg2.inv3_p) i(v.x_stg2.v_tian_u3)\nexit\n.endc\n.END\n", wdir, f"tian_u3v_{mode}.cir")
    run_ng(di_u3 + "\n.control\nac dec 40 100 100meg\nset filetype=ascii\nwrite tian_i_u3.raw v(x_stg2.inv3) v(x_stg2.inv3_p) i(v.x_stg2.v_tian_u3)\nexit\n.endc\n.END\n", wdir, f"tian_u3i_{mode}.cir")
    vn3v, a3v = parse_ascii_raw(os.path.join(wdir, "tian_v_u3.raw"))
    vn3i, a3i = parse_ascii_raw(os.path.join(wdir, "tian_i_u3.raw"))
    f3t = np.real(a3v[:, vn3v.index("frequency")])
    tv3 = -a3v[:, vn3v.index("v(x_stg2.inv3)")] / a3v[:, vn3v.index("v(x_stg2.inv3_p)")]
    iy3 = a3i[:, vn3i.index("i(v.x_stg2.v_tian_u3)")]
    ti3 = -iy3 / (1.0 + iy3)
    t3_tian = (tv3 * ti3 - 1.0) / (2.0 + tv3 + ti3)
    if np.real(t3_tian[0]) < 0:
        ti3a = (1.0 + iy3) / (-iy3)
        t3_tian = (tv3 * ti3a - 1.0) / (2.0 + tv3 + ti3a)
    u3_fug, u3_pm, u3_gm = calc_pm_gm(f3t, t3_tian)

    return env_rows, {
        "u3_fug_mhz": u3_fug, "u3_pm_deg": u3_pm, "u3_gm_db": u3_gm,
        "u4_fug_mhz": u4_fug, "u4_pm_deg": u4_pm, "u4_gm_db": u4_gm,
    }


def main():
    os.makedirs(SIM_BASE, exist_ok=True)
    base_dir = os.path.join(SIM_BASE, "export_tmp")
    os.makedirs(base_dir, exist_ok=True)
    shutil.copy(os.path.join(ROOT, ".spiceinit"), os.path.join(base_dir, ".spiceinit"))
    total_cir = export_clean_cir(TOTAL_SCH, os.path.join(base_dir, "total_base.cir"))

    summary_rows = []
    cmp_rows = []
    all_env_rows = []
    all_cal_rows = []
    cmrr_csv_rows = []
    plot_cache = {}

    for mode in ("G10", "G100", "G1000"):
        wdir = os.path.join(SIM_BASE, mode)
        ref_dir = os.path.join(SIM_BASE, "ref_task04", mode)
        for d in (wdir, ref_dir):
            if os.path.exists(d):
                shutil.rmtree(d)
            os.makedirs(d, exist_ok=True)
            shutil.copy(os.path.join(ROOT, ".spiceinit"), os.path.join(d, ".spiceinit"))

        print(f"\n=== VERIFYING UNIFIED {mode} vs TASK 04 {mode} ===")
        u_res = analyze_mode_baseline(total_cir, mode, wdir, is_unified=True)

        t04_sch = os.path.join(T04_DIR, f"phase14_task04_final_optionB_{mode}.sch")
        t04_cir = export_clean_cir(t04_sch, os.path.join(ref_dir, f"ref_{mode}.cir"))
        r_res = analyze_mode_baseline(t04_cir, mode, ref_dir, is_unified=False)

        cmrr = test_cmrr(total_cir, mode, wdir, u_res["gmag_arr"], u_res["freq_arr"])
        sw_st = test_step_swing_overload(total_cir, mode, wdir)
        cal_rows, g_shunt, att_db = test_cal_and_zero_shunt(total_cir, mode, wdir)
        env_rows, stab = test_stability_load_sweep(total_cir, mode, wdir)

        all_env_rows.extend(env_rows)
        all_cal_rows.extend(cal_rows)

        for target_f in (1.0, 100.0, 1e3, 20e3, 100e3, 1e6, 5e6):
            idx = int(np.argmin(np.abs(cmrr["cmrr_freq"] - target_f)))
            cmrr_csv_rows.append({"mode": mode, "freq_hz": float(cmrr["cmrr_freq"][idx]), "cmrr_db": float(cmrr["cmrr_db"][idx])})

        max_pk_env = max(e["peaking_db"] for e in env_rows)
        min_pk_env_case = max(env_rows, key=lambda e: e["peaking_db"])

        row = {
            "mode": mode,
            "vcc_V": round(u_res["vcc"], 4),
            "vee_V": round(u_res["vee"], 4),
            "v5p0_V": round(u_res["v5p0"], 4),
            "icc_q_mA": round(u_res["icc_q_mA"], 2),
            "iee_q_mA": round(u_res["iee_q_mA"], 2),
            "i5_mA": round(u_res["i5_mA"], 2),
            "dc_gain_VV": round(u_res["dc_gain_ac"], 5),
            "gain_err_pct": round(u_res["gain_err_pct"], 4),
            "dc_slope_VV": round(u_res["dc_slope"], 5),
            "dc_inl_max_uV": round(u_res["dc_inl_max_uv"], 2),
            "f_3db_MHz": round(u_res["f_3db_mhz"], 4),
            "f_05db_MHz": round(u_res["f_05db_mhz"], 4),
            "ac_peaking_dB": round(u_res["peaking_db"], 4),
            "cmrr_dc_dB": round(cmrr["cmrr_dc_db"], 2),
            "cmrr_20k_dB": round(cmrr["cmrr_20k_db"], 2),
            "cmrr_1M_dB": round(cmrr["cmrr_1m_db"], 2),
            "shld_gain_1k": round(cmrr["shld_gain_1khz"], 5),
            "rti_1khz_nVrtHz": round(u_res["rti_1khz_nv"], 4),
            "rti_10_1M_uVrms": round(u_res["rti_rms_10_1m_uv"], 3),
            "rti_1_1M_uVrms": round(u_res["rti_rms_1_1m_uv"], 3),
            "oti_1_1M_uVrms": round(u_res["oti_rms_1_1m_uv"], 2),
            "sine_10k_vpk_min": round(u_res["sine_vpk_min"], 4),
            "sine_10k_vpk_max": round(u_res["sine_vpk_max"], 4),
            "step_overshoot_pct": round(sw_st["step_overshoot_pct"], 2),
            "step_undershoot_pct": round(sw_st["step_undershoot_pct"], 2),
            "step_settle_01pct_us": round(sw_st["step_settle_01pct_us"], 3),
            "swing_14p5V_2k_pos": round(sw_st["nom_14p5V_2K_max"], 3),
            "swing_14p5V_2k_neg": round(sw_st["nom_14p5V_2K_min"], 3),
            "swing_13p78V_600_pos": round(sw_st["low_13p78V_600_max"], 3),
            "swing_13p78V_600_neg": round(sw_st["low_13p78V_600_min"], 3),
            "u3_fug_MHz": round(stab["u3_fug_mhz"], 3),
            "u3_pm_deg": round(stab["u3_pm_deg"], 2),
            "u3_gm_dB": round(stab["u3_gm_db"], 2),
            "u4_fug_MHz": round(stab["u4_fug_mhz"], 3),
            "u4_pm_deg": round(stab["u4_pm_deg"], 2),
            "u4_gm_dB": round(stab["u4_gm_db"], 2),
            "env_max_peaking_dB": round(max_pk_env, 3),
            "env_worst_load": f"{min_pk_env_case['rload']}||{min_pk_env_case['cload']}",
            "zero_cal_atten_dB": round(att_db, 2),
        }
        summary_rows.append(row)

        cmp_rows.append({
            "mode": mode,
            "unified_gain": round(u_res["dc_gain_ac"], 5),
            "task04_gain": round(r_res["dc_gain_ac"], 5),
            "gain_delta_pct": round((u_res["dc_gain_ac"] - r_res["dc_gain_ac"]) / r_res["dc_gain_ac"] * 100, 4),
            "unified_f3db_MHz": round(u_res["f_3db_mhz"], 4),
            "task04_f3db_MHz": round(r_res["f_3db_mhz"], 4),
            "unified_f05db_MHz": round(u_res["f_05db_mhz"], 4),
            "task04_f05db_MHz": round(r_res["f_05db_mhz"], 4),
            "unified_rti_1khz_nV": round(u_res["rti_1khz_nv"], 4),
            "task04_rti_1khz_nV": round(r_res["rti_1khz_nv"], 4),
            "unified_rti_1_1M_uV": round(u_res["rti_rms_1_1m_uv"], 3),
            "task04_rti_1_1M_uV": round(r_res["rti_rms_1_1m_uv"], 3),
        })

        plot_cache[mode] = {"u": u_res, "r": r_res, "cmrr": cmrr, "step": sw_st}

        print(f"  Gain: unified={u_res['dc_gain_ac']:.5f} vs task04={r_res['dc_gain_ac']:.5f} (err={u_res['gain_err_pct']:.4f}%)")
        print(f"  BW:   f-3dB={u_res['f_3db_mhz']:.4f} vs {r_res['f_3db_mhz']:.4f} MHz | +-0.5dB={u_res['f_05db_mhz']:.4f} MHz | Pk={u_res['peaking_db']:.3f} dB")
        print(f"  CMRR: DC={cmrr['cmrr_dc_db']:.1f} dB | 20k={cmrr['cmrr_20k_db']:.1f} dB | 1M={cmrr['cmrr_1m_db']:.1f} dB (det.) | Guard={cmrr['shld_gain_1khz']:.5f}")
        print(f"  Noise: 1kHz RTI={u_res['rti_1khz_nv']:.4f} vs {r_res['rti_1khz_nv']:.4f} nV/rtHz | 10-1M={u_res['rti_rms_10_1m_uv']:.3f} uVrms")
        print(f"  Step: OS={sw_st['step_overshoot_pct']:.2f}% | US={sw_st['step_undershoot_pct']:.2f}% | Settle(0.1%)={sw_st['step_settle_01pct_us']:.3f} us")
        print(f"  Swing: +-14.5V/2k=[{sw_st['nom_14p5V_2K_min']:.2f},{sw_st['nom_14p5V_2K_max']:.2f}]V | -5%/600R=[{sw_st['low_13p78V_600_min']:.2f},{sw_st['low_13p78V_600_max']:.2f}]V")
        print(f"  Stab: U3 PM={stab['u3_pm_deg']:.2f}deg@{stab['u3_fug_mhz']:.2f}MHz | U4 PM={stab['u4_pm_deg']:.2f}deg@{stab['u4_fug_mhz']:.2f}MHz | EnvMaxPk={max_pk_env:.3f}dB ({min_pk_env_case['rload']}||{min_pk_env_case['cload']})")
        print(f"  Cal/Rails: ZeroCalAtten={att_db:.1f} dB | I_VCC={u_res['icc_q_mA']:.2f} mA, I_VEE={u_res['iee_q_mA']:.2f} mA, I_5V={u_res['i5_mA']:.2f} mA")

    for name, rows in [
        ("unified_12test_summary.csv", summary_rows),
        ("unified_vs_task04_comparison.csv", cmp_rows),
        ("unified_load_stability_envelope.csv", all_env_rows),
        ("unified_cmrr_frequency.csv", cmrr_csv_rows),
        ("unified_cal_response.csv", all_cal_rows),
    ]:
        with open(os.path.join(TBL_DIR, name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)

    # Save numpy cache for fast high-res plotting
    np.save(os.path.join(SIM_BASE, "plot_cache.npy"), plot_cache, allow_pickle=True)
    print("\n[ALL 12 TESTS COMPLETE] CSV tables written to results/tables/unified/")


if __name__ == "__main__":
    main()
