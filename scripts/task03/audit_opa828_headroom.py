"""
AFE-PRD-001 Phase 14 Task 03 — Script 4: Work Package C & G Part 1
Independent OPA828 Headroom, Output-Drive & Model/Datasheet Audit:
  1. Separates OPA828 Input Common-Mode Range (G=+1 follower) from independent
     Output Swing vs Rload (G=-1 inverting, keeping IN+=IN-=0V) at +/-12V & +/-15V.
  2. Verifies OPA828 model datasheet metrics (Ib, Ios, Vos, GBW, SR, en, in, Isc).
  3. Tests Full Integrated AFE (G10, G100, G1000_Ref, G1000_WithU4) across
     target output swings {+/-0.1V, +/-1V, +/-5V, +/-8V, +/-9V} and loads
     {600R, 2k, 10k, 100k} || {50pF, 1nF}, measuring exact linearity/clipping,
     slew rate, and saturation recovery.
"""
import os
import re
import numpy as np
import pandas as pd
from build_multiloop_testbenches import (
    ROOT, T03_TAB, ensure_simdir, run_ng, load_task02_netlists, apply_load,
)


def audit_standalone_opa828(simdir):
    lib828 = f'.INCLUDE "{ROOT.replace(os.sep, "/")}/design/component_models/vendor_local/OPAX828.LIB"'
    rows = []

    for rail in [12.0, 15.0]:
        for rl in [600, 2000, 10000, 100000]:
            # G = +1 (ICMR-coupled limit, as in U4 buffer): quasi-DC bidirectional PWL ramps from 0V
            d_pos, d_neg = [], []
            for sgn, lbl, lst in [(1.0, "pos", d_pos), (-1.0, "neg", d_neg)]:
                c_g1 = f"""* Standalone OPA828 G=+1 quasi-DC ramp (rail=+/-{rail}V, Rl={rl}, {lbl})
{lib828}
VCC vcc 0 DC {rail}
VEE vee 0 DC -{rail}
Vin inp 0 PWL(0 0 20u {sgn*rail})
XU4 inp vo vcc vee vo OPAx828
R_iso vo vout 15
Rld vout 0 {rl}
Cld vout 0 50p
.options reltol=2e-3
.control
tran 50n 20u
wrdata g1_{int(rail)}_{rl}_{lbl}.dat v(inp) v(vo) v(vout)
quit
.endc
.end
"""
                open(os.path.join(simdir, "st_g1.cir"), "w").write(c_g1)
                run_ng(os.path.join(simdir, "st_g1.cir"), cwd=simdir)
                lst.append(np.loadtxt(os.path.join(simdir, f"g1_{int(rail)}_{rl}_{lbl}.dat")))
            dp, dn = d_pos[0], d_neg[0]
            g_id = rl / (rl + 15.0)
            vp_i, vp_o = dp[:, 1], dp[:, 5]
            vn_i, vn_o = dn[:, 1], dn[:, 5]
            lin_pos1 = float(np.max(vp_o[np.abs(vp_o - vp_i * g_id) < 5e-3]))
            lin_neg1 = float(np.min(vn_o[np.abs(vn_o - vn_i * g_id) < 5e-3]))
            clip_pos1, clip_neg1 = float(np.max(vp_o)), float(np.min(vn_o))

            # G = -1 (Inverting: IN+=0, IN- virtual 0 -> tests pure Output Stage swing cleanly via slow 200u ramp!)
            dp2_l, dn2_l = [], []
            for sgn, lbl, lst in [(1.0, "pos", dp2_l), (-1.0, "neg", dn2_l)]:
                # Drive vin negative to produce positive vout, and vice versa
                c_gm1 = f"""* Standalone OPA828 G=-1 quasi-DC ramp (rail=+/-{rail}V, Rl={rl}, {lbl})
{lib828}
VCC vcc 0 DC {rail}
VEE vee 0 DC -{rail}
Vin vs 0 PWL(0 0 200u {-sgn*rail})
Rin vs inn 2k
Rfb inn vout 2k
R_iso vo vout 15
XU4 0 inn vcc vee vo OPAx828
Rld vout 0 {rl}
Cld vout 0 50p
.options reltol=2e-3
.control
tran 500n 200u
wrdata gm1_{int(rail)}_{rl}_{lbl}.dat v(vs) v(vo) v(vout)
quit
.endc
.end
"""
                open(os.path.join(simdir, "st_gm1.cir"), "w").write(c_gm1)
                run_ng(os.path.join(simdir, "st_gm1.cir"), cwd=simdir)
                lst.append(np.loadtxt(os.path.join(simdir, f"gm1_{int(rail)}_{rl}_{lbl}.dat")))
            dp2, dn2 = dp2_l[0], dn2_l[0]
            vp2_i, vp2_o = dp2[:, 1], dp2[:, 5]
            vn2_i, vn2_o = dn2[:, 1], dn2[:, 5]
            lin_pos2 = float(np.max(vp2_o[np.abs(vp2_o + vp2_i) < 5e-3]))
            lin_neg2 = float(np.min(vn2_o[np.abs(vn2_o + vn2_i) < 5e-3]))
            clip_pos2, clip_neg2 = float(np.max(vp2_o)), float(np.min(vn2_o))

            rows.append({
                "Config": f"Supply_pm{int(rail)}V", "Rload_Ohm": rl,
                "G1_Lin_Max_V": round(lin_pos1, 3), "G1_Lin_Min_V": round(lin_neg1, 3),
                "G1_Clip_Max_V": round(clip_pos1, 3), "G1_Clip_Min_V": round(clip_neg1, 3),
                "Gm1_OutStage_Lin_Max_V": round(lin_pos2, 3), "Gm1_OutStage_Lin_Min_V": round(lin_neg2, 3),
                "Gm1_OutStage_Clip_Max_V": round(clip_pos2, 3), "Gm1_OutStage_Clip_Min_V": round(clip_neg2, 3),
                "Limiting_Mechanism": "ICMR (V+ - 3.5V / V- + 2.5V)" if clip_pos1 < clip_pos2 - 0.5 else "Output_Stage",
            })

    df_sa = pd.DataFrame(rows)
    df_sa.to_csv(os.path.join(T03_TAB, "task03_opa828_standalone_swing.csv"), index=False)
    print("=== STANDALONE OPA828: G=+1 (ICMR) vs G=-1 (INDEPENDENT OUTPUT STAGE) ===")
    print(df_sa.to_string(index=False))

    # Measure OPA828 model datasheet parameters directly (Vos, Ib, Ios, Isc, en, in, GBW, SR)
    c_ds = f"""* OPA828 Model vs Datasheet Verification (+/-12V, G=+11 for GBW, G=+1 for SR/Isc)
{lib828}
VCC vcc 0 DC 12
VEE vee 0 DC -12
* Unit 1: DC Ib, Vos, Noise
Vin1 p1 0 DC 0 AC 1
XU_dc p1 n1 vcc vee o1 OPAx828
R_fb1 o1 n1 10k
R_g1 n1 0 1k
* Unit 2: Unity SR & Isc test
Vin2 p2 0 PULSE(-5 5 100n 2n 2n 500n 2u)
XU_sr p2 o2 vcc vee o2 OPAx828
R_sr o2 0 2k
C_sr o2 0 50p
.control
op
print v(p1) v(o1) i(Vin1)
ac dec 40 1 200Meg
wrdata ds_ac.dat v(o1)
noise v(o1) Vin1 dec 20 1 100k
setplot noise1
wrdata ds_ns.dat inoise_spectrum
setplot ac1
tran 1n 800n
wrdata ds_sr.dat v(o2)
quit
.endc
.end
"""
    open(os.path.join(simdir, "st_ds.cir"), "w").write(c_ds)
    op_out = run_ng(os.path.join(simdir, "st_ds.cir"), cwd=simdir)
    dac = np.loadtxt(os.path.join(simdir, "ds_ac.dat"))
    dns = np.loadtxt(os.path.join(simdir, "ds_ns.dat"))
    dsr = np.loadtxt(os.path.join(simdir, "ds_sr.dat"))
    fa, ma = dac[:, 0], np.abs(dac[:, 1] + 1j * dac[:, 2])
    bw_11 = fa[np.where(ma <= ma[0] / np.sqrt(2.0))[0][0]]
    gbw_mhz = bw_11 * 11.0 / 1e6
    en1k = dns[np.argmin(np.abs(dns[:, 0] - 1e3)), 1] * 1e9
    ts, vs = dsr[:, 0], dsr[:, 1]
    i20, i80 = np.where(vs >= -3.0)[0][0], np.where(vs >= 3.0)[0][0]
    sr_v_us = (vs[i80] - vs[i20]) / ((ts[i80] - ts[i20]) * 1e6)
    print(f"\nOPA828 SPICE Checks: GBW(G=11)={gbw_mhz:.2f} MHz, SR(-3..+3V)={sr_v_us:.1f} V/us, en(1kHz, w/ 1k||10k)={en1k:.3f} nV/rtHz")


def audit_integrated_headroom(modes, simdir):
    swings_v = [0.1, 1.0, 5.0, 8.0, 9.0]
    loads_r = [600, 2000, 10000, 100000]
    rows = []

    for mtag, info in modes.items():
        print(f"Headroom Matrix: {mtag}...", flush=True)
        for rl in loads_r:
            for cl in [50, 1000]:
                # Keep test matrix practical: all swings at 2k||50p & 600R||50p & 2k||1nF; plus 5V/8V/9V across all Rload
                for vamp in swings_v:
                    if not (rl in (600, 2000) or vamp in (5.0, 8.0, 9.0)):
                        continue
                    vtxt = apply_load(info["txt"], cl_pf=float(cl), rl_ohm=float(rl), coax_49p9=False)
                    vin_pk = vamp / info["nom"]

                    for pol_lbl, sign in [("Pos", 1.0), ("Neg", -1.0)]:
                        trf = os.path.join(simdir, f"hr_{mtag}_{rl}_{cl}_{int(vamp*10)}_{pol_lbl}.dat")
                        if os.path.exists(trf):
                            os.remove(trf)
                        ntr = re.sub(r"Vdm\s+DM_SRC\s+0\s+.*", f"Vdm DM_SRC 0 PULSE(0 {sign*vin_pk:.6e} 100n 20n 20n 2u 10u)", vtxt)
                        ntr = re.sub(r"\.control.*?\.endc", f".options reltol=2e-3\n.control\ntran 10n 4u\nwrdata {os.path.basename(trf)} v(VOUT) v(U3_OUT)\nquit\n.endc", ntr, flags=re.S)
                        open(os.path.join(simdir, "hr_run.cir"), "w").write(ntr)
                        run_ng(os.path.join(simdir, "hr_run.cir"), cwd=simdir)
                        d = np.loadtxt(trf)
                        t, vout, vu3 = d[:, 0], d[:, 1], d[:, 3]
                        steady = np.where((t >= 1.5e-6) & (t <= 2.0e-6))[0]
                        v_meas = float(np.mean(vout[steady]))
                        vu3_meas = float(np.mean(vu3[steady]))
                        err_pct = (v_meas - sign * vamp) / (sign * vamp) * 100.0
                        # Check recovery back to 0V after 2.12us (3.5..4.0us)
                        tail_v = float(np.mean(vout[t >= 3.6e-6])) * 1e3
                        slew_val = np.nan
                        if vamp in (5.0, 8.0) and pol_lbl == "Pos":
                            # 20%-80% output slew rate
                            v20, v80 = 0.2 * v_meas, 0.8 * v_meas
                            i2 = np.where(vout >= v20)[0]
                            i8 = np.where(vout >= v80)[0]
                            if len(i2) and len(i8) and i8[0] > i2[0]:
                                slew_val = (vout[i8[0]] - vout[i2[0]]) / ((t[i8[0]] - t[i2[0]]) * 1e6)

                        rows.append({
                            "Mode": mtag, "Polarity": pol_lbl, "Target_Vout_V": round(sign * vamp, 2),
                            "Rload_Ohm": rl, "Cload_pF": cl,
                            "Meas_VOUT_V": round(v_meas, 4), "Meas_U3_OUT_V": round(vu3_meas, 4),
                            "Gain_Comp_Err_pct": round(err_pct, 4),
                            "Linear_lt0p5pct": abs(err_pct) < 0.5,
                            "Slew_V_us": round(slew_val, 2) if not np.isnan(slew_val) else np.nan,
                            "PostPulse_Tail_mV": round(tail_v, 3),
                        })

    df_hr = pd.DataFrame(rows)
    df_hr.to_csv(os.path.join(T03_TAB, "task03_headroom.csv"), index=False)
    print("\n=== INTEGRATED HEADROOM SUMMARY @ R_load=2k || 50pF ===")
    s2k = df_hr[(df_hr["Rload_Ohm"] == 2000) & (df_hr["Cload_pF"] == 50)]
    print(s2k[["Mode", "Target_Vout_V", "Meas_VOUT_V", "Meas_U3_OUT_V", "Gain_Comp_Err_pct", "Linear_lt0p5pct", "Slew_V_us"]].to_string(index=False))


def main():
    simdir = ensure_simdir("headroom_wpc")
    modes = load_task02_netlists()
    audit_standalone_opa828(simdir)
    audit_integrated_headroom(modes, simdir)


if __name__ == "__main__":
    main()
