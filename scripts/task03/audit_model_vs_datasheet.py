"""
AFE-PRD-001 Phase 14 Task 03 — Work Package G Model-vs-Datasheet Fidelity Verification
Measures exact ngspice macromodel electrical & noise specs for OPAx211, OPAx828, OPAx189
under +/-12V supplies and builds task03_model_vs_datasheet.csv against verified datasheet specs.
"""
import os
import re
import numpy as np
import pandas as pd
from build_multiloop_testbenches import ROOT, T03_TAB, ensure_simdir, run_ng

MODELS = {
    "OPA211 (U1,U2,U3,Guard)": ("OPAx211", f"{ROOT.replace(os.sep, '/')}/design/component_models/vendor_local/OPAX211.LIB"),
    "OPA828 (U4 Buffer)":     ("OPAx828", f"{ROOT.replace(os.sep, '/')}/design/component_models/vendor_local/OPAX828.LIB"),
    "OPA189 (Cal/Ref Buf)":   ("OPAx189", f"{ROOT.replace(os.sep, '/')}/design/component_models/vendor_local/OPAX189.LIB"),
}

DATASHEET = {
    "OPA211 (U1,U2,U3,Guard)": {
        "DS_Vos_typ_uV": 15.0, "DS_Vos_max_uV": 125.0, "DS_dVos_dT_typ_uVC": 0.35, "DS_dVos_dT_max_uVC": 1.5,
        "DS_Ib_typ_nA": 60.0, "DS_Ios_typ_nA": 25.0, "DS_GBW_MHz": 80.0, "DS_SR_Vus": 27.0,
        "DS_en_1k_nV": 1.1, "DS_in_1k_pA": 1.7, "DS_Vcm_Margin": "(V-+1.8)..(V+-1.4)",
        "DS_Vout_2k": "(V-+0.2)..(V+-0.2)", "DS_Isc_mA": 45.0, "DS_Iq_mA": 3.6,
        "DS_Gaps": "THD/dist unmodeled; Ib(T)/GBW(T)/CMRR(T) static; CLAW curves static 85C",
    },
    "OPA828 (U4 Buffer)": {
        "DS_Vos_typ_uV": 50.0, "DS_Vos_max_uV": 250.0, "DS_dVos_dT_typ_uVC": 0.45, "DS_dVos_dT_max_uVC": 1.5,
        "DS_Ib_typ_nA": 0.001, "DS_Ios_typ_nA": 0.0005, "DS_GBW_MHz": 45.0, "DS_SR_Vus": 150.0,
        "DS_en_1k_nV": 4.0, "DS_in_1k_pA": 0.0015, "DS_Vcm_Margin": "(V-+3.5)..(V+-3.5) typ / model V-+2.5..V+-3.5",
        "DS_Vout_2k": "(V-+2.0)..(V+-2.0)", "DS_Isc_mA": 50.0, "DS_Iq_mA": 5.5,
        "DS_Gaps": "THD unmodeled; GBW in model G=11 measures ~73.7 MHz (>45 MHz DS); ICMR+ clips at +8.5V on +12V",
    },
    "OPA189 (Cal/Ref Buf)": {
        "DS_Vos_typ_uV": 0.4, "DS_Vos_max_uV": 3.0, "DS_dVos_dT_typ_uVC": 0.005, "DS_dVos_dT_max_uVC": 0.02,
        "DS_Ib_typ_nA": 0.070, "DS_Ios_typ_nA": 0.070, "DS_GBW_MHz": 14.0, "DS_SR_Vus": 20.0,
        "DS_en_1k_nV": 5.2, "DS_in_1k_pA": 0.165, "DS_Vcm_Margin": "(V--0.1)..(V+-2.5)",
        "DS_Vout_2k": "(V-+0.12)..(V+-0.12)", "DS_Isc_mA": 65.0, "DS_Iq_mA": 1.3,
        "DS_Gaps": "Chopper clock spurs/IMD & THD unmodeled; Ib(T)/GBW(T) static vs T",
    },
}


def measure_opamp(label, subckt, libpath, simdir):
    # Test 1: DC Vos, Ib+, Ib-, Iq, Aol_DC, UGF (via Vout / (Vinp - Vinn)), en(10Hz,1kHz), in(1kHz)
    cir1 = f"""* Model characterization 1: {label}
.INCLUDE "{libpath}"
.MODEL R_NL_G RES (NOISY=0)
VCC vcc 0 DC 12
VEE vee 0 DC -12
* Unit A: Vos, Ib+, Ib-, Iq, Aol, GBW, en (noiseless low-R feedback 100R:1k -> G=11)
Vin_a p_a 0 DC 0 AC 1
V_ip p_a inp_a DC 0
XU_a inp_a inn_a vcc vee out_a {subckt}
V_in inn_a n_fb_a DC 0
R_g_a n_fb_a 0 R_NL_G 100
R_f_a out_a n_fb_a R_NL_G 1K
* Unit B: Current noise via 100MEG noiseless source resistor on IN+ (unity buffer)
Vin_b n_src_b 0 DC 0 AC 1
R_ns_b n_src_b p_b R_NL_G 100MEG
XU_b p_b out_b vcc vee out_b {subckt}
* Unit C: Short-circuit Isc+ / Isc-
V_scp p_scp 0 DC 2
XU_scp p_scp o_scp vcc vee o_scp {subckt}
V_am_p o_scp 0 DC 0
V_scn p_scn 0 DC -2
XU_scn p_scn o_scn vcc vee o_scn {subckt}
V_am_n o_scn 0 DC 0
.control
op
print v(out_a) i(V_ip) i(V_in) i(VCC) i(VEE) i(V_am_p) i(V_am_n)
ac dec 40 0.1 200Meg
let aol_c = v(out_a) / (v(inp_a) - v(inn_a))
wrdata m1_aol.dat aol_c
noise v(out_a) Vin_a dec 20 1 100k
setplot noise1
wrdata m1_en.dat inoise_spectrum
setplot noise2
noise v(out_b) Vin_b dec 20 1 100k
setplot noise3
wrdata m1_in.dat inoise_spectrum
quit
.endc
.end
"""
    p1 = os.path.join(simdir, "wpg_m1.cir")
    for f in ("m1_aol.dat", "m1_en.dat", "m1_in.dat"):
        fp = os.path.join(simdir, f)
        if os.path.exists(fp):
            os.remove(fp)
    open(p1, "w").write(cir1)
    out1 = run_ng(p1, cwd=simdir)

    def _get(pat):
        m = re.search(pat, out1, re.I)
        return float(m.group(1)) if m else np.nan

    # Unit A gain = 11 -> Vos = v(out_a)/11
    vout_a = _get(r"v\(out_a\)\s*=\s*([+-]?[0-9.eE+-]+)")
    i_vp = _get(r"i\(v_ip\)\s*=\s*([+-]?[0-9.eE+-]+)")
    i_vn = _get(r"i\(v_in\)\s*=\s*([+-]?[0-9.eE+-]+)")
    ivcc = abs(_get(r"i\(vcc\)\s*=\s*([+-]?[0-9.eE+-]+)"))
    # Three copies of opamp in cir1 (Wait: Unit C is saturated at 2V!), let's run Iq on single opamp in Test 2!
    # Wait: compute Ib carefully: current flowing FROM Vin_a into inp_a is -i(V_ip), current into inn_a is -i(V_in)
    ib_p = -i_vp
    ib_n = i_vn
    ib_avg = 0.5 * (abs(ib_p) + abs(ib_n))
    ios = abs(ib_p - ib_n)
    isc_p = _get(r"i\(v_am_p\)\s*=\s*([+-]?[0-9.eE+-]+)") * 1e3
    isc_n = _get(r"i\(v_am_n\)\s*=\s*([+-]?[0-9.eE+-]+)") * 1e3

    da = np.loadtxt(os.path.join(simdir, "m1_aol.dat"))
    fa, ma = da[:, 0], np.abs(da[:, 1] + 1j * da[:, 2])
    aol_dc_db = 20.0 * np.log10(ma[0])
    idx_ugf = np.where(ma <= 1.0)[0]
    if len(idx_ugf):
        k = idx_ugf[0]
        fr = np.log10(ma[k - 1]) / (np.log10(ma[k - 1]) - np.log10(ma[k]) + 1e-12)
        ugf_mhz = ((fa[k - 1] ** (1 - fr)) * (fa[k] ** fr)) / 1e6
    else:
        ugf_mhz = np.nan

    den = np.loadtxt(os.path.join(simdir, "m1_en.dat"))
    din = np.loadtxt(os.path.join(simdir, "m1_in.dat"))
    en10 = den[np.argmin(np.abs(den[:, 0] - 10.0)), 1] * 1e9
    en1k = den[np.argmin(np.abs(den[:, 0] - 1000.0)), 1] * 1e9
    vn_100M_1k = din[np.argmin(np.abs(din[:, 0] - 1000.0)), 1]
    in1k_pA = np.sqrt(max(vn_100M_1k**2 - (en1k * 1e-9)**2, 0.0)) / 100e6 * 1e12

    # Test 2: Single-unit Iq, Slew Rate (+/-5V step on 2k||50p), Vcm limit (G=+1), Output Stage limit (G=-1, Rl=2k)
    cir2 = f"""* Model characterization 2: Iq & Slew Rate ({label})
.INCLUDE "{libpath}"
VCC vcc 0 DC 12
VEE vee 0 DC -12
Vin p 0 PULSE(-5 5 100n 2n 2n 500n 2u)
XU1 p o vcc vee o {subckt}
Rl o 0 2k
Cl o 0 50p
.control
op
print i(VCC)
tran 1n 800n
wrdata m2_sr.dat v(o)
quit
.endc
.end
"""
    open(os.path.join(simdir, "wpg_m2.cir"), "w").write(cir2)
    out2 = run_ng(os.path.join(simdir, "wpg_m2.cir"), cwd=simdir)
    iq_mA = abs(float(re.search(r"i\(vcc\)\s*=\s*([+-]?[0-9.eE+-]+)", out2, re.I).group(1))) * 1e3
    dsr = np.loadtxt(os.path.join(simdir, "m2_sr.dat"))
    ts, vs = dsr[:, 0], dsr[:, 1]
    i1, i2 = np.where(vs >= -3.0)[0][0], np.where(vs >= 3.0)[0][0]
    sr_vus = (vs[i2] - vs[i1]) / ((ts[i2] - ts[i1]) * 1e6)

    # Test 3: ICMR (G=+1, Rl=100k) and OutStage (G=-1, Rl=2k)
    sw = {}
    for cfg in ("g1", "gm1"):
        for sgn, pol in [(1.0, "pos"), (-1.0, "neg")]:
            if cfg == "g1":
                net = f"Vin inp 0 PWL(0 0 200u {sgn*12})\nXU1 inp vo vcc vee vo {subckt}\nRl vo 0 100k"
            else:
                net = f"Vin vs 0 PWL(0 0 200u {-sgn*12})\nRin vs inn 2k\nRfb inn vo 2k\nXU1 0 inn vcc vee vo {subckt}\nRl vo 0 2k"
            c3 = f""".INCLUDE "{libpath}"
VCC vcc 0 DC 12
VEE vee 0 DC -12
{net}
.options reltol=2e-3
.control
tran 500n 200u
wrdata m3_{cfg}_{pol}.dat v(vo)
quit
.endc
.end
"""
            open(os.path.join(simdir, "wpg_m3.cir"), "w").write(c3)
            run_ng(os.path.join(simdir, "wpg_m3.cir"), cwd=simdir)
            d3 = np.loadtxt(os.path.join(simdir, f"m3_{cfg}_{pol}.dat"))
            sw[f"{cfg}_{pol}"] = float(np.max(d3[:, 1]) if sgn > 0 else np.min(d3[:, 1]))

    ds = DATASHEET[label]
    return {
        "Device": label,
        "Vos_Model_uV": round(vout_a / 11.0 * 1e6, 2), "Vos_DS_typ_max_uV": f"{ds['DS_Vos_typ_uV']} / {ds['DS_Vos_max_uV']}",
        "Ib_Model_nA": round(ib_avg * 1e9, 4), "Ib_DS_typ_nA": ds["DS_Ib_typ_nA"],
        "Ios_Model_nA": round(ios * 1e9, 4), "Ios_DS_typ_nA": ds["DS_Ios_typ_nA"],
        "Aol_DC_Model_dB": round(aol_dc_db, 1),
        "UGF_Model_MHz": round(ugf_mhz, 2), "GBW_DS_MHz": ds["DS_GBW_MHz"],
        "SR_Model_Vus": round(sr_vus, 1), "SR_DS_Vus": ds["DS_SR_Vus"],
        "en_10Hz_Model_nV": round(en10, 2),
        "en_1kHz_Model_nV": round(en1k, 3), "en_1kHz_DS_nV": ds["DS_en_1k_nV"],
        "in_1kHz_Model_pA": round(in1k_pA, 4), "in_1kHz_DS_pA": ds["DS_in_1k_pA"],
        "Iq_Model_mA": round(iq_mA, 2), "Iq_DS_mA": ds["DS_Iq_mA"],
        "Isc_Pos_Neg_Model_mA": f"+{abs(isc_p):.1f} / -{abs(isc_n):.1f}", "Isc_DS_mA": ds["DS_Isc_mA"],
        "G1_Vcm_Clip_V": f"{sw['g1_neg']:+.3f} .. {sw['g1_pos']:+.3f}", "DS_Vcm_Spec": ds["DS_Vcm_Margin"],
        "Gm1_Vout_2k_V": f"{sw['gm1_neg']:+.3f} .. {sw['gm1_pos']:+.3f}", "DS_Vout_2k_Spec": ds["DS_Vout_2k"],
        "Model_Gaps_and_Audit_Notes": ds["DS_Gaps"],
    }


def main():
    simdir = ensure_simdir("wpg_models")
    rows = []
    for lbl, (sub, path) in MODELS.items():
        rows.append(measure_opamp(lbl, sub, path, simdir))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(T03_TAB, "task03_model_vs_datasheet.csv"), index=False)
    print("=== WP-G: OP-AMP MACROMODEL VS DATASHEET VERIFICATION (+/-12V) ===")
    cols = ["Device", "Vos_Model_uV", "Ib_Model_nA", "UGF_Model_MHz", "GBW_DS_MHz",
            "SR_Model_Vus", "SR_DS_Vus", "en_1kHz_Model_nV", "en_1kHz_DS_nV",
            "in_1kHz_Model_pA", "in_1kHz_DS_pA", "G1_Vcm_Clip_V", "Gm1_Vout_2k_V"]
    print(df[cols].to_string(index=False))


if __name__ == "__main__":
    main()
