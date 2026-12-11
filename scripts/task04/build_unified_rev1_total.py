"""
AFE-PRD-001 — Unified Rev 1 Option B + Task 04 ECO Complete Schematic Builder
===========================================================================
Generates:
  1. Seven modular hierarchical subsystem schematics under:
       schematics/qucs/subsystems/
         - AFE_Input_Protection_RFI.sch
         - AFE_Stage1_Kelvin_INA.sch
         - AFE_Stage2_Switched_DiffAmp.sch
         - AFE_Stage3_OPA828_Buffer.sch
         - AFE_Active_Guard.sch
         - AFE_Offset_Calibration.sch
         - AFE_Power_Management.sch
  2. Complete electrically connected top-level schematic:
       schematics/qucs/AFE_PRD_001_Rev1_Total.sch

Preserves all Phase 1-14 Task 01-04 schematics intact.
"""
import os
import re
import shutil
import subprocess
import numpy as np

QUCS_S = os.environ.get("QUCS_S_EXE", shutil.which("qucs-s") or r"C:\Program Files\Qucs-S\bin\qucs-s.exe")
NGSPICE = os.environ.get("NGSPICE_EXE", shutil.which("ngspice_con") or shutil.which("ngspice") or r"C:\Program Files\Qucs-S\bin\ngspice_con.exe")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
QUCS_DIR = os.path.join(ROOT, "design", "schematics")
SUB_DIR = os.path.join(QUCS_DIR, "subsystems")
SIM_DIR = os.path.join(ROOT, "_sim_work", "unified", "build_check")

os.makedirs(SUB_DIR, exist_ok=True)
os.makedirs(SIM_DIR, exist_ok=True)


class SchDoc:
    def __init__(self, sch_name, title, subtitle="", meta_right="", view=(0, 0, 1600, 1000, 0.7), is_sub=False):
        self.sch_name = sch_name
        self.title = title
        self.subtitle = subtitle
        self.meta_right = meta_right
        self.view = view
        self.is_sub = is_sub
        self.symbol_lines = []
        self.comps = []
        self.wires = []
        self.diags = []
        self.paints = []

    def add_comp(self, line):
        self.comps.append("  " + line.strip())

    def add_wire(self, x1, y1, x2, y2, label="", lx=0, ly=0):
        if x1 == x2 and y1 == y2 and not label:
            return
        self.wires.append(f'  <{x1} {y1} {x2} {y2} "{label}" {lx} {ly} 0 "">')

    def add_gnd(self, x, y):
        self.add_comp(f"<GND * 1 {x} {y} 0 0 0 0>")

    def add_port(self, name, num, x, y, rot=0, tx=-46, ty=-10):
        mir = 1 if rot in (2, 180) else 0
        qrot = 2 if rot in (2, 180) else rot
        self.add_comp(f'<Port {name} 1 {x} {y} {tx} {ty} {mir} {qrot} "{num}" 1 "analog" 0 "v" 0 "" 0>')

    def add_r(self, name, x, y, val, rot=0, tx=None, ty=None):
        if tx is None:
            tx, ty = (-28, -50) if rot == 0 else (16, -20)
        self.add_comp(
            f'<R {name} 1 {x} {y} {tx} {ty} 0 {rot} "{val}" 1 "26.85" 0 "0.0" 0 "0.0" 0 "26.85" 0 "european" 0>'
        )

    def add_c(self, name, x, y, val, rot=0, tx=None, ty=None):
        if tx is None:
            tx, ty = (-26, -50) if rot == 0 else (16, -20)
        self.add_comp(f'<C {name} 1 {x} {y} {tx} {ty} 0 {rot} "{val}" 1 "" 0 "neutral" 0>')

    def add_diode(self, name, x, y, is_val="5p", rot=3, tx=14, ty=-20):
        # rot=3 -> Cathode top (x,y-30), Anode bottom (x,y+30)
        self.add_comp(
            f'<Diode {name} 1 {x} {y} {tx} {ty} 0 {rot} "{is_val}" 1 "1.0" 1 "0" 0 "0.333" 0 "0.7" 0 "0.5" 0 "0" 0 "0" 0 "2" 0 "0" 0 "0" 0 "0" 0 "0" 0 "1" 0 "1" 0 "75" 0 "1u" 0 "26.85" 0 "3.0" 0 "1.11" 0 "0" 0 "0" 0 "0" 0 "0" 0 "0" 0 "0" 0 "26.85" 0 "1.0" 0 "normal" 0 "yes" 0>'
        )

    def add_relay(self, name, x, y, ron="80 mOhm", roff="100 GOhm", vt="2.5 V", vh="0.5 V", tx=36, ty=-22, lib_rel="../lib/SIL05_wrap.sch"):
        # Uses psa-compatible behavioral V-controlled resistor subcircuit wrapper!
        # Pin layout identical to Qucs Relais: CTL_P (x-30,y-30), CTL_N (x-30,y+30), CONT_A (x+30,y-30), CONT_B (x+30,y+30)
        self.add_comp(f'<Sub {name} 1 {x} {y} {tx} {ty} 0 0 "{lib_rel}" 0>')

    def add_vdc(self, name, x, y, val, tx=18, ty=-24):
        self.add_comp(f'<Vdc {name} 1 {x} {y} {tx} {ty} 0 1 "{val}" 1>')

    def add_vac(self, name, x, y, amp, freq="10 kHz", tx=18, ty=-24):
        self.add_comp(f'<Vac {name} 1 {x} {y} {tx} {ty} 0 1 "{amp}" 1 "{freq}" 0 "0" 0 "0" 0 "0" 0 "0" 0>')

    def add_vcvs(self, name, x, y, gain, tx=-24, ty=36):
        self.add_comp(f'<VCVS {name} 1 {x} {y} {tx} {ty} 0 0 "{gain}" 1 "0" 1>')

    def add_opamp(self, name, x, y, lib_rel="../lib/OPAx211_wrap.sch", tx=-56, ty=-56, auto_rails=True):
        self.add_comp(f'<Sub {name} 1 {x} {y} {tx} {ty} 0 0 "{lib_rel}" 0>')
        if auto_rails:
            self.add_wire(x, y - 40, x, y - 60, "VCC", x + 6, y - 62)
            self.add_wire(x, y + 40, x, y + 60, "VEE", x + 6, y + 48)

    def add_sub(self, name, x, y, rel_path, tx=-70, ty=-85):
        self.add_comp(f'<Sub {name} 1 {x} {y} {tx} {ty} 0 0 "{rel_path}" 0>')

    def add_box(self, x, y, w, h, title_text, color="#334155"):
        self.paints.append(f"<Rectangle {x} {y} {w} {h} {color} 1 2 #ffffff 1 0>")
        self.paints.append(f'<Text {x + 12} {y + 10} 10 {color} 0 "{title_text}">')

    def add_text(self, x, y, size, color, txt):
        self.paints.append(f'<Text {x} {y} {size} {color} 0 "{txt}">')

    def build_box_symbol(self, w, h, ports, label_lines, id_prefix="SUB", color="#0f4c81"):
        """
        ports: list of (px, py, num, angle, label_txt, side)
               side in {'L','R','T','B'}
        Draws rectangle [-w/2, -h/2, w, h] with 20px lead-in stubs to each port.
        """
        hw, hh = w // 2, h // 2
        self.symbol_lines = []
        for px, py, num, ang, plab, side in ports:
            self.symbol_lines.append(f"  <.PortSym {px} {py} {num} {ang}>")
            if side == "L":
                self.symbol_lines.append(f"  <Line {px} {py} {-hw - px} 0 {color} 1 1>")
                self.symbol_lines.append(f'  <Text {-hw + 6} {py - 6} 7 #334155 0 "{plab}">')
            elif side == "R":
                self.symbol_lines.append(f"  <Line {hw} {py} {px - hw} 0 {color} 1 1>")
                self.symbol_lines.append(f'  <Text {hw - len(plab)*6 - 6} {py - 6} 7 #334155 0 "{plab}">')
            elif side == "T":
                self.symbol_lines.append(f"  <Line {px} {py} 0 {-hh - py} {color} 1 1>")
                self.symbol_lines.append(f'  <Text {px - len(plab)*3} {-hh + 4} 7 #334155 0 "{plab}">')
            elif side == "B":
                self.symbol_lines.append(f"  <Line {px} {hh} 0 {py - hh} {color} 1 1>")
                self.symbol_lines.append(f'  <Text {px - len(plab)*3} {hh - 14} 7 #334155 0 "{plab}">')
        # Outer symbol border
        self.symbol_lines.extend([
            f"  <Line {-hw} {-hh} {w} 0 {color} 2 1>",
            f"  <Line {-hw} {hh} {w} 0 {color} 2 1>",
            f"  <Line {-hw} {-hh} 0 {h} {color} 2 1>",
            f"  <Line {hw} {-hh} 0 {h} {color} 2 1>",
        ])
        for idx, ltxt in enumerate(label_lines):
            self.symbol_lines.append(
                f'  <Text {-len(ltxt)*4} {-8 + idx*15} 9 {color} 0 "{ltxt}">'
            )
        self.symbol_lines.append(f"  <.ID {-hw} {-hh - 20} {id_prefix}>")

    def save(self, out_path, frame_w=2400, frame_h=1450):
        base = os.path.splitext(os.path.basename(out_path))[0]
        vx, vy, vx2, vy2, sc = self.view
        header = [
            "<Qucs Schematic 26.1.1>",
            "<Properties>",
            f"  <View={vx},{vy},{vx2},{vy2},{sc},0,0>",
            "  <Grid=10,10,1>",
            f"  <DataSet={base}.dat>",
            f"  <DataDisplay={base}.dpl>",
            "  <OpenDisplay=0>",
            f"  <Script={base}.m>",
            "  <RunScript=0>",
            "  <showFrame=0>",
            f"  <FrameText0={base}>",
            f"  <FrameText1={self.title}>",
            f"  <FrameText2={self.subtitle}>",
            "  <FrameText3=Qucs-S 26.1.1 / ngspice-46>",
            "</Properties>",
            "<Symbol>",
        ] + self.symbol_lines + ["</Symbol>"]

        frame_paints = []
        if not self.is_sub:
            frame_paints = [
                f"<Rectangle 20 20 {frame_w} {frame_h} #1e293b 2 1 #ffffff 0 0>",
                f"<Line 20 96 {frame_w} 0 #1e293b 1 1>",
                f'<Text 40 30 15 #0f172a 0 "{self.title}">',
                f'<Text 40 62 10 #475569 0 "{self.subtitle}">',
                f'<Text {frame_w - 640} 36 10 #0f172a 0 "{self.meta_right}">',
            ]

        lines = (
            header
            + ["<Components>"] + self.comps + ["</Components>", "<Wires>"]
            + self.wires + ["</Wires>", "<Diagrams>"]
            + self.diags + ["</Diagrams>", "<Paintings>"]
            + ["  " + p for p in (frame_paints + self.paints)]
            + ["</Paintings>"]
        )
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(lines) + "\n")
        return out_path


# =============================================================================
# 1. SUBSYSTEM: INPUT PROTECTION, BAV199 CLAMPS, TMUX6112 ZERO-CAL & RFI FILTER
# =============================================================================
def build_input_protection():
    s = SchDoc(
        "AFE_Input_Protection_RFI.sch",
        "Subsystem 1: Differential Input Protection, ESD Clamps, Zero-Cal Shunt & RFI Filter",
        view=(0, 0, 1200, 750, 0.9), is_sub=True,
    )
    # Symbol: 180 x 140 -> ports at x=±110, y=±90
    s.build_box_symbol(180, 140, [
        (-110, -40, 1, 0,   "J_INP",    "L"),
        (-110,  40, 2, 0,   "J_INN",    "L"),
        (-110,   0, 3, 0,   "CTL_ZERO", "L"),
        ( -40, -90, 4, 270, "VCC",      "T"),
        (  40, -90, 5, 270, "SHLD",     "T"),
        (   0,  90, 6, 90,  "VEE",      "B"),
        ( 110, -40, 7, 180, "INP_F",    "R"),
        ( 110,  40, 8, 180, "INN_F",    "R"),
    ], ["INPUT PROT", "& RFI FILTER"], id_prefix="PROT", color="#0f766e")

    s.add_box(40, 40, 960, 620, "INPUT PROTECTION, BAV199 CLAMPS, TMUX6112 ZERO-CAL & DIFFERENTIAL RFI FILTER", "#0f766e")

    # External ports
    s.add_port("J_INP",    1, 100, 200, rot=0, tx=-58, ty=-10)
    s.add_port("J_INN",    2, 100, 460, rot=0, tx=-58, ty=-10)
    s.add_port("CTL_ZERO", 3, 100, 330, rot=0, tx=-74, ty=-10)
    s.add_port("VCC",      4, 520,  90, rot=3, tx=12,  ty=-16)
    s.add_port("SHLD",     5, 200,  90, rot=3, tx=12,  ty=-16)
    s.add_port("VEE",      6, 520, 600, rot=1, tx=12,  ty=4)
    s.add_port("INP_F",    7, 920, 200, rot=2, tx=14,  ty=-10)
    s.add_port("INN_F",    8, 920, 460, rot=2, tx=14,  ty=-10)

    # Shunt Triax Guard capacitance C_sh_p/n (50 pF to SHLD — wired cleanly to SHLD port!)
    s.add_wire(100, 200, 200, 200, "INP", 145, 180)
    s.add_c("C_sh_p", 200, 150, "50 pF", rot=1, tx=14, ty=-20)
    s.add_wire(200, 180, 200, 200)
    s.add_wire(200, 90, 200, 120)
    # Route SHLD bus cleanly down left edge x=160 to bottom C_sh_n
    s.add_wire(160, 90, 200, 90)
    s.add_wire(160, 90, 160, 580)
    s.add_wire(160, 580, 200, 580)

    s.add_wire(100, 460, 200, 460, "INN", 145, 440)
    s.add_c("C_sh_n", 200, 520, "50 pF", rot=1, tx=14, ty=-20)
    s.add_wire(200, 460, 200, 490)
    s.add_wire(200, 550, 200, 580)

    # Current-limiting series resistors Rp_p/Rp_n (10 Ohm)
    s.add_r("Rp_p", 310, 200, "10 Ohm", rot=0, tx=-24, ty=-46)
    s.add_wire(200, 200, 280, 200)
    s.add_wire(340, 200, 420, 200)
    s.add_wire(420, 200, 520, 200)
    s.add_wire(520, 200, 700, 200)
    s.add_wire(700, 200, 770, 200)
    s.add_wire(770, 200, 830, 200)
    s.add_wire(830, 200, 890, 200)
    s.add_wire(890, 200, 920, 200)

    s.add_r("Rp_n", 310, 460, "10 Ohm", rot=0, tx=-24, ty=16)
    s.add_wire(200, 460, 280, 460)
    s.add_wire(340, 460, 420, 460)
    s.add_wire(420, 460, 620, 460)
    s.add_wire(620, 460, 700, 460)
    s.add_wire(700, 460, 770, 460)
    s.add_wire(770, 460, 830, 460)
    s.add_wire(830, 460, 890, 460)
    s.add_wire(890, 460, 920, 460)

    # Low-leakage ESD clamp diodes (BAV199, CJO=0 since C_esd_p carries 1.5 pF)
    # Route VCC cleanly along y=90 (x=520..620) and VEE cleanly along y=600 (x=520..620)
    s.add_wire(520, 90, 620, 90)
    s.add_wire(520, 600, 620, 600)

    # INP_F clamps (x=520)
    s.add_diode("D_esd_p_hi", 520, 145, "5p", rot=3, tx=14, ty=-20)
    s.add_wire(520, 90, 520, 115)
    s.add_wire(520, 175, 520, 200)
    s.add_diode("D_esd_p_lo", 520, 255, "5p", rot=3, tx=14, ty=-20)
    s.add_wire(520, 200, 520, 225)
    s.add_wire(520, 285, 520, 600)

    # INN_F clamps (x=620) — note vertical wire down from (620,90) to (620,375)
    s.add_diode("D_esd_n_hi", 620, 405, "5p", rot=3, tx=14, ty=-20)
    s.add_wire(620, 90, 620, 375)
    s.add_wire(620, 435, 620, 460)
    s.add_diode("D_esd_n_lo", 620, 530, "5p", rot=3, tx=14, ty=-20)
    s.add_wire(620, 460, 620, 500)
    s.add_wire(620, 560, 620, 600)

    # Explicit 1.5 pF ESD cap + 1 GOhm DC return bias per leg
    s.add_c("C_esd_p", 420, 145, "1.5 pF", rot=1, tx=14, ty=-20)
    s.add_wire(420, 175, 420, 200)
    s.add_gnd(420, 100)
    s.add_wire(420, 100, 420, 115)

    s.add_r("Rbias_p", 700, 145, "1 GOhm", rot=1, tx=14, ty=-20)
    s.add_wire(700, 175, 700, 200)
    s.add_gnd(700, 100)
    s.add_wire(700, 100, 700, 115)

    s.add_c("C_esd_n", 420, 520, "1.5 pF", rot=1, tx=14, ty=-20)
    s.add_wire(420, 460, 420, 490)
    s.add_gnd(420, 570)
    s.add_wire(420, 550, 420, 570)

    s.add_r("Rbias_n", 700, 520, "1 GOhm", rot=1, tx=14, ty=-20)
    s.add_wire(700, 460, 700, 490)
    s.add_gnd(700, 570)
    s.add_wire(700, 550, 700, 570)

    # Differential bridge: TMUX6112 Zero-Cal switch + C_tmux (2.5 pF) + Cdiff_f (22 pF)
    s.add_relay("S_ZERO_CAL", 740, 330, ron="1.8 Ohm", roff="100 GOhm", tx=36, ty=-24, lib_rel="../lib/TMUX6112_wrap.sch")
    s.add_wire(100, 330, 710, 330)
    s.add_wire(710, 300, 710, 330)  # Coil+
    s.add_gnd(710, 380)
    s.add_wire(710, 360, 710, 380)  # Coil-
    s.add_wire(770, 200, 770, 300)  # ContA -> INP_F
    s.add_wire(770, 360, 770, 460)  # ContB -> INN_F

    s.add_c("C_tmux", 830, 330, "2.5 pF", rot=1, tx=-62, ty=-20)
    s.add_wire(830, 200, 830, 300)
    s.add_wire(830, 360, 830, 460)

    s.add_c("Cdiff_f", 890, 330, "22 pF", rot=1, tx=-54, ty=-20)
    s.add_wire(890, 200, 890, 300)
    s.add_wire(890, 360, 890, 460)

    s.add_text(60, 620, 8, "#0f766e", "TMUX6112 Zero-Cal Relay (Ron=1.8 Ohm, Coff=2.5 pF) + BAV199 Clamps (C_esd=1.5 pF) + Active SHLD")
    return s.save(os.path.join(SUB_DIR, "AFE_Input_Protection_RFI.sch"))


# =============================================================================
# 2. SUBSYSTEM: STAGE 1 KELVIN-TAP DIFFERENTIAL INA (U1, U2 OPA211 + SIL05)
# =============================================================================
def build_stage1_ina():
    s = SchDoc(
        "AFE_Stage1_Kelvin_INA.sch",
        "Subsystem 2: Stage 1 Kelvin-Tap Precision INA (U1/U2 OPA211 + SIL05 Reed Relays)",
        view=(0, 0, 1200, 850, 0.75), is_sub=True,
    )
    s.build_box_symbol(200, 160, [
        (-120, -40, 1, 0,   "INP_F",     "L"),
        (-120,  40, 2, 0,   "INN_F",     "L"),
        (   0, -100, 3, 270, "VCC",      "T"),
        ( -60,  100, 4, 90,  "VEE",      "B"),
        ( -20,  100, 5, 90,  "CTL_G10",  "B"),
        (  20,  100, 6, 90,  "CTL_G100", "B"),
        (  60,  100, 7, 90,  "CTL_G1000","B"),
        ( 120, -40, 8, 180, "VO1",       "R"),
        ( 120,  40, 9, 180, "VO2",       "R"),
    ], ["STAGE 1: KELVIN INA", "(U1/U2 OPA211)"], id_prefix="STG1", color="#1d4ed8")

    s.add_box(40, 40, 1080, 780, "STAGE 1: KELVIN-TAP DIFFERENTIAL INA (U1/U2 OPA211, A1 = 20 V/V for G10/100, A1 = 100 V/V for G1000)", "#1d4ed8")

    # External ports
    s.add_port("INP_F",     1, 100, 220, rot=0, tx=-58, ty=-10)
    s.add_port("INN_F",     2, 100, 540, rot=0, tx=-58, ty=-10)
    s.add_port("VCC",       3, 760,  80, rot=3, tx=12,  ty=-16)
    s.add_port("VEE",       4, 760, 760, rot=1, tx=12,  ty=4)
    s.add_port("CTL_G10",   5, 100, 660, rot=0, tx=-70, ty=-10)
    s.add_port("CTL_G100",  6, 100, 720, rot=0, tx=-76, ty=-10)
    s.add_port("CTL_G1000", 7, 100, 780, rot=0, tx=-82, ty=-10)
    s.add_port("VO1",       8, 1020, 240, rot=2, tx=14, ty=-10)
    s.add_port("VO2",       9, 1020, 560, rot=2, tx=14, ty=-10)

    # Op-amps U1 and U2 (auto_rails adds VCC/VEE wire labels!)
    s.add_opamp("U1", 800, 240, "../lib/OPAx211_wrap.sch", tx=-56, ty=-56)
    s.add_opamp("U2", 800, 560, "../lib/OPAx211_wrap.sch", tx=-56, ty=-56)
    s.add_wire(760, 80, 800, 80)
    s.add_wire(800, 80, 800, 180, "VCC", 808, 120)
    s.add_wire(760, 760, 800, 760)
    s.add_wire(800, 620, 800, 760, "VEE", 808, 690)

    # Input non-inv wires
    s.add_wire(100, 220, 760, 220)
    s.add_wire(100, 540, 760, 540)
    # Output wires
    s.add_wire(860, 240, 940, 240, "VO1", 880, 220)
    s.add_wire(940, 240, 1020, 240)
    s.add_wire(860, 560, 940, 560, "VO2", 880, 540)
    s.add_wire(940, 560, 1020, 560)

    # Top feedback R1a (499 Ohm) and Bottom R1b (499 Ohm)
    s.add_r("R1a", 600, 120, "499 Ohm", rot=0, tx=-24, ty=-46)
    s.add_wire(240, 120, 570, 120)
    s.add_wire(630, 120, 940, 120)
    s.add_wire(940, 120, 940, 240)
    s.add_wire(240, 120, 240, 260)

    s.add_r("R1b", 600, 660, "499 Ohm", rot=0, tx=-24, ty=16)
    s.add_wire(240, 660, 570, 660)
    s.add_wire(630, 660, 940, 660)
    s.add_wire(940, 560, 940, 660)
    s.add_wire(240, 500, 240, 660)

    # Kelvin ladder at x=240
    # OUTER_P (y=260) -- Rtap1 (y=300) -- INNER_P (y=340) -- RG3 (y=380) -- INNER_N (y=420) -- Rtap2 (y=460) -- OUTER_N (y=500)
    s.add_r("Rtap1", 240, 300, "21.0105 Ohm", rot=1, tx=-105, ty=-20)
    s.add_wire(240, 260, 240, 270)
    s.add_wire(240, 330, 240, 340)

    s.add_r("RG3", 240, 380, "10.5053 Ohm", rot=1, tx=-105, ty=-20)
    s.add_wire(240, 340, 240, 350)
    s.add_wire(240, 410, 240, 420)

    s.add_r("Rtap2", 240, 460, "21.0105 Ohm", rot=1, tx=-105, ty=-20)
    s.add_wire(240, 420, 240, 430)
    s.add_wire(240, 490, 240, 500)

    # Outer & inner Kelvin relays (SIL05 80 mOhm)
    # S_K1A_G10 at (400, 290): ContA(430,260)=U1_INN, ContB(430,320)=OUTER_P, Coil+(370,260)=CTL_G10, Coil-(370,320)=GND
    s.add_relay("S_K1A_G10",   400, 290, "80 mOhm", "100 GOhm", tx=-30, ty=-48)
    s.add_relay("S_K1A_G100",  520, 290, "80 mOhm", "100 GOhm", tx=-30, ty=-48)
    s.add_relay("S_K2A_G1000", 640, 290, "80 mOhm", "100 GOhm", tx=-30, ty=-48)

    # Top switch wiring (segmented cleanly at every tee junction!):
    s.add_wire(430, 260, 550, 260)
    s.add_wire(550, 260, 670, 260)
    s.add_wire(670, 260, 760, 260, "U1_INN", 690, 240)
    s.add_wire(240, 260, 320, 260)
    s.add_wire(320, 260, 320, 320)
    s.add_wire(320, 320, 430, 320)  # OUTER_P -> S_K1A_G10 ContB
    s.add_wire(430, 320, 550, 320)  # OUTER_P -> S_K1A_G100 ContB
    s.add_wire(240, 340, 670, 340)  # INNER_P bus
    s.add_wire(670, 320, 670, 340)  # INNER_P -> S_K2A_G1000 ContB

    # Coils (top)
    s.add_wire(370, 250, 370, 260, "CTL_G10",   336, 236)
    s.add_gnd(370, 330); s.add_wire(370, 320, 370, 330)
    s.add_wire(490, 250, 490, 260, "CTL_G100",  456, 236)
    s.add_gnd(490, 330); s.add_wire(490, 320, 490, 330)
    s.add_wire(610, 250, 610, 260, "CTL_G1000", 576, 236)
    s.add_gnd(610, 330); s.add_wire(610, 320, 610, 330)

    # Bottom relays (cy=550 -> ContB=580=U2_INN, ContA=520=OUTER_N/INNER_N)
    s.add_relay("S_K1B_G10",   400, 550, "80 mOhm", "100 GOhm", tx=-30, ty=42)
    s.add_relay("S_K1B_G100",  520, 550, "80 mOhm", "100 GOhm", tx=-30, ty=42)
    s.add_relay("S_K2B_G1000", 640, 550, "80 mOhm", "100 GOhm", tx=-30, ty=42)

    s.add_wire(430, 580, 550, 580)
    s.add_wire(550, 580, 670, 580)
    s.add_wire(670, 580, 760, 580, "U2_INN", 690, 588)
    s.add_wire(240, 500, 430, 500)
    s.add_wire(430, 500, 430, 520)  # OUTER_N -> S_K1B_G10 ContA
    s.add_wire(430, 500, 550, 500)
    s.add_wire(550, 500, 550, 520)  # OUTER_N -> S_K1B_G100 ContA
    s.add_wire(240, 420, 670, 420)  # INNER_N bus
    s.add_wire(670, 420, 670, 520)  # INNER_N -> S_K2B_G1000 ContA

    s.add_wire(370, 510, 370, 520, "CTL_G10",   336, 496)
    s.add_gnd(370, 590); s.add_wire(370, 580, 370, 590)
    s.add_wire(490, 510, 490, 520, "CTL_G100",  456, 496)
    s.add_gnd(490, 590); s.add_wire(490, 580, 490, 590)
    s.add_wire(610, 510, 610, 520, "CTL_G1000", 576, 496)
    s.add_gnd(610, 590); s.add_wire(610, 580, 610, 590)

    # Connect bottom external control ports cleanly to named CTL labels!
    s.add_wire(100, 660, 160, 660, "CTL_G10",   110, 640)
    s.add_wire(100, 720, 160, 720, "CTL_G100",  110, 700)
    s.add_wire(100, 780, 160, 780, "CTL_G1000", 110, 760)
    return s.save(os.path.join(SUB_DIR, "AFE_Stage1_Kelvin_INA.sch"))


# =============================================================================
# 3. SUBSYSTEM: STAGE 2 SWITCHED DIFF-TO-SE SUBTRACTOR (U3 OPA211)
# =============================================================================
def build_stage2_diffamp():
    s = SchDoc(
        "AFE_Stage2_Switched_DiffAmp.sch",
        "Subsystem 3: Stage 2 Switched Precision Difference Amplifier (U3 OPA211 + SIL05 Relays)",
        view=(0, 0, 1500, 1150, 0.65), is_sub=True,
    )
    s.build_box_symbol(200, 160, [
        (-120, -40, 1, 0,   "VO1",       "L"),
        (-120,   0, 2, 0,   "REF_BUF",   "L"),
        (-120,  40, 3, 0,   "VO2",       "L"),
        (   0, -100, 4, 270, "VCC",      "T"),
        ( -60,  100, 5, 90,  "VEE",      "B"),
        ( -20,  100, 6, 90,  "CTL_G10",  "B"),
        (  20,  100, 7, 90,  "CTL_G100", "B"),
        (  60,  100, 8, 90,  "CTL_G1000","B"),
        ( 120,   0, 9, 180, "U3_OUT",    "R"),
    ], ["STAGE 2: SWITCHED", "DIFF-AMP (U3)"], id_prefix="STG2", color="#7c3aed")

    s.add_box(40, 40, 1380, 1080, "STAGE 2: THREE-MODE SWITCHED DIFF-TO-SE SUBTRACTOR (U3 OPA211: G10=0.5x/18pF, G100=5x/4.7pF, G1000=10x/4.7pF)", "#7c3aed")

    # External ports
    s.add_port("VO1",       1, 100, 180, rot=0, tx=-46, ty=-10)
    s.add_port("REF_BUF",   2, 100, 220, rot=0, tx=-68, ty=-10)
    s.add_port("VO2",       3, 100, 260, rot=0, tx=-46, ty=-10)
    s.add_port("VCC",       4, 1180, 80, rot=3, tx=12,  ty=-16)
    s.add_port("VEE",       5, 1180, 960,rot=1, tx=12,  ty=4)
    s.add_port("CTL_G10",   6, 100, 960, rot=0, tx=-70, ty=-10)
    s.add_port("CTL_G100",  7, 100, 1010,rot=0, tx=-76, ty=-10)
    s.add_port("CTL_G1000", 8, 100, 1060,rot=0, tx=-82, ty=-10)
    s.add_port("U3_OUT",    9, 1340, 500,rot=2, tx=14,  ty=-10)

    # Named input/control stubs
    s.add_wire(100, 180, 160, 180, "VO1",       110, 160)
    s.add_wire(100, 220, 160, 220, "REF_BUF",   110, 200)
    s.add_wire(100, 260, 160, 260, "VO2",       110, 240)
    s.add_wire(100, 960, 160, 960, "CTL_G10",   110, 940)
    s.add_wire(100, 1010,160, 1010,"CTL_G100",  110, 990)
    s.add_wire(100, 1060,160, 1060,"CTL_G1000", 110, 1040)

    # U3 OPA211 on the right
    s.add_opamp("U3", 1180, 500, "../lib/OPAx211_wrap.sch", tx=-54, ty=-56)
    s.add_wire(1180, 80, 1180, 440, "VCC", 1188, 140)
    s.add_wire(1180, 560, 1180, 960, "VEE", 1188, 820)
    s.add_wire(1120, 480, 1140, 480, "NON3", 1100, 460)
    s.add_wire(1120, 520, 1140, 520, "INV3", 1100, 530)
    s.add_wire(1240, 500, 1340, 500, "U3_OUT", 1265, 480)

    # Helper to instantiate one complete switched Diff-Amp resistor/capacitor ratio bank!
    # Vertical slice per mode: G10 at y0=120, G100 at y0=430, G1000 at y0=740
    modes = [
        ("G10",   120, "2 kOhm",   "1 kOhm", "18 pF",  "CTL_G10"),
        ("G100",  430, "1 kOhm",   "5 kOhm", "4.7 pF", "CTL_G100"),
        ("G1000", 740, "500 Ohm",  "5 kOhm", "4.7 pF", "CTL_G1000"),
    ]
    for mtag, y0, r_in, r_f, c_f, ctl in modes:
        s.add_text(220, y0, 9, "#6d28d9", f"Branch {mtag}: Rin={r_in}, Rf={r_f}, Cf={c_f} (Switched by {ctl})")
        # Non-inverting leg at y_p = y0 + 70
        yp = y0 + 70
        # K_in_p at (330, yp+30): ContA=(360,yp)=VO1_sw -> ContB=(360,yp+60) unused? No! Put VO1 at ContA=(360,yp), switched into Rin at ContB=(360,yp+60)? No: both Rin and switches stay inline if ContA=(x+30, y_c-30) and ContB=(x+30, y_c+30)!
        # Let's keep top path along y=yp+30? Even cleaner:
        # K_in_p at x=330, cy=yp: Coil+=(300, yp-30)=ctl, Coil-=(300, yp+30)=GND, ContA=(360, yp-30)=VO1, ContB=(360, yp+30)=INP_A
        s.add_relay(f"S_{mtag}_INP", 330, yp, "80 mOhm", "100 GOhm", tx=-28, ty=-50)
        s.add_wire(300, yp - 40, 300, yp - 30, ctl, 270, yp - 52)
        s.add_gnd(300, yp + 40); s.add_wire(300, yp + 30, 300, yp + 40)
        s.add_wire(360, yp - 40, 360, yp - 30, "VO1", 345, yp - 56)

        # Rin2 horizontal at y = yp + 30, x = 480
        s.add_r(f"Rin2_{mtag}", 480, yp + 30, r_in, rot=0, tx=-24, ty=14)
        s.add_wire(360, yp + 30, 450, yp + 30)
        s.add_wire(510, yp + 30, 620, yp + 30)

        # Rf2 || Cf2 to REF_BUF
        s.add_r(f"Rf2_{mtag}", 700, yp + 30, r_f, rot=0, tx=-22, ty=14)
        s.add_c(f"Cf2_{mtag}", 700, yp - 30, c_f, rot=0, tx=-22, ty=-42)
        s.add_wire(620, yp + 30, 670, yp + 30)
        s.add_wire(620, yp - 30, 620, yp + 30)
        s.add_wire(620, yp - 30, 670, yp - 30)
        s.add_wire(730, yp - 30, 780, yp - 30)
        s.add_wire(730, yp + 30, 780, yp + 30)
        s.add_wire(780, yp - 30, 780, yp + 30)
        s.add_wire(780, yp + 30, 820, yp + 30, "REF_BUF", 785, yp + 10)

        # S_sum_p connects junction (620, yp+30) -> NON3
        s.add_relay(f"S_{mtag}_NON", 930, yp, "80 mOhm", "100 GOhm", tx=-28, ty=-50)
        s.add_wire(900, yp - 40, 900, yp - 30, ctl, 870, yp - 52)
        s.add_gnd(900, yp + 40); s.add_wire(900, yp + 30, 900, yp + 40)
        s.add_wire(620, yp + 30, 620, yp + 60)
        s.add_wire(620, yp + 60, 960, yp + 60)
        s.add_wire(960, yp + 30, 960, yp + 60)  # ContB = junction
        s.add_wire(960, yp - 40, 960, yp - 30, "NON3", 945, yp - 56)  # ContA = NON3

        # Inverting leg at y_n = y0 + 210
        yn = y0 + 210
        s.add_relay(f"S_{mtag}_INN", 330, yn, "80 mOhm", "100 GOhm", tx=-28, ty=-50)
        s.add_wire(300, yn - 40, 300, yn - 30, ctl, 270, yn - 52)
        s.add_gnd(300, yn + 40); s.add_wire(300, yn + 30, 300, yn + 40)
        s.add_wire(360, yn - 40, 360, yn - 30, "VO2", 345, yn - 56)

        s.add_r(f"Rin1_{mtag}", 480, yn + 30, r_in, rot=0, tx=-24, ty=14)
        s.add_wire(360, yn + 30, 450, yn + 30)
        s.add_wire(510, yn + 30, 620, yn + 30)

        s.add_r(f"Rf1_{mtag}", 700, yn + 30, r_f, rot=0, tx=-22, ty=14)
        s.add_c(f"Cf1_{mtag}", 700, yn - 30, c_f, rot=0, tx=-22, ty=-42)
        s.add_wire(620, yn + 30, 670, yn + 30)
        s.add_wire(620, yn - 30, 620, yn + 30)
        s.add_wire(620, yn - 30, 670, yn - 30)
        s.add_wire(730, yn - 30, 780, yn - 30)
        s.add_wire(730, yn + 30, 780, yn + 30)
        s.add_wire(780, yn - 30, 780, yn + 30)
        s.add_wire(780, yn + 30, 820, yn + 30, "U3_OUT", 785, yn + 10)

        s.add_relay(f"S_{mtag}_INV", 930, yn, "80 mOhm", "100 GOhm", tx=-28, ty=-50)
        s.add_wire(900, yn - 40, 900, yn - 30, ctl, 870, yn - 52)
        s.add_gnd(900, yn + 40); s.add_wire(900, yn + 30, 900, yn + 40)
        s.add_wire(620, yn + 30, 620, yn + 60)
        s.add_wire(620, yn + 60, 960, yn + 60)
        s.add_wire(960, yn + 30, 960, yn + 60)  # ContB = junction
        s.add_wire(960, yn - 40, 960, yn - 30, "INV3", 945, yn - 56)  # ContA = INV3

    return s.save(os.path.join(SUB_DIR, "AFE_Stage2_Switched_DiffAmp.sch"))


# =============================================================================
# 4. SUBSYSTEM: STAGE 3 OUTPUT BUFFER (U4 OPA828 DUAL-FB + 15 OHM ISO)
# =============================================================================
def build_stage3_buffer():
    s = SchDoc(
        "AFE_Stage3_OPA828_Buffer.sch",
        "Subsystem 4: Stage 3 Composite Output Buffer (U4 OPA828 Dual-Feedback + 15 Ohm R_out_iso)",
        view=(0, 0, 1000, 600, 0.9), is_sub=True,
    )
    s.build_box_symbol(180, 140, [
        (-110,   0, 1, 0,   "U3_OUT", "L"),
        (   0, -90, 2, 270, "VCC",    "T"),
        (   0,  90, 3, 90,  "VEE",    "B"),
        ( 110, -20, 4, 180, "VOUT",   "R"),
        ( 110,  20, 5, 180, "U4_OUT", "R"),
    ], ["STAGE 3: OPA828", "OUTPUT BUFFER"], id_prefix="STG3", color="#b45309")

    s.add_box(40, 40, 760, 500, "STAGE 3: OPA828 COMPOSITE BUFFER + 15 OHM ISOLATION", "#b45309")
    s.add_port("U3_OUT", 1, 100, 240, rot=0, tx=-62, ty=-10)
    s.add_port("VCC",    2, 420,  80, rot=3, tx=12,  ty=-16)
    s.add_port("VEE",    3, 420, 500, rot=1, tx=12,  ty=4)
    s.add_port("VOUT",   4, 720, 260, rot=2, tx=14,  ty=-10)
    s.add_port("U4_OUT", 5, 720, 320, rot=2, tx=14,  ty=-10)

    s.add_r("R_u4_pre", 200, 240, "1.5 kOhm", rot=0, tx=-28, ty=-46)
    s.add_wire(100, 240, 170, 240)
    s.add_wire(230, 240, 290, 240, "U4_INP", 245, 218)
    s.add_wire(290, 240, 380, 240)
    s.add_c("C_u4_pre", 290, 320, "22 pF", rot=1, tx=-58, ty=-20)
    s.add_wire(290, 240, 290, 290)
    s.add_gnd(290, 370); s.add_wire(290, 350, 290, 370)

    s.add_opamp("U4", 420, 260, "../lib/OPAx828_wrap.sch", tx=-52, ty=-56)
    s.add_wire(420, 80, 420, 200, "VCC", 428, 120)
    s.add_wire(420, 320, 420, 500, "VEE", 428, 420)

    s.add_wire(480, 260, 540, 260, "U4_OUT", 482, 238)
    s.add_wire(540, 260, 540, 320)
    s.add_wire(540, 320, 720, 320)

    s.add_r("R_out_iso", 610, 260, "15 Ohm", rot=0, tx=-24, ty=-46)
    s.add_wire(540, 260, 580, 260)
    s.add_wire(640, 260, 680, 260, "VOUT", 645, 238)
    s.add_wire(680, 260, 720, 260)

    # Dual feedback around U4
    s.add_wire(360, 280, 380, 280, "U4_INN", 340, 294)
    s.add_wire(360, 280, 360, 380)
    s.add_wire(360, 380, 360, 450)
    s.add_c("C_u4_fb", 440, 380, "22 pF", rot=0, tx=-24, ty=-44)
    s.add_wire(360, 380, 410, 380)
    s.add_wire(470, 380, 540, 380)
    s.add_wire(540, 320, 540, 380)

    s.add_r("R_u4_fb", 440, 450, "1.5 kOhm", rot=0, tx=-26, ty=-44)
    s.add_wire(360, 450, 410, 450)
    s.add_wire(470, 450, 680, 450)
    s.add_wire(680, 260, 680, 450)
    return s.save(os.path.join(SUB_DIR, "AFE_Stage3_OPA828_Buffer.sch"))


# =============================================================================
# 5. SUBSYSTEM: ACTIVE TRIAXIAL GUARD DRIVER (X_GUARD OPA211)
# =============================================================================
def build_active_guard():
    s = SchDoc(
        "AFE_Active_Guard.sch",
        "Subsystem 5: Active Triaxial Common-Mode Guard Driver (X_GUARD OPA211)",
        view=(0, 0, 1000, 600, 0.9), is_sub=True,
    )
    s.build_box_symbol(180, 140, [
        (-110, -30, 1, 0,   "VO1",  "L"),
        (-110,  30, 2, 0,   "VO2",  "L"),
        (   0, -90, 3, 270, "VCC",  "T"),
        (   0,  90, 4, 90,  "VEE",  "B"),
        ( 110,   0, 5, 180, "SHLD", "R"),
    ], ["ACTIVE TRIAXIAL", "CM GUARD (OPA211)"], id_prefix="GRD", color="#0369a1")

    s.add_box(40, 40, 740, 480, "ACTIVE TRIAXIAL GUARD DRIVER (VO1+VO2)/2 -> 47 OHM -> SHLD", "#0369a1")
    s.add_port("VO1",  1, 100, 200, rot=0, tx=-46, ty=-10)
    s.add_port("VO2",  2, 100, 300, rot=0, tx=-46, ty=-10)
    s.add_port("VCC",  3, 440,  80, rot=3, tx=12,  ty=-16)
    s.add_port("VEE",  4, 440, 480, rot=1, tx=12,  ty=4)
    s.add_port("SHLD", 5, 720, 270, rot=2, tx=14,  ty=-10)

    s.add_r("R_sum1", 180, 200, "10 kOhm", rot=0, tx=-24, ty=-44)
    s.add_wire(100, 200, 150, 200)
    s.add_r("R_sum2", 180, 300, "10 kOhm", rot=0, tx=-24, ty=16)
    s.add_wire(100, 300, 150, 300)
    s.add_wire(210, 200, 260, 200)
    s.add_wire(210, 300, 260, 300)
    s.add_wire(260, 200, 260, 250)
    s.add_wire(260, 250, 260, 300)
    s.add_wire(260, 250, 400, 250)
    s.add_c("C_gbw", 310, 340, "470 pF", rot=1, tx=-62, ty=-20)
    s.add_wire(310, 250, 310, 310)
    s.add_gnd(310, 390); s.add_wire(310, 370, 310, 390)

    s.add_opamp("X_GUARD", 440, 270, "../lib/OPAx211_wrap.sch", tx=-64, ty=-56)
    s.add_wire(440, 80, 440, 210, "VCC", 448, 130)
    s.add_wire(440, 330, 440, 480, "VEE", 448, 410)

    s.add_r("R_gfb", 440, 400, "100 Ohm", rot=0, tx=-24, ty=-38)
    s.add_wire(370, 290, 400, 290)
    s.add_wire(370, 290, 370, 400)
    s.add_wire(370, 400, 410, 400)
    s.add_wire(470, 400, 520, 400)
    s.add_wire(520, 270, 520, 400)
    s.add_wire(500, 270, 520, 270)

    s.add_r("R_giso", 580, 270, "47 Ohm", rot=0, tx=-24, ty=-44)
    s.add_wire(520, 270, 550, 270)
    s.add_wire(610, 270, 720, 270, "SHLD", 635, 248)
    s.add_c("C_sh_gnd", 670, 340, "100 pF", rot=1, tx=14, ty=-20)
    s.add_wire(670, 270, 670, 310)
    s.add_gnd(670, 390); s.add_wire(670, 370, 670, 390)
    return s.save(os.path.join(SUB_DIR, "AFE_Active_Guard.sch"))


# =============================================================================
# 6. SUBSYSTEM: BIPOLAR OFFSET CALIBRATION & PRECISION REFERENCE (AD5542A/ADR4525B/OPA189)
# =============================================================================
def build_offset_calibration():
    s = SchDoc(
        "AFE_Offset_Calibration.sch",
        "Subsystem 6: ADR4525B +2.5V Reference, AD5542A Bipolar Offset DAC & Task 04 REF_BUF ECO",
        view=(0, 0, 2000, 650, 0.65), is_sub=True,
    )
    s.build_box_symbol(200, 140, [
        (-120,   0, 1, 0,   "DAC_IN",  "L"),
        ( -40, -90, 2, 270, "VCC",     "T"),
        (  40, -90, 3, 270, "V5P0",    "T"),
        (   0,  90, 4, 90,  "VEE",     "B"),
        ( 120,   0, 5, 180, "REF_BUF", "R"),
    ], ["OFFSET CAL DAC", "ADR4525B/AD5542A"], id_prefix="CAL", color="#0f766e")

    s.add_box(40, 40, 1860, 520, "OFFSET CALIBRATION: ADR4525B (+2.5V Ref), AD5542A R-2R + OPA189 Bipolar (+/-312.5mV) & Task 04 Dual-FB ECO", "#0f766e")

    s.add_port("DAC_IN",  1, 560, 170, rot=0, tx=-64, ty=-10)
    s.add_port("VCC",     2, 320,  80, rot=3, tx=12,  ty=-16)
    s.add_port("V5P0",    3, 100, 100, rot=3, tx=12,  ty=-16)
    s.add_port("VEE",     4, 320, 480, rot=1, tx=12,  ty=4)
    s.add_port("REF_BUF", 5, 1860,190, rot=2, tx=14,  ty=-10)

    # Isolated +5.0V supply quiescent load representing ADR4525B + AD5542A (~1.5 mA)
    s.add_r("R_v5_load", 100, 200, "3.33 kOhm", rot=1, tx=14, ty=-20)
    s.add_wire(100, 100, 100, 170)
    s.add_gnd(100, 260); s.add_wire(100, 230, 100, 260)
    s.add_text(60, 280, 8, "#475569", "AD5542A+ADR4525B +5V Load (~1.5 mA)")

    # ADR4525B +2.5V Behavioral Reference + 160 nV/rtHz noise resistor -> U_REFBUF
    s.add_vdc("V_ADR4525B", 180, 220, "2.5 V", tx=-64, ty=-24)
    s.add_gnd(180, 270); s.add_wire(180, 250, 180, 270)
    s.add_wire(180, 170, 180, 190)
    s.add_r("R_adr_ns", 240, 170, "1.5446 MOhm", rot=0, tx=-36, ty=-46)
    s.add_wire(180, 170, 210, 170)
    s.add_wire(270, 170, 360, 170)

    s.add_opamp("U_REFBUF", 400, 190, "../lib/OPAx189_wrap.sch", tx=-62, ty=-56)
    s.add_wire(320, 80, 400, 80); s.add_wire(400, 80, 400, 130, "VCC", 408, 100)
    s.add_wire(320, 480, 400, 480); s.add_wire(400, 250, 400, 480, "VEE", 408, 360)
    s.add_wire(460, 190, 500, 190, "VREF_BUF", 462, 168)
    s.add_wire(340, 210, 360, 210)
    s.add_wire(340, 210, 340, 300)
    s.add_wire(340, 300, 500, 300)
    s.add_wire(500, 190, 500, 300)

    # AD5542A R-2R + Bipolar Inverter U_BIP (V_BIP = 2*DAC_IN - VREF_BUF = +/-2.5 V)
    s.add_r("R_dac_r2r", 640, 170, "6.25 kOhm", rot=0, tx=-30, ty=-46)
    s.add_wire(560, 170, 610, 170)
    s.add_wire(670, 170, 760, 170)

    s.add_wire(560, 280, 610, 280, "VREF_BUF", 550, 258)
    s.add_r("R_inv10k", 640, 280, "10 kOhm", rot=0, tx=-26, ty=-46)
    s.add_wire(670, 280, 730, 280)
    s.add_wire(730, 210, 730, 280)
    s.add_wire(730, 210, 760, 210)

    s.add_opamp("U_BIP", 800, 190, "../lib/OPAx189_wrap.sch", tx=-56, ty=-56)
    s.add_wire(860, 190, 910, 190, "V_BIP", 872, 168)
    s.add_wire(910, 190, 960, 190)
    s.add_r("R_fb10k", 800, 330, "10 kOhm", rot=0, tx=-26, ty=-44)
    s.add_wire(730, 280, 730, 330)
    s.add_wire(730, 330, 770, 330)
    s.add_wire(830, 330, 910, 330)
    s.add_wire(910, 190, 910, 330)

    # 8:1 Divider -> +/-312.5 mV + 10k/1uF LPF
    s.add_r("R_div1", 990, 190, "7 kOhm", rot=0, tx=-24, ty=-46)
    s.add_wire(1020, 190, 1070, 190)
    s.add_r("R_div2", 1070, 250, "1 kOhm", rot=1, tx=14, ty=-20)
    s.add_wire(1070, 190, 1070, 220)
    s.add_gnd(1070, 300); s.add_wire(1070, 280, 1070, 300)

    s.add_r("R_lpf", 1150, 190, "10 kOhm", rot=0, tx=-24, ty=-46)
    s.add_wire(1070, 190, 1120, 190)
    s.add_wire(1180, 190, 1240, 190)
    s.add_c("C_lpf", 1240, 250, "1 uF", rot=1, tx=14, ty=-20)
    s.add_wire(1240, 190, 1240, 220)
    s.add_gnd(1240, 300); s.add_wire(1240, 280, 1240, 300)

    # U_CAL OPA189 + Task 04 1 MHz CMRR ECO (4.7R + 1k/47nF Dual-FB + 22uF||100nF)
    s.add_wire(1240, 190, 1320, 190)
    s.add_wire(1320, 170, 1320, 190)
    s.add_wire(1320, 170, 1390, 170)
    s.add_opamp("U_CAL", 1430, 190, "../lib/OPAx189_wrap.sch", tx=-56, ty=-56)

    s.add_wire(1350, 210, 1390, 210, "CAL_INV", 1340, 222)
    s.add_wire(1490, 190, 1530, 190, "CAL_DRV", 1485, 168)
    s.add_r("R_cal_iso", 1590, 190, "4.7 Ohm", rot=0, tx=-26, ty=-46)
    s.add_wire(1530, 190, 1560, 190)
    s.add_wire(1620, 190, 1700, 190, "REF_BUF", 1635, 168)
    s.add_wire(1700, 190, 1860, 190)

    s.add_wire(1350, 210, 1350, 310)
    s.add_wire(1350, 310, 1350, 380)
    s.add_c("C_cal_fb", 1440, 310, "47 nF", rot=0, tx=-22, ty=-44)
    s.add_wire(1350, 310, 1410, 310)
    s.add_wire(1470, 310, 1530, 310)
    s.add_wire(1530, 190, 1530, 310)

    s.add_r("R_cal_fb", 1440, 380, "1 kOhm", rot=0, tx=-24, ty=-44)
    s.add_wire(1350, 380, 1410, 380)
    s.add_wire(1470, 380, 1700, 380)
    s.add_wire(1700, 190, 1700, 380)

    s.add_c("C_ref_byp1", 1740, 260, "22 uF", rot=1, tx=14, ty=-20)
    s.add_wire(1740, 190, 1740, 230)
    s.add_gnd(1740, 310); s.add_wire(1740, 290, 1740, 310)

    s.add_c("C_ref_byp2", 1820, 260, "100 nF", rot=1, tx=14, ty=-20)
    s.add_wire(1820, 190, 1820, 230)
    s.add_gnd(1820, 310); s.add_wire(1820, 290, 1820, 310)

    s.add_text(560, 490, 8, "#0f766e", "Bipolar Cal Range: +/-312.5 mV @ U3 REF_BUF (9.537 uV/LSB) | LPF fp=14.63 Hz | ADR4525B/AD5542A Behavioral Models")
    return s.save(os.path.join(SUB_DIR, "AFE_Offset_Calibration.sch"))


# =============================================================================
# 7. SUBSYSTEM: POWER MANAGEMENT (LT3045/LT3094 BEHAVIORAL LDO + STAR PDN)
# =============================================================================
def build_power_management():
    s = SchDoc(
        "AFE_Power_Management.sch",
        "Subsystem 7: +/-14.5V (LT3045/LT3094) + +5.0V Power Management & Star RC PDN Dampers",
        view=(0, 0, 1200, 800, 0.75), is_sub=True,
    )
    s.build_box_symbol(180, 140, [
        (-110, -40, 1, 0,   "VIN_P", "L"),
        (-110,   0, 2, 0,   "VIN_N", "L"),
        (-110,  40, 3, 0,   "VIN_5", "L"),
        ( 110, -40, 4, 180, "VCC",   "R"),
        ( 110,   0, 5, 180, "VEE",   "R"),
        ( 110,  40, 6, 180, "V5P0",  "R"),
    ], ["POWER MGMT", "LT3045 / LT3094"], id_prefix="PWR", color="#991b1b")

    s.add_box(40, 40, 1080, 740, "POWER SUBSYSTEM: LT3045 (+14.5V), LT3094 (-14.5V), +5.0V ISOLATED LDO & STAR RC DAMPERS [BEHAVIORAL LDO MODELS]", "#991b1b")

    s.add_port("VIN_P", 1, 100, 140, rot=0, tx=-58, ty=-10)
    s.add_port("VIN_N", 2, 100, 380, rot=0, tx=-58, ty=-10)
    s.add_port("VIN_5", 3, 100, 620, rot=0, tx=-58, ty=-10)
    s.add_port("VCC",   4, 1040, 140, rot=2, tx=14, ty=-10)
    s.add_port("VEE",   5, 1040, 380, rot=2, tx=14, ty=-10)
    s.add_port("V5P0",  6, 1040, 620, rot=2, tx=14, ty=-10)

    # +17.5V -> LT3045 Behavioral (+14.5V) -> Bulk + 1R/2.2uF Star RC + 100nF || 10nF -> VCC
    s.add_r("R_in_p", 200, 200, "10 kOhm", rot=1, tx=14, ty=-20)
    s.add_wire(100, 140, 200, 140)
    s.add_wire(200, 140, 200, 170)
    s.add_gnd(200, 250); s.add_wire(200, 230, 200, 250)

    s.add_vdc("V_LT3045_P", 420, 200, "14.5 V", tx=16, ty=-24)
    s.add_gnd(420, 260); s.add_wire(420, 230, 420, 260)
    s.add_wire(420, 140, 420, 170)
    s.add_r("R_imon_p", 520, 140, "1 mOhm", rot=0, tx=-24, ty=-46)
    s.add_wire(420, 140, 490, 140)
    s.add_wire(550, 140, 1040, 140, "VCC", 560, 120)

    s.add_c("C_blk_p", 640, 200, "15 uF", rot=1, tx=14, ty=-20)
    s.add_wire(640, 140, 640, 170); s.add_gnd(640, 250); s.add_wire(640, 230, 640, 250)

    s.add_c("C_star_p", 740, 190, "2.2 uF", rot=1, tx=14, ty=-20)
    s.add_r("R_star_p", 740, 270, "1 Ohm", rot=1, tx=14, ty=-20)
    s.add_wire(740, 140, 740, 160); s.add_wire(740, 220, 740, 240); s.add_gnd(740, 320); s.add_wire(740, 300, 740, 320)

    s.add_c("C_byp_p1", 860, 200, "100 nF", rot=1, tx=14, ty=-20)
    s.add_wire(860, 140, 860, 170); s.add_gnd(860, 250); s.add_wire(860, 230, 860, 250)
    s.add_c("C_byp_p2", 960, 200, "10 nF", rot=1, tx=14, ty=-20)
    s.add_wire(960, 140, 960, 170); s.add_gnd(960, 250); s.add_wire(960, 230, 960, 250)

    # -17.5V -> LT3094 Behavioral (-14.5V) -> Bulk + Star RC + Ceramic -> VEE
    s.add_r("R_in_n", 200, 440, "10 kOhm", rot=1, tx=14, ty=-20)
    s.add_wire(100, 380, 200, 380)
    s.add_wire(200, 380, 200, 410); s.add_gnd(200, 490); s.add_wire(200, 470, 200, 490)

    s.add_vdc("V_LT3094_N", 420, 440, "-14.5 V", tx=16, ty=-24)
    s.add_gnd(420, 500); s.add_wire(420, 470, 420, 500)
    s.add_wire(420, 380, 420, 410)
    s.add_r("R_imon_n", 520, 380, "1 mOhm", rot=0, tx=-24, ty=-46)
    s.add_wire(420, 380, 490, 380)
    s.add_wire(550, 380, 1040, 380, "VEE", 560, 360)

    s.add_c("C_blk_n", 640, 440, "15 uF", rot=1, tx=14, ty=-20)
    s.add_wire(640, 380, 640, 410); s.add_gnd(640, 490); s.add_wire(640, 470, 640, 490)

    s.add_c("C_star_n", 740, 430, "2.2 uF", rot=1, tx=14, ty=-20)
    s.add_r("R_star_n", 740, 510, "1 Ohm", rot=1, tx=14, ty=-20)
    s.add_wire(740, 380, 740, 400); s.add_wire(740, 460, 740, 480); s.add_gnd(740, 560); s.add_wire(740, 540, 740, 560)

    s.add_c("C_byp_n1", 860, 440, "100 nF", rot=1, tx=14, ty=-20)
    s.add_wire(860, 380, 860, 410); s.add_gnd(860, 490); s.add_wire(860, 470, 860, 490)
    s.add_c("C_byp_n2", 960, 440, "10 nF", rot=1, tx=14, ty=-20)
    s.add_wire(960, 380, 960, 410); s.add_gnd(960, 490); s.add_wire(960, 470, 960, 490)

    # +7.5V -> LT3045 Behavioral (+5.0V DAC/Ref)
    s.add_r("R_in_5", 200, 680, "10 kOhm", rot=1, tx=14, ty=-20)
    s.add_wire(100, 620, 200, 620)
    s.add_wire(200, 620, 200, 650); s.add_gnd(200, 730); s.add_wire(200, 710, 200, 730)

    s.add_vdc("V_LT3045_5V", 420, 680, "5.0 V", tx=16, ty=-24)
    s.add_gnd(420, 740); s.add_wire(420, 710, 420, 740)
    s.add_wire(420, 620, 420, 650)
    s.add_wire(420, 620, 1040, 620, "V5P0", 560, 600)
    s.add_c("C_blk_5v", 640, 680, "10 uF", rot=1, tx=14, ty=-20)
    s.add_wire(640, 620, 640, 650); s.add_gnd(640, 730); s.add_wire(640, 710, 640, 730)
    s.add_c("C_byp_5v", 860, 680, "100 nF", rot=1, tx=14, ty=-20)
    s.add_wire(860, 620, 860, 650); s.add_gnd(860, 730); s.add_wire(860, 710, 860, 730)

    s.add_text(60, 760, 8, "#991b1b", "Behavioral LDO sources (no LT3045/LT3094 vendor ngspice models); PDN Star RC dampers & bypass caps physically modeled.")
    return s.save(os.path.join(SUB_DIR, "AFE_Power_Management.sch"))


# =============================================================================
# 8. TOP-LEVEL COMPLETE UNIFIED SCHEMATIC: AFE_PRD_001_Rev1_Total.sch
# =============================================================================
def build_top_unified(mode_default="G10"):
    cfg = {
        "G10":   ("5 V", "0 V", "0 V", "100 mV", 0.0, 10.0, 30.0),
        "G100":  ("0 V", "5 V", "0 V", "10 mV",  20.0, 10.0, 50.0),
        "G1000": ("0 V", "0 V", "5 V", "1 mV",   40.0, 10.0, 70.0),
    }[mode_default]
    g10_v, g100_v, g1000_v, vac_amp, ymin, ystep, ymax = cfg

    t = SchDoc(
        "AFE_PRD_001_Rev1_Total.sch",
        "AFE-PRD-001 Rev 1 Unified Hardware Architecture (Option B + Task 04 ECOs)",
        "Signal Flow: Differential Source (50 Ohm/pin) -> Protection/RFI -> Stage 1 Kelvin INA -> Stage 2 Switched Subtractor -> Stage 3 OPA828 Buffer -> Load",
        f"Active Config: {mode_default} (Switch-Selectable) | +/-14.5V & +5.0V | Qucs-S 26.1.1",
        view=(-20, -20, 2600, 1540, 0.48), is_sub=False,
    )

    # ROW 1 (y=115..420): POWER MANAGEMENT, OFFSET CALIBRATION, MODE SELECTION CONTROL
    t.add_box(40, 115, 760, 310, "1. POWER MANAGEMENT SUBSYSTEM (LT3045/LT3094 +/-14.5V + +5.0V)", "#991b1b")
    t.add_vdc("VIN_POS", 110, 190, "17.5 V", tx=16, ty=-20)
    t.add_gnd(110, 230); t.add_wire(110, 220, 110, 230)
    t.add_vdc("VIN_NEG", 210, 280, "-17.5 V", tx=16, ty=-20)
    t.add_gnd(210, 320); t.add_wire(210, 310, 210, 320)
    t.add_vdc("VIN_5V",  110, 350, "7.5 V", tx=16, ty=-20)
    t.add_gnd(110, 390); t.add_wire(110, 380, 110, 390)

    t.add_sub("X_PWR", 460, 260, "subsystems/AFE_Power_Management.sch", tx=-85, ty=-105)
    t.add_wire(110, 160, 310, 160); t.add_wire(310, 160, 310, 220); t.add_wire(310, 220, 350, 220)
    t.add_wire(210, 250, 290, 250); t.add_wire(290, 250, 290, 260); t.add_wire(290, 260, 350, 260)
    t.add_wire(110, 320, 310, 320); t.add_wire(310, 300, 310, 320); t.add_wire(310, 300, 350, 300)

    # Power Rail Named Buses
    t.add_wire(570, 220, 740, 220, "VCC",  660, 200)
    t.add_wire(570, 260, 740, 260, "VEE",  660, 240)
    t.add_wire(570, 300, 740, 300, "V5P0", 660, 280)

    t.add_box(830, 115, 760, 310, "2. GAIN MODE & CALIBRATION CONTROL LOGIC (SET 5V ACTIVE / 0V OFF)", "#475569")
    t.add_vdc("V_CTL_G10",   900, 220, g10_v,   tx=14, ty=-22); t.add_gnd(900, 260); t.add_wire(900, 250, 900, 260)
    t.add_wire(900, 170, 900, 190, "CTL_G10", 870, 152)

    t.add_vdc("V_CTL_G100",  1050, 220, g100_v, tx=14, ty=-22); t.add_gnd(1050, 260); t.add_wire(1050, 250, 1050, 260)
    t.add_wire(1050, 170, 1050, 190, "CTL_G100", 1018, 152)

    t.add_vdc("V_CTL_G1000", 1210, 220, g1000_v,tx=14, ty=-22); t.add_gnd(1210, 260); t.add_wire(1210, 250, 1210, 260)
    t.add_wire(1210, 170, 1210, 190, "CTL_G1000", 1175, 152)

    t.add_vdc("V_CTL_ZERO",  1390, 220, "0 V",  tx=14, ty=-22); t.add_gnd(1390, 260); t.add_wire(1390, 250, 1390, 260)
    t.add_wire(1390, 170, 1390, 190, "CTL_ZERO", 1358, 152)

    t.add_vdc("V_DAC_CODE",  1390, 340, "1.25 V", tx=14, ty=-22); t.add_gnd(1390, 380); t.add_wire(1390, 370, 1390, 380)
    t.add_wire(1390, 290, 1390, 310, "DAC_IN", 1360, 276)
    t.add_text(855, 360, 8, "#334155", "Modes: G10=(5,0,0) | G100=(0,5,0) | G1000=(0,0,5) | DAC_IN=1.25V => 0mV Cal Offset")

    t.add_box(1620, 115, 780, 310, "3. BIPOLAR OFFSET CALIBRATION & PRECISION REF (ADR4525B/AD5542A)", "#0f766e")
    t.add_sub("X_CAL", 1980, 260, "subsystems/AFE_Offset_Calibration.sch", tx=-85, ty=-105)
    t.add_wire(1820, 260, 1860, 260, "DAC_IN", 1765, 242)
    t.add_wire(1940, 150, 1940, 170, "VCC",    1920, 136)
    t.add_wire(2020, 150, 2020, 170, "V5P0",   2010, 136)
    t.add_wire(1980, 350, 1980, 370, "VEE",    1990, 355)
    t.add_wire(2100, 260, 2240, 260, "REF_BUF",2135, 240)

    # ROW 2 (y=450..970): MAIN LEFT-TO-RIGHT SIGNAL PATH
    # 4. Differential Source
    t.add_box(40, 450, 460, 520, "4. DIFFERENTIAL SOURCE (50 Ohm/pin)", "#334155")
    t.add_vac("Vdm", 100, 710, vac_amp, freq="10 kHz", tx=14, ty=-24)
    t.add_gnd(100, 760); t.add_wire(100, 740, 100, 760)
    t.add_wire(100, 620, 100, 680, "DM_SRC", 56, 640)
    t.add_wire(100, 620, 200, 620)
    t.add_wire(100, 680, 100, 820); t.add_wire(100, 820, 200, 820)

    t.add_vcvs("Ep", 230, 650, "0.5", tx=-24, ty=36)
    t.add_gnd(200, 710); t.add_wire(200, 680, 200, 710)
    t.add_gnd(260, 710); t.add_wire(260, 680, 260, 710)

    t.add_vcvs("En", 230, 850, "-0.5", tx=-24, ty=36)
    t.add_gnd(200, 910); t.add_wire(200, 880, 200, 910)
    t.add_gnd(260, 910); t.add_wire(260, 880, 260, 910)

    t.add_r("Rs_p", 360, 620, "50 Ohm", rot=0, tx=-24, ty=-46)
    t.add_wire(260, 620, 330, 620)
    t.add_wire(390, 620, 520, 620, "INP", 445, 600)

    t.add_r("Rs_n", 360, 820, "50 Ohm", rot=0, tx=-24, ty=16)
    t.add_wire(260, 820, 330, 820)
    t.add_wire(390, 820, 520, 820, "INN", 445, 800)

    # 5. Protection & RFI Subsystem (center at (680, 700): left ports x=570 -> y=660,740,700)
    t.add_box(520, 450, 380, 520, "5. INPUT PROTECTION & RFI", "#0f766e")
    t.add_sub("X_INP", 700, 680, "subsystems/AFE_Input_Protection_RFI.sch", tx=-85, ty=-105)
    t.add_wire(520, 620, 550, 620); t.add_wire(550, 620, 550, 640); t.add_wire(550, 640, 590, 640)
    t.add_wire(520, 820, 550, 820); t.add_wire(550, 720, 550, 820); t.add_wire(550, 720, 590, 720)
    t.add_wire(540, 680, 590, 680, "CTL_ZERO", 525, 666)
    t.add_wire(660, 560, 660, 590, "VCC",  640, 546)
    t.add_wire(740, 560, 740, 590, "SHLD", 730, 546)
    t.add_wire(700, 770, 700, 800, "VEE",  708, 782)
    t.add_wire(810, 640, 920, 640, "INP_F", 845, 620)
    t.add_wire(810, 720, 920, 720, "INN_F", 845, 700)

    # 6. Stage 1 INA Subsystem (center at (1080, 680): left x=960)
    t.add_box(920, 450, 360, 520, "6. STAGE 1: KELVIN INA", "#1d4ed8")
    t.add_sub("X_STG1", 1100, 680, "subsystems/AFE_Stage1_Kelvin_INA.sch", tx=-95, ty=-120)
    t.add_wire(920, 640, 980, 640)
    t.add_wire(920, 720, 980, 720)
    t.add_wire(1100, 550, 1100, 580, "VCC", 1108, 555)
    t.add_wire(1040, 780, 1040, 820, "VEE", 1018, 825)
    t.add_wire(1080, 780, 1080, 850, "CTL_G10",  1040, 854)
    t.add_wire(1120, 780, 1120, 890, "CTL_G100", 1090, 894)
    t.add_wire(1160, 780, 1160, 930, "CTL_G1000",1140, 934)
    t.add_wire(1220, 640, 1300, 640, "VO1", 1255, 620)
    t.add_wire(1220, 720, 1300, 720, "VO2", 1255, 700)

    # 7. Stage 2 Subtractor Subsystem (center at (1480, 680))
    t.add_box(1300, 450, 380, 520, "7. STAGE 2: DIFF-TO-SE", "#7c3aed")
    t.add_sub("X_STG2", 1490, 680, "subsystems/AFE_Stage2_Switched_DiffAmp.sch", tx=-95, ty=-120)
    t.add_wire(1300, 640, 1370, 640)
    t.add_wire(1320, 680, 1370, 680, "REF_BUF", 1310, 666)
    t.add_wire(1300, 720, 1370, 720)
    t.add_wire(1490, 550, 1490, 580, "VCC", 1498, 555)
    t.add_wire(1430, 780, 1430, 820, "VEE", 1408, 825)
    t.add_wire(1470, 780, 1470, 850, "CTL_G10",  1430, 854)
    t.add_wire(1510, 780, 1510, 890, "CTL_G100", 1480, 894)
    t.add_wire(1550, 780, 1550, 930, "CTL_G1000",1530, 934)
    t.add_wire(1610, 680, 1700, 680, "U3_OUT", 1630, 660)

    # 8. Stage 3 Output Buffer & Load (center at (1860, 680))
    t.add_box(1700, 450, 700, 520, "8. STAGE 3: OPA828 OUTPUT BUFFER, ISOLATION & LOAD", "#b45309")
    t.add_sub("X_STG3", 1880, 680, "subsystems/AFE_Stage3_OPA828_Buffer.sch", tx=-85, ty=-105)
    t.add_wire(1700, 680, 1770, 680)
    t.add_wire(1880, 550, 1880, 590, "VCC", 1888, 560)
    t.add_wire(1880, 770, 1880, 800, "VEE", 1888, 782)
    t.add_wire(1990, 660, 2140, 660, "VOUT", 2040, 640)
    t.add_wire(2140, 660, 2290, 660)
    t.add_wire(1990, 700, 2050, 700, "U4_OUT", 2005, 708)

    t.add_r("Rload", 2140, 750, "2 kOhm", rot=1, tx=14, ty=-20)
    t.add_wire(2140, 660, 2140, 720); t.add_gnd(2140, 810); t.add_wire(2140, 780, 2140, 810)
    t.add_c("Cload", 2290, 750, "50 pF", rot=1, tx=14, ty=-20)
    t.add_wire(2290, 660, 2290, 720); t.add_gnd(2290, 810); t.add_wire(2290, 780, 2290, 810)
    t.add_text(1720, 910, 8, "#475569", "Nominal Verification Load: 2 kOhm || 50 pF (Full Envelope Tested: 50 Ohm - 100 kOhm || 10 pF - 1 nF)")

    # ROW 3 (y=990..1450): ACTIVE GUARD + SIMULATIONS + RESULT DIAGRAMS
    t.add_box(40, 990, 560, 450, "9. ACTIVE TRIAXIAL GUARD DRIVER", "#0369a1")
    t.add_sub("X_GRD", 320, 1210, "subsystems/AFE_Active_Guard.sch", tx=-85, ty=-105)
    t.add_wire(130, 1180, 210, 1180, "VO1", 145, 1160)
    t.add_wire(130, 1240, 210, 1240, "VO2", 145, 1220)
    t.add_wire(320, 1080, 320, 1120, "VCC", 328, 1090)
    t.add_wire(320, 1300, 320, 1340, "VEE", 328, 1310)
    t.add_wire(430, 1210, 540, 1210, "SHLD", 465, 1190)

    t.add_box(620, 990, 580, 450, "10. QUCS-S / NGSPICE SIMULATIONS (F2)", "#1e293b")
    t.add_comp('<.DC DC1 1 650 1040 0 34 0 0 "26.85" 0 "0.001" 0 "1 pA" 0 "1 uV" 0 "no" 0 "150" 0 "no" 0 "none" 0 "CroutLU" 0>')
    t.add_comp('<.AC AC1 1 780 1040 0 34 0 0 "log" 1 "1 Hz" 1 "20 MHz" 1 "180" 1 "no" 0>')
    t.add_comp('<.NOISE NOISE1 1 920 1040 0 56 0 0 "log" 1 "10 Hz" 1 "1 MHz" 1 "80" 1 "v(VOUT)" 1 "Vdm" 1 "" 0>')
    t.add_comp('<.TR TR1 1 1070 1040 0 61 0 0 "lin" 1 "0" 1 "200 us" 1 "201" 0 "Trapezoidal" 0 "2" 0 "1 ns" 0 "1e-16" 0 "150" 0 "0.001" 0 "1 pA" 0 "1 uV" 0 "26.85" 0 "1e-3" 0 "1e-6" 0 "1" 0 "CroutLU" 0 "no" 0 "yes" 0 "0" 0>')
    t.add_comp('<Eqn Eqn1 1 670 1230 -31 17 0 0 "Gain_dB=dB(VOUT.v/DM_SRC.v)" 1 "Phase_deg=(cph(VOUT.v)-cph(DM_SRC.v))*180/pi" 1 "yes" 0>')
    t.add_comp('<SPICEINIT SPICEINIT1 1 670 1350 -32 18 0 0 "set ngbehavior=psa" 1>')

    t.add_box(1220, 990, 1180, 450, "11. LIVE SIMULATION DIAGRAMS (POPULATE ON F2)", "#1e293b")
    t.add_text(1255, 1036, 9, "#1e3a8a", "AC Bode: Gain (dB) & Phase (deg)")
    t.add_text(1690, 1036, 9, "#1e3a8a", "Transient VOUT @ 10 kHz")
    t.add_text(2045, 1036, 9, "#1e3a8a", "Rails, Bias & Integrated Noise")
    t.diags.extend([
        f'  <Rect 1255 1400 320 310 3 #c0c0c0 1 10 1 1 1 2e+07 1 {ymin} {ystep} {ymax} 1 -180 45 180 315 0 225 1 0 0 "Frequency (Hz)" "Gain (dB)" "Phase (deg)">',
        '	<"ngspice/ac1.ac.gain_db" #0000ff 0 3 0 0 0>',
        '	<"ngspice/ac1.ac.phase_deg" #ff0000 0 3 0 0 1>',
        "  </Rect>",
        '  <Rect 1690 1400 300 310 3 #c0c0c0 1 00 1 0 0.0001 0.0002 1 -1.2 0.4 1.2 1 -1 1 1 315 0 225 1 0 0 "Time (s)" "VOUT (V)" "">',
        '	<"ngspice/tr1.tran.v(vout)" #0000ff 0 3 0 0 0>',
        "  </Rect>",
        '  <Tab 2045 1400 330 310 3 #c0c0c0 1 00 1 0 1 1 1 0 1 1 1 0 1 10 315 0 225 1 0 0 "" "" "">',
        '	<"ngspice/dc1.v(vout)" #0000ff 0 3 1 0 0>',
        '	<"ngspice/dc1.v(vcc)" #0000ff 0 3 1 0 0>',
        '	<"ngspice/dc1.v(vee)" #0000ff 0 3 1 0 0>',
        '	<"ngspice/dc1.v(v5p0)" #0000ff 0 3 1 0 0>',
        '	<"ngspice/dc1.v(ref_buf)" #0000ff 0 3 1 0 0>',
        '	<"ngspice/noise1.inoise_total" #0000ff 0 3 1 0 0>',
        '	<"ngspice/noise1.onoise_total" #0000ff 0 3 1 0 0>',
        "  </Tab>",
    ])

    return t.save(os.path.join(QUCS_DIR, "AFE_PRD_001_Rev1_Total.sch"))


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


def smoke_test(sch_path, mode_tag):
    wdir = os.path.join(SIM_DIR, mode_tag)
    if os.path.exists(wdir):
        shutil.rmtree(wdir)
    os.makedirs(wdir, exist_ok=True)
    shutil.copy(os.path.join(ROOT, ".spiceinit"), os.path.join(wdir, ".spiceinit"))
    cir = os.path.join(wdir, f"unified_{mode_tag}.cir")
    r_exp = subprocess.run([QUCS_S, "-n", "--ngspice", "-i", sch_path, "-o", cir],
                           cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert r_exp.returncode == 0 and os.path.exists(cir), f"Qucs-S export failed: {r_exp.stderr}"

    r_sim = subprocess.run([NGSPICE, "-b", cir], cwd=wdir, capture_output=True, text=True, timeout=60)
    comb = r_sim.stdout + "\n" + r_sim.stderr
    assert r_sim.returncode == 0 and "fatal error" not in comb.lower(), comb[-800:]

    vn_ac, ac = parse_ascii_raw(os.path.join(wdir, "spice4qucs.ac1.plot"))
    freq = np.real(ac[:, vn_ac.index("frequency")])
    vout_ac = ac[:, vn_ac.index("v(vout)")]
    dm_ac = ac[:, vn_ac.index("v(dm_src)")]
    gmag = np.abs(vout_ac / dm_ac)
    dc_gain = gmag[0]
    idx3 = np.where(gmag <= dc_gain / np.sqrt(2))[0]
    f3db = freq[idx3[0]] if len(idx3) else freq[-1]

    vn_tr, tr = parse_ascii_raw(os.path.join(wdir, "spice4qucs.tr1.plot"))
    vout_tr = np.real(tr[:, vn_tr.index("v(vout)")])

    dc_txt = open(os.path.join(wdir, "spice4qucs.dc1.ngspice.dc.print")).read()
    vcc = float(re.search(r"v\(vcc\)\s*=\s*([0-9eE.+\-]+)", dc_txt).group(1))
    vee = float(re.search(r"v\(vee\)\s*=\s*([0-9eE.+\-]+)", dc_txt).group(1))
    v5p = float(re.search(r"v\(v5p0\)\s*=\s*([0-9eE.+\-]+)", dc_txt).group(1))
    vref_b = float(re.search(r"v\(ref_buf\)\s*=\s*([0-9eE.+\-]+)", dc_txt).group(1))

    print(
        f"[SMOKE PASS {mode_default_print(mode_tag)}] VCC={vcc:.3f}V, VEE={vee:.3f}V, V5P0={v5p:.3f}V, "
        f"REF_BUF={vref_b*1e3:.3f}mV | Gain={dc_gain:.5f} V/V | f_-3dB={f3db/1e6:.3f} MHz | "
        f"VOUT_TR=[{vout_tr.min():.4f}, {vout_tr.max():.4f}] V"
    )


def mode_default_print(m):
    return f"{m:<5}"


def build_switch_wrappers():
    lib_dir = os.path.join(QUCS_DIR, "lib")
    for fname, subname, sym_lbl, col in [
        ("SIL05_wrap.sch", "SIL05_SW", "SIL05", "#1d4ed8"),
        ("TMUX6112_wrap.sch", "TMUX6112_SW", "TMUX6112", "#0f766e"),
    ]:
        txt = f"""<Qucs Schematic 26.1.1>
<Properties>
  <View=0,0,500,400,1,0,0>
  <Grid=10,10,1>
</Properties>
<Symbol>
  <.PortSym -30 -30 1 0>
  <.PortSym 30 -30 2 180>
  <.PortSym -30 30 3 0>
  <.PortSym 30 30 4 180>
  <Line -20 -36 40 0 {col} 2 1>
  <Line -20 36 40 0 {col} 2 1>
  <Line -20 -36 0 72 {col} 2 1>
  <Line 20 -36 0 72 {col} 2 1>
  <Line -30 -30 10 0 {col} 1 1>
  <Line -30 30 10 0 {col} 1 1>
  <Line 20 -30 10 0 {col} 1 1>
  <Line 20 30 10 0 {col} 1 1>
  <Line -14 -12 10 0 {col} 1 1>
  <Line 4 -24 10 24 {col} 2 1>
  <Text -16 6 7 {col} 0 "{sym_lbl}">
  <.ID -24 -52 SW>
</Symbol>
<Components>
  <Port CTL_P 1 100 170 -46 -10 0 0 "1" 1 "analog" 0 "v" 0 "" 0>
  <Port CONT_A 1 280 170 33 -10 1 2 "2" 1 "analog" 0 "v" 0 "" 0>
  <Port CTL_N 1 100 230 -46 -10 0 0 "3" 1 "analog" 0 "v" 0 "" 0>
  <Port CONT_B 1 280 230 33 -10 1 2 "4" 1 "analog" 0 "v" 0 "" 0>
  <SpLib X1 1 190 200 -24 50 0 0 "../../component_models/AFE_SWITCHES.lib" 1 "{subname}" 1 "auto" 0 "" 0>
</Components>
<Wires>
  <100 170 160 170 "" 0 0 0 "">
  <220 170 280 170 "" 0 0 0 "">
  <100 230 160 230 "" 0 0 0 "">
  <220 230 280 230 "" 0 0 0 "">
</Wires>
<Diagrams>
</Diagrams>
<Paintings>
</Paintings>
"""
        with open(os.path.join(lib_dir, fname), "w", encoding="utf-8", newline="\n") as f:
            f.write(txt)


def main():
    build_switch_wrappers()
    p1 = build_input_protection()
    p2 = build_stage1_ina()
    p3 = build_stage2_diffamp()
    p4 = build_stage3_buffer()
    p5 = build_active_guard()
    p6 = build_offset_calibration()
    p7 = build_power_management()
    print("Built 7 subsystem schematics under:", os.path.relpath(SUB_DIR, ROOT))

    # Build top unified schematic in all 3 default configs & smoke test each,
    # leaving G10 as the clean default top-level file.
    for m in ("G1000", "G100", "G10"):
        top = build_top_unified(m)
        smoke_test(top, m)


if __name__ == "__main__":
    main()
