"""Build ~/RL_Project/Crazyflie_LPS_Sim2Real_Guide.pdf with ReportLab."""
import os
from xml.sax.saxutils import escape

import matplotlib
from reportlab.graphics.shapes import Drawing, Line, PolyLine, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, ListFlowable,
                                ListItem, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Preformatted,
                                Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

HOME = os.path.expanduser("~")
OUT = os.path.join(HOME, "RL_Project", "Crazyflie_LPS_Sim2Real_Guide.pdf")
RUNS = os.path.join(HOME, "RL_Project", "lps_flight", "runs")
FIG_HOVER = os.path.join(RUNS, "20261008-004605_sim_hover", "flight.png")
FIG_SQUARE = os.path.join(RUNS, "20261008-002956_sim_square", "flight.png")
FIG_YAW60 = os.path.join(RUNS, "20261008-003036_sim_hover_yaw60", "flight.png")
FIG_L2F = os.path.join(RUNS, "20261008-102944_sim_hover_l2f", "flight.png")
FIG_COMPARE = os.path.join(RUNS, "compare_20261012-182949", "figure8_x1_at_1_m_8_s_lap_x1.png")

# ----------------------------------------------------------------------------- fonts and styles
TTF = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
for name, file in [("DejaVu", "DejaVuSans.ttf"), ("DejaVu-Bold", "DejaVuSans-Bold.ttf"),
                   ("DejaVu-Oblique", "DejaVuSans-Oblique.ttf"), ("DejaVu-BoldOblique", "DejaVuSans-BoldOblique.ttf"),
                   ("DejaVuMono", "DejaVuSansMono.ttf"), ("DejaVuMono-Bold", "DejaVuSansMono-Bold.ttf")]:
    pdfmetrics.registerFont(TTFont(name, os.path.join(TTF, file)))
pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu-Oblique",
                              boldItalic="DejaVu-BoldOblique")
pdfmetrics.registerFontFamily("DejaVuMono", normal="DejaVuMono", bold="DejaVuMono-Bold",
                              italic="DejaVuMono", boldItalic="DejaVuMono-Bold")

NAVY = colors.HexColor("#1F3A5F")
BLUE = colors.HexColor("#2E6DA4")
INK = colors.HexColor("#1D2329")
MUTED = colors.HexColor("#5B6670")
RULE = colors.HexColor("#C9D3DC")
CODE_BG = colors.HexColor("#F2F4F7")
CODE_INK = colors.HexColor("#8A1C3C")
ZEBRA = colors.HexColor("#F6F8FA")

S = {}
S["Body"] = ParagraphStyle("Body", fontName="DejaVu", fontSize=9.6, leading=13.6, textColor=INK, spaceAfter=6,
                           allowWidows=0, allowOrphans=0)
S["Small"] = ParagraphStyle("Small", parent=S["Body"], fontSize=8.4, leading=11.2, textColor=MUTED)
S["Caption"] = ParagraphStyle("Caption", parent=S["Body"], fontSize=8.4, leading=11.2, textColor=MUTED,
                              spaceBefore=3, spaceAfter=10)
S["H1"] = ParagraphStyle("H1", fontName="DejaVu-Bold", fontSize=16, leading=20, textColor=NAVY,
                         spaceBefore=4, spaceAfter=8, keepWithNext=1)
S["H2"] = ParagraphStyle("H2", fontName="DejaVu-Bold", fontSize=11.6, leading=15, textColor=BLUE,
                         spaceBefore=10, spaceAfter=4, keepWithNext=1)
S["H3"] = ParagraphStyle("H3", fontName="DejaVu-Bold", fontSize=9.8, leading=13, textColor=INK,
                         spaceBefore=6, spaceAfter=3, keepWithNext=1)
S["Code"] = ParagraphStyle("Code", fontName="DejaVuMono", fontSize=7.7, leading=10.4, textColor=INK)
S["Cell"] = ParagraphStyle("Cell", fontName="DejaVu", fontSize=8.4, leading=10.9, textColor=INK)
S["CellHead"] = ParagraphStyle("CellHead", parent=S["Cell"], fontName="DejaVu-Bold", textColor=colors.white)
S["CalloutTitle"] = ParagraphStyle("CalloutTitle", parent=S["Body"], fontName="DejaVu-Bold", spaceAfter=3)
S["CalloutBody"] = ParagraphStyle("CalloutBody", parent=S["Body"], fontSize=9.1, leading=12.6, spaceAfter=3)
S["Title"] = ParagraphStyle("Title", fontName="DejaVu-Bold", fontSize=27, leading=33, textColor=NAVY,
                            spaceAfter=10)
S["Subtitle"] = ParagraphStyle("Subtitle", fontName="DejaVu", fontSize=13.5, leading=18, textColor=BLUE,
                               spaceAfter=6)
S["TOC1"] = ParagraphStyle("TOC1", fontName="DejaVu-Bold", fontSize=10, leading=15, leftIndent=0, textColor=INK)
S["TOC2"] = ParagraphStyle("TOC2", fontName="DejaVu", fontSize=9, leading=12.5, leftIndent=16, textColor=MUTED)

CALLOUTS = {
    "warn": (colors.HexColor("#FDF0EE"), colors.HexColor("#C0392B")),
    "note": (colors.HexColor("#EEF4FB"), colors.HexColor("#2E6DA4")),
    "ok": (colors.HexColor("#EEF7F0"), colors.HexColor("#2E8B57")),
    "untested": (colors.HexColor("#FFF7E6"), colors.HexColor("#C77C02")),
}

FRAME_W = A4[0] - 4 * cm


# ----------------------------------------------------------------------------- helpers
def c(text):
    """Inline code."""
    return f'<font name="DejaVuMono" size="8.4" color="#8A1C3C">{escape(text)}</font>'


def P(text, style="Body"):
    return Paragraph(text, S[style])


def H1(text):
    return Paragraph(text, S["H1"])


def H2(text):
    return Paragraph(text, S["H2"])


def H3(text):
    return Paragraph(text, S["H3"])


def bullets(items, style="Body", bullet="•", left=14):
    flow = [ListItem(i if not isinstance(i, str) else Paragraph(i, S[style]), leftIndent=left, value=bullet)
            for i in items]
    return ListFlowable(flow, bulletType="bullet", start=bullet, leftIndent=left, bulletFontName="DejaVu",
                        bulletFontSize=9, spaceAfter=4)


def numbered(items, style="Body"):
    flow = [ListItem(i if not isinstance(i, str) else Paragraph(i, S[style]), leftIndent=16) for i in items]
    return ListFlowable(flow, bulletType="1", leftIndent=16, bulletFontName="DejaVu-Bold", bulletFontSize=9,
                        spaceAfter=4)


def checklist(items):
    return bullets(items, bullet="☐", left=16)


def code(text):
    t = Table([[Preformatted(text.strip("\n"), S["Code"])]], colWidths=[FRAME_W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CODE_BG),
                           ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return KeepTogether([t, Spacer(1, 7)])


def callout(kind, title, *body):
    bg, edge = CALLOUTS[kind]
    content = [Paragraph(title, S["CalloutTitle"])]
    for b in body:
        content.append(Paragraph(b, S["CalloutBody"]) if isinstance(b, str) else b)
    t = Table([[content]], colWidths=[FRAME_W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg),
                           ("LINEBEFORE", (0, 0), (0, -1), 3, edge),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return KeepTogether([t, Spacer(1, 8)])


def table(rows, widths, head=True, zebra=True):
    """rows: list of lists of str (inline markup allowed). widths: fractions of the frame width."""
    data = []
    for r, row in enumerate(rows):
        style = "CellHead" if head and r == 0 else "Cell"
        data.append([Paragraph(str(cell), S[style]) for cell in row])
    t = Table(data, colWidths=[w * FRAME_W for w in widths], repeatRows=1 if head else 0, hAlign="LEFT")
    cmds = [("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
            ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if head:
        cmds.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    if zebra:
        for r in range(1 if head else 0, len(rows)):
            if r % 2 == 0:
                cmds.append(("BACKGROUND", (0, r), (-1, r), ZEBRA))
    t.setStyle(TableStyle(cmds))
    return t


def spaced(flowable, after=8):
    return [flowable, Spacer(1, after)]


def figure(path, caption, width=FRAME_W):
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(path).getSize()
    img = Image(path, width=width, height=width * ih / iw)
    return KeepTogether([img, Paragraph(caption, S["Caption"])])


# ----------------------------------------------------------------------------- pipeline diagram
def pipeline():
    W, H = FRAME_W, 222
    d = Drawing(W, H)
    bw, bh = 138, 42
    xs = [6, (W - bw) / 2, W - bw - 14]
    ys = {0: 150, 1: 86, 2: 22}
    sim, fw, real, loop = (colors.HexColor("#E3EEF9"), colors.HexColor("#FFF1D6"),
                           colors.HexColor("#E3F4E8"), colors.HexColor("#EFE7F7"))
    boxes = {
        0: (0, 0, "0  Prepare", "anchors, weight, batteries", real),
        1: (0, 1, "1  Get a policy", "RAPTOR now, your own later", sim),
        2: (0, 2, "2  Rehearse in sim", "sim_lps.py", sim),
        3: (1, 2, "3  Build firmware", "build_firmware.sh", fw),
        4: (1, 1, "4  Flash", "cfloader", fw),
        5: (1, 0, "5  Ground checks", "fly_lps.py --dry-run", real),
        6: (2, 0, "6  First flight", "0.5 m hover", real),
        7: (2, 1, "7  Build up", "longer, higher, your demos", real),
        8: (2, 2, "8  Close the gap", "compare real vs sim", loop),
    }
    pos = {}
    for k, (row, col, title, sub, fill) in boxes.items():
        x, y = xs[col], ys[row]
        pos[k] = (x, y)
        d.add(Rect(x, y, bw, bh, rx=6, ry=6, fillColor=fill, strokeColor=NAVY, strokeWidth=0.8))
        d.add(String(x + 9, y + 25, title, fontName="DejaVu-Bold", fontSize=9.4, fillColor=NAVY))
        d.add(String(x + 9, y + 10, sub, fontName="DejaVu", fontSize=7.4, fillColor=MUTED))

    def arrow(x1, y1, x2, y2):
        d.add(Line(x1, y1, x2, y2, strokeColor=NAVY, strokeWidth=1.1))
        import math
        a = math.atan2(y2 - y1, x2 - x1)
        L, w = 6.5, 3.2
        p1 = (x2 - L * math.cos(a) + w * math.sin(a), y2 - L * math.sin(a) - w * math.cos(a))
        p2 = (x2 - L * math.cos(a) - w * math.sin(a), y2 - L * math.sin(a) + w * math.cos(a))
        d.add(Polygon([x2, y2, p1[0], p1[1], p2[0], p2[1]], fillColor=NAVY, strokeColor=NAVY, strokeWidth=0.5))

    def right(k):
        return pos[k][0] + bw, pos[k][1] + bh / 2

    def left(k):
        return pos[k][0], pos[k][1] + bh / 2

    arrow(*right(0), *left(1))
    arrow(*right(1), *left(2))
    arrow(pos[2][0] + bw / 2, pos[2][1], pos[3][0] + bw / 2, pos[3][1] + bh)
    arrow(*left(3), *right(4))
    arrow(*left(4), *right(5))
    arrow(pos[5][0] + bw / 2, pos[5][1], pos[6][0] + bw / 2, pos[6][1] + bh)
    arrow(*right(6), *left(7))
    arrow(*right(7), *left(8))
    # feedback loop: 8 -> 1
    x8, y8 = right(8)
    top = ys[0] + bh + 18
    xr = W - 3
    x1c = pos[1][0] + bw / 2
    d.add(PolyLine([x8, y8, xr, y8, xr, top, x1c, top], strokeColor=colors.HexColor("#7B4FA6"),
                   strokeWidth=1.1, strokeDashArray=[4, 3]))
    d.add(Line(x1c, top, x1c, ys[0] + bh + 7, strokeColor=colors.HexColor("#7B4FA6"), strokeWidth=1.1,
               strokeDashArray=[4, 3]))
    d.add(Polygon([x1c, ys[0] + bh, x1c - 3.2, ys[0] + bh + 7, x1c + 3.2, ys[0] + bh + 7],
                  fillColor=colors.HexColor("#7B4FA6"), strokeColor=colors.HexColor("#7B4FA6")))
    d.add(String(x1c + 10, top + 4, "update the simulator from real data, retrain, repeat", fontName="DejaVu-Oblique",
                 fontSize=7.6, fillColor=colors.HexColor("#7B4FA6")))
    # legend
    lx, ly = 6, 2
    for i, (label, fill) in enumerate([("simulation", sim), ("firmware", fw), ("real drone", real),
                                       ("feedback", loop)]):
        x = lx + i * 92
        d.add(Rect(x, ly, 10, 8, fillColor=fill, strokeColor=NAVY, strokeWidth=0.6))
        d.add(String(x + 14, ly + 1, label, fontName="DejaVu", fontSize=7.4, fillColor=MUTED))
    return d


# ----------------------------------------------------------------------------- document template
class GuideDoc(BaseDocTemplate):
    def __init__(self, path, **kw):
        super().__init__(path, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2.1 * cm,
                         bottomMargin=1.9 * cm, title="Crazyflie + LPS: Sim-to-Real Guide",
                         subject="From the L2F simulator to real flights with the rl-tools learned controller",
                         creator="ReportLab", **kw)
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="body",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id="title", frames=[frame], onPage=self._title_page),
                               PageTemplate(id="body", frames=[frame], onPage=self._body_page)])
        self._heading_no = 0

    def beforeDocument(self):
        self._heading_no = 0  # multiBuild runs several passes; keys must repeat so the TOC can settle

    def _title_page(self, canv, doc):
        canv.saveState()
        canv.setFillColor(NAVY)
        canv.rect(0, A4[1] - 1.1 * cm, A4[0], 1.1 * cm, stroke=0, fill=1)
        canv.restoreState()

    def _body_page(self, canv, doc):
        canv.saveState()
        canv.setStrokeColor(RULE)
        canv.setLineWidth(0.5)
        canv.line(2 * cm, A4[1] - 1.45 * cm, A4[0] - 2 * cm, A4[1] - 1.45 * cm)
        canv.setFont("DejaVu", 7.8)
        canv.setFillColor(MUTED)
        canv.drawString(2 * cm, A4[1] - 1.3 * cm, "Crazyflie + LPS  ·  Sim-to-real guide")
        canv.drawRightString(A4[0] - 2 * cm, A4[1] - 1.3 * cm, "Version 1.4  ·  12 October 2026")
        canv.drawCentredString(A4[0] / 2, 1.1 * cm, f"{doc.page}")
        canv.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ("H1", "H2"):
            level = 0 if flowable.style.name == "H1" else 1
            text = flowable.getPlainText()
            self._heading_no += 1
            key = f"h{self._heading_no}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=level, closed=level == 0)
            self.notify("TOCEntry", (level, text, self.page, key))


# ----------------------------------------------------------------------------- content
story = []

# --- title page
story += [Spacer(1, 2.2 * cm),
          P("From Simulation to Real Flight", "Title"),
          P("Learned quadrotor control on a Crazyflie 2.1 with the Loco Positioning System", "Subtitle"),
          Spacer(1, 4),
          P("A step-by-step guide to taking the L2F simulator and the rl-tools learned controller (the RAPTOR policy, "
            "or the Learning-to-Fly paper's own policy) to real flights in your LPS room, and to comparing both with "
            "the stock firmware's PID on your own demo trajectories, using the lps_flight scripts.", "Small"),
          Spacer(1, 18)]
story += spaced(table([
    ["Drone", "Crazyflie 2.1 (brushed motors) with the Loco Positioning deck"],
    ["Positioning", "8 LPS anchors in TDoA2 mode, positions in " + c("~/RL_Project/new_lps_anchors.yaml")],
    ["Radio address", c("radio://0/80/2M/E7E7E7E7E7")],
    ["Project folder", c("~/RL_Project") + " on the MacBook"],
    ["Version", "1.4, 12 October 2026: every mission flown relative to the take-off point, heights measured from "
     "the take-off reading, no floor-height check (Sections 4.4, 9.1, 14). 1.3: TDoA2 with all 8 anchors and the "
     "safety rule at 1.0 m. 1.2: the comparison of the stock PID, RAPTOR and Learning to Fly; 1.1: the "
     "Learning-to-Fly paper policy."],
], [0.22, 0.78], head=False), 16)
story.append(callout(
    "note", "Status when this guide was written",
    "Three firmware images are ready: the stock Bitcraze firmware (the PID baseline), RAPTOR, and the "
    "Learning-to-Fly paper policy. The flight, simulation and comparison scripts work in simulation, including tests "
    "of the real flight script against a simulated Crazyflie on both kinds of firmware. The stock PID has been flown "
    "in TWR; those runs are kept aside, and the comparison starts again in TDoA2. RAPTOR and Learning to Fly have "
    "not been flown yet. Anything marked <i>untested</i> has not been tried at all."))
story.append(callout(
    "ok", "The three things to remember",
    bullets([
        "The pretrained policy (RAPTOR) is already in the firmware: no training is needed for a first flight.",
        "Rehearse every mission in the simulator with the same flags before flying it.",
        "This firmware has no onboard safety net. The motors stop only when the flight script stops sending "
        "keep-alive packets; the script does this for you (Section 3).",
    ], style="CalloutBody")))

story += [NextPageTemplate("body"), PageBreak()]

# --- contents
toc = TableOfContents()
toc.levelStyles = [S["TOC1"], S["TOC2"]]
toc.dotsMinLevel = 0
story += [Paragraph("Contents", ParagraphStyle("ContentsHead", parent=S["H1"], keepWithNext=0)),
          Spacer(1, 4), toc, PageBreak()]

# --- 1 overview
story.append(H1("1. Overview"))
story.append(P(
    "This guide takes a neural-network flight controller from the L2F simulator to a real Crazyflie that uses the "
    "Loco Positioning System (LPS) to know where it is. The controller is a reinforcement-learning <i>policy</i> that "
    "runs on the Crazyflie itself and sends commands straight to the four motors. That is the approach of "
    "<i>Learning to Fly in Seconds</i> (Eschmann, Albani and Loianno, IEEE RA-L 2024). The policy used here is "
    "<b>RAPTOR</b>, a later and more robust policy from the same group, which is already compiled into the firmware."))
story.append(P(
    "The procedure has nine steps. Steps 0 to 7 take one policy from the simulator to increasingly demanding real "
    "flights; step 8 feeds what you learn from real flights back into the simulator, after which you retrain and "
    "go round again. Section 14 then turns the setup into an experiment: the stock firmware's PID (the controller "
    "your demo scripts fly with), RAPTOR and the Learning-to-Fly policy on the same four trajectories, taken from "
    "your demos."))
story.append(KeepTogether([pipeline(), Paragraph(
    "Figure 1. The sim-to-real loop. Each step is a section of this guide.", S["Caption"])]))
story.append(H2("1.1 Where things stand"))
story += spaced(table([
    ["Step", "What", "Status"],
    ["0", "One-time preparation", "Anchors in TDoA2 since 12 October 2026, all 8 working (Section 4). To do: "
     "weigh the drone"],
    ["1", "Get a policy", "RAPTOR and the Learning-to-Fly paper policy: ready. Your own policy: not started"],
    ["2", "Rehearse in simulation", "Ready and tested"],
    ["3", "Build the firmware", "Done for RAPTOR (" + c("crazyflie-controller/build/cf2.bin") + ") and for the "
     "paper policy (" + c("crazyflie-controller-l2f/build/cf2.bin") + ", Section 13)"],
    ["4", "Flash", "Not done"],
    ["5", "Ground checks", "Dry run tested against a simulated drone only"],
    ["6", "First flight", "Not done"],
    ["7", "Build up missions", "Ready: hover, square, waypoints, your three demos and the papers' figure-eight"],
    ["8", "Close the sim-to-real gap", "Not started"],
    ["–", "Comparison (Section 14)", "Rehearsed in simulation; to be flown in TDoA2 (the TWR runs are kept aside)"],
], [0.08, 0.32, 0.60]))
story.append(KeepTogether([H2("1.2 Quick start"),
    P("For readers who already know the setup, these are the essential commands. The four groups, in order: "
      "rehearse the mission in the simulator; flash the RAPTOR firmware (close cfclient first); run the ground "
      "checks with the drone on the floor in the take-off area (x 1.5–3.5, y 2.1–4.7), front pointing along LPS +x; and fly "
      "the first "
      "flight (take off, hover at 0.5 m for 5 s, land). " + c("--policy") + " names the image you flashed. Every "
      "step is explained in the sections that follow."),
    code("""
cd ~/RL_Project/lps_flight
python3 sim_lps.py

~/crazyflie/cfclient_venv/bin/cfloader flash \\
    ~/RL_Project/crazyflie-controller/build/cf2.bin stm32-fw -w radio://0/80/2M/E7E7E7E7E7

~/crazyflie/cfclient_venv/bin/python3 fly_lps.py --policy raptor --dry-run

~/crazyflie/cfclient_venv/bin/python3 fly_lps.py --policy raptor
"""),
    P("The code blocks in this guide contain only commands, so they can be pasted into the macOS Terminal as they "
      "are.", "Small")]))

# --- 2 system
story.append(CondPageBreak(9 * cm))
story.append(H1("2. The system at a glance"))
story.append(H2("2.1 Files and folders"))
story += spaced(table([
    ["Path", "What it is"],
    [c("~/RL_Project/lps_flight/"), "The flight and simulation scripts written for this setup."],
    ["&nbsp;" * 5 + c("fly_lps.py"), "Flies a mission on the real Crazyflie over cflib: a learned policy on the "
     "rl-tools firmware, or a classic controller on the stock firmware (run with the cfclient venv)."],
    ["&nbsp;" * 5 + c("sim_lps.py"), "Rehearses the same mission in the L2F simulator (run with python3)."],
    ["&nbsp;" * 5 + c("compare_flights.py"), "Compares the tracking error of controllers across runs (Section 14.8)."],
    ["&nbsp;" * 5 + c("lps_common.py"), "Shared code: missions (including your three demos), geofence, safety checks, "
     "flight loop, logs, plots, scoring."],
    ["&nbsp;" * 5 + c("build_firmware.sh"), "Builds the firmware on macOS (works around a build bug, Section 7); "
     "takes a folder argument for other copies."],
    ["&nbsp;" * 5 + c("convert_l2f_actor.py"), "Converts a Learning-to-Fly (2023-format) policy for the newer "
     "firmware (Section 13)."],
    ["&nbsp;" * 5 + c("l2f_paper_actor_2023.h"), "The paper's policy in its original 2023 format."],
    ["&nbsp;" * 5 + c("runs/"), "Every simulated and real flight: " + c("flight.csv") + ", " + c("flight.png") +
     " and " + c("meta.json") + "; comparisons in " + c("compare_<time>/") + "."],
    [c("~/RL_Project/crazyflie-controller/"), "The rl-tools learned-controller firmware app, with its own "
     "Crazyflie firmware fork, RLtools and the RAPTOR policy."],
    ["&nbsp;" * 5 + c("build/cf2.bin"), "The firmware image to flash."],
    ["&nbsp;" * 5 + c("external/blob/actor.h"), "The policy compiled into the firmware."],
    [c("~/RL_Project/crazyflie-controller-l2f/"), "A copy of the firmware app with the Learning-to-Fly paper "
     "policy instead of RAPTOR (Section 13); its image is " + c("build/cf2.bin") + "."],
    [c("~/RL_Project/learning-to-fly/"), "The paper's original code (cloned, not built). For reproducing "
     "the paper."],
    [c("~/RL_Project/l2f/"), "Source of the L2F simulator's Python package. The installed package (" + c("pip") +
     " " + c("l2f") + " 2.0.18) is what actually runs."],
    [c("~/RL_Project/ui_demo.py"), "Demo: 8 simulated drones flown by RAPTOR in the 3D viewer."],
    [c("~/RL_Project/new_lps_anchors.yaml"), "Your anchor positions (8 anchors, TDoA2), exported from cfclient's "
     "Loco Positioning tab. Older layouts: " + c("new_anchor_pos.yaml") + " and " + c("~/locpos.yaml") + "."],
    [c("~/RL_Project/crazyflie/demo/"), "Your stock-firmware demo scripts: rectangle, figure-eight, helix "
     "(Section 14.1)."],
    [c("~/crazyflie/crazyflie-firmware/"), "The stock Bitcraze firmware (2025.02), built from source."],
    ["&nbsp;" * 5 + c("build/cf2.bin"), "Its image: the PID baseline of the comparison (Section 14)."],
    [c("~/crazyflie/cfclient_venv/"), "Python environment with cflib, cfclient and cfloader."],
], [0.38, 0.62]))
story.append(H2("2.2 Two Python environments"))
story.append(P("The simulator and the Crazyflie tools live in different Python environments on this Mac:"))
story += spaced(table([
    ["Environment", "Has", "Use it for"],
    [c("python3") + " (Python.framework 3.12)", "l2f 2.0.18, foundation-policy 1.0.2, ui-server, numpy 1.26",
     c("sim_lps.py") + ", " + c("compare_flights.py") + ", " + c("ui_demo.py") + ", " + c("ui-server")],
    [c("~/crazyflie/cfclient_venv/bin/python3"), "cflib, cfclient 2025.2, numpy 2.3, cfloader",
     c("fly_lps.py") + ", " + c("cfclient") + ", " + c("cfloader")],
], [0.43, 0.33, 0.24]))
story.append(P("Each script stops with a message naming the right one if you start it with the wrong one."))
story.append(callout(
    "note", "Reinstalling the simulator",
    "This Python is a universal (Intel + Apple Silicon) build, and the l2f package only compiles for Apple "
    "Silicon. Reinstall it with " + c('ARCHFLAGS="-arch arm64" python3 -m pip install l2f') + "."))
story.append(H2("2.3 How the learned controller flies the drone"))
story.append(numbered([
    "On the laptop, " + c("fly_lps.py") + " sends two things 50 times a second over the Crazyradio: a "
    "<b>target</b> (a position and velocity moving along a smooth path) and a small <b>keep-alive</b> packet.",
    "On the Crazyflie, the LPS deck measures distances to the anchors and the onboard Kalman filter combines "
    "them with the gyroscope and accelerometer into position, velocity and orientation.",
    "The learned controller turns these into the policy's 22 inputs: the position error (clipped to ±0.5 m per "
    "axis), the orientation as a 3×3 rotation matrix, the velocity error (clipped to ±2 m/s), the rotation rates "
    "from the gyroscope, and the policy's previous four motor commands.",
    "The policy, a small neural network with 2,084 parameters, outputs four motor commands between −1 and 1, which "
    "the firmware writes directly to the motors. Its native rate is 100 Hz, the rate it was trained at.",
    "The motors run only while keep-alive packets keep arriving. When they start, the motors idle at 25 % for "
    "0.5 s and then the policy takes over. 200 ms without a keep-alive and the motors stop.",
]))
story.append(P(
    "Because the policy only ever sees errors relative to the target, the same policy can hover, follow waypoints "
    "or track a trajectory: the script simply moves the target. The policy also holds the heading at yaw = 0, "
    "which means the drone's front points along the LPS <b>+x</b> axis."))

# --- 3 safety
story.append(H1("3. Safety: read before flying"))
story.append(callout(
    "warn", "This firmware has no onboard safety net",
    "The rl-tools firmware fork switches off the Crazyflie <i>supervisor</i>: there is no arming check and no crash "
    "or tumble detection, and the standard emergency-stop command has no effect. <b>The only thing that stops the "
    "motors is the absence of keep-alive packets for 200 ms.</b>"))
story.append(bullets([
    "<b>The script is the safety system.</b> " + c("fly_lps.py") + " watches every estimate and stops the keep-alives "
    "when something is wrong: tilting past 60°, drifting more than 1.0 m from the target or losing the position "
    "stream (Section 10.4).",
    "<b>Ctrl-C once lands; Ctrl-C again cuts the motors.</b> Have one person whose only job is Ctrl-C.",
    "<b>If anything dies</b> (the script, the laptop or the radio link), the keep-alives stop and the motors cut "
    "within 200 ms. The drone drops from wherever it is, so fly low (0.5 m) until you trust the setup.",
    "<b>Start with the front pointing along LPS +x.</b> In simulation, a heading error of 60° or more at start "
    "makes the drone spiral into the floor (Figure 6); 30° is harmless. The Learning-to-Fly policy is more "
    "sensitive: keep it within about 15° (Section 13.4).",
    "<b>Close cfclient</b> before running " + c("fly_lps.py") + "; both would compete for the Crazyradio.",
    "<b>Props off</b> for any bench test with spinning motors (Section 9.2).",
    "<b>Your usual scripts will not fly on the learned-controller firmware</b> (high-level commander, PID). Flash "
    "the stock firmware to go back to normal flying (Section 8.4). " + c("fly_lps.py") + " also flies the stock "
    "firmware, for the comparison; there the stock supervisor is active as well (Section 14).",
    "Keep people out of the flight area; a net below the flight path is ideal for the first flights.",
]))

# --- 4 step 0
story.append(CondPageBreak(9 * cm))
story.append(H1("4. Step 0: One-time preparation"))
story.append(H2("4.1 Anchors"))
story.append(P(
    "All eight anchors are in use, in TDoA2 mode. The scripts read the positions from " +
    c("~/RL_Project/new_lps_anchors.yaml") + ", exported from cfclient's Loco Positioning tab on 12 October 2026. "
    "Earlier layouts stay in " + c("new_anchor_pos.yaml") + " (7 anchors, TWR) and " + c("~/locpos.yaml") + "."))
story += spaced(table([
    ["Anchor", "x [m]", "y [m]", "z [m]", "Anchor", "x [m]", "y [m]", "z [m]"],
    ["0", "0.00", "1.00", "0.30", "4", "0.00", "−0.80", "2.52"],
    ["1", "0.00", "7.40", "2.64", "5", "0.00", "5.80", "0.30"],
    ["2", "5.04", "5.80", "0.30", "6", "5.04", "7.40", "2.57"],
    ["3", "5.04", "−0.80", "2.52", "7", "5.04", "1.00", "0.30"],
], [0.125] * 8))
story.append(P(
    "The drone itself never reads this file; it receives the positions from the anchors. Before every flight, " +
    c("fly_lps.py") + " reads which anchors the drone is ranging with and the positions it received from them, and "
    "refuses to fly if either differs from the file (Section 9.1). The scripts use the file for the plots and the "
    "geofence."))
story.append(P(
    "The <b>geofence</b> is the box every mission must fit in: before take-off the script refuses a mission that "
    "would leave it (it no longer cuts the motors in flight). The floor anchors stand at y 1.0 and 5.8 m and the "
    "ceiling anchors at y −0.8 and 7.4 m, on the side walls, so the geofence is the area enclosed by both layers, "
    "shrunk by 0.5 m: <b>x 0.50 to 4.54 m, y 1.50 to 5.30 m, height up to 1.5 m</b>. Outside that area one layer of "
    "anchors is missing and the height estimate degrades, and a box around all the anchors would let missions reach "
    "within 0.7 m of the side walls. Its floor and ceiling, like every mission height, are "
    "measured from the height LPS reads where the drone takes off, which is rarely 0 (0.1–0.2 m in TWR, −0.33 m in "
    "a first TDoA2 test): the drone may fly from 0.3 m below to 1.5 m above that reading."))
story.append(callout(
    "note", "If an anchor moves, breaks or is repaired",
    "Export the positions again from cfclient's Loco Positioning tab into " + c("new_lps_anchors.yaml") + ", or pass "
    "another file with " + c("--anchors") + ". The pre-flight check refuses to fly while the drone's anchors and the "
    "file disagree. Keep the same anchors for every run you compare."))
story.append(H2("4.2 LPS mode"))
story.append(P("The anchors run in <b>TDoA2</b> (time difference of arrival): they transmit in turn and the drone "
               "only listens, comparing arrival times. All three firmware images are built with the LPS mode on "
               "<i>auto</i>, so they switch to TDoA2 by themselves; nothing needs reflashing. The dry run prints the "
               "mode requested (auto) and the mode actually running, and " + c("fly_lps.py") + " refuses to fly "
               "unless TDoA2 is running (" + c("--lps-mode") + " changes that). Each run records its LPS mode, and "
               "the comparison warns if one mission mixes modes."))
story.append(callout(
    "untested", "The simulator's LPS noise was measured in TWR",
    "Appendix F's noise model comes from TWR flights. TDoA2 is usually somewhat noisier, especially in height. Until "
    "it is recalibrated from TDoA2 flights, rehearse with " + c("--noise 1.5") + "."))
story.append(H2("4.3 Weigh the drone"))
story.append(P(
    "Weigh the Crazyflie with the LPS deck and the battery you will fly with. The simulator's Crazyflie weighs "
    "30.6 g (a Crazyflie 2.1 with a Flow deck and an SD-card deck), so pass your weight to the simulator as "
    + c("--mass-scale") + " = your weight ÷ 30.6. For example, 29.5 g gives " + c("--mass-scale 0.96") + "."))
story.append(H2("4.4 Batteries and flight area"))
story.append(bullets([
    "Charge the batteries fully. " + c("fly_lps.py") + " only refuses to take off below 2.5 V at rest and lands "
    "below 2.5 V in flight, and the firmware switches the drone off after 5 s below 3.0 V (a fall, not a landing). "
    "Half-charged batteries starve the controllers of thrust.",
    "Clear the area. Every mission is flown relative to the take-off point, so the drone can take off anywhere; "
    "with <b>x 1.5–3.5, y 2.1–4.7</b> all four comparison missions fit inside the geofence. Mark the +x direction on the floor, "
    "so the drone can be placed facing it every time: +x points from anchor 0 at (0, 1.0) towards anchor 7 at "
    "(5.04, 1.0).",
]))

# --- 5 step 1
story.append(H1("5. Step 1: Get a policy"))
story.append(H2("5.1 Now: RAPTOR"))
story.append(P(
    "RAPTOR (<i>A Foundation Policy for Quadrotor Control</i>, arXiv:2509.11481, 2025) is a recurrent policy with "
    "2,084 parameters (a dense layer, a GRU and a dense layer) trained to adapt on the fly to many different "
    "quadrotors. Checkpoint " + c("logs/2025-04-19_16-16-17") + " is compiled into " + c("cf2.bin") + "."))
story.append(callout(
    "ok", "The simulator flies exactly the firmware's policy",
    "All 2,084 weights in the Python copy used by the simulator are bit-for-bit identical to the firmware's, and "
    "the firmware checkpoint's own 500-step test sequence gives the same outputs to within 7 × 10<super>−7</super>. "
    "Check it yourself with " + c("python3 sim_lps.py --check-policy") + "."))
story.append(H2("5.2 Also ready: the Learning-to-Fly paper policy"))
story.append(P("The trained policy from the paper's own firmware repository is built into a second firmware image, "
               "with the same scripts and the same safety behaviour as RAPTOR. Section 13 covers what it is, how it "
               "was converted and checked, how it compares in simulation, and how to fly it."))
story.append(H2("5.3 Later: your own policy (untested)"))
story.append(callout(
    "untested", "Untested path",
    "None of this has been tried yet. It is the route for starting from the paper and improving on it."))
story.append(bullets([
    "<b>To reproduce the paper:</b> build and train the paper's code in " + c("~/RL_Project/learning-to-fly") +
    " (the README has macOS steps; training takes about 18 s). Note that it trains with Vicon-level noise "
    "(Appendix G).",
    "<b>To get a policy the firmware can run:</b> train with the RLtools L2F TD3 recipe, " +
    c("crazyflie-controller/external/rl_tools/src/rl/zoo/l2f/td3.h") + ". It uses the same RLtools version as the "
    "firmware, so its checkpoint should compile straight in.",
    "<b>Make training match your drone and LPS:</b> observation noise at LPS level (Appendix F), your drone's mass, "
    "and its motor behaviour.",
    "<b>Output:</b> a checkpoint header, " + c("actor.h") + ", which goes into the firmware in Section 7.3.",
    c("sim_lps.py") + " flies RAPTOR and dense policies with an action history, such as the Learning-to-Fly "
    "policy (" + c("--policy l2f") + ", " + c("--actor") + "). A policy trained with the paper's code is converted "
    "first with " + c("convert_l2f_actor.py") + " (Section 13.6).",
]))

# --- 6 step 2
story.append(CondPageBreak(9 * cm))
story.append(H1("6. Step 2: Rehearse in simulation"))
story.append(P(
    c("sim_lps.py") + " runs the same mission, safety checks and flight loop as " + c("fly_lps.py") + "; only the "
    "drone is different. The simulated drone consists of:"))
story.append(bullets([
    "L2F physics of a Crazyflie, plus a floor (L2F itself has no ground).",
    "A Python copy of the firmware's learned-controller logic: keep-alive gating, the 25 % warm-up, error "
    "clipping, the policy reset when the motors start, and clamping the outputs to [−1, 1].",
    "The RAPTOR policy, identical to the firmware's, or the Learning-to-Fly policy (" + c("--policy l2f") + ").",
    "LPS-like errors in the state estimate, calibrated from your own flight logs (Appendix F).",
]))
story.append(H2("6.1 Commands"))
story.append(P("Run these from " + c("~/RL_Project/lps_flight") + ":"))
story += spaced(table([
    ["Command", "What it does"],
    [c("python3 sim_lps.py --mass-scale 0.96"), "The default first flight: 0.5 m hover for 5 s, then land"],
    [c("python3 sim_lps.py --mission square --side 1.0"), "1 m square around the take-off point"],
    [c("python3 sim_lps.py --mission figure8 --noise 1.5"), "Your figure-eight demo, with the LPS noise raised for "
     "TDoA2 (Section 4.2)"],
    [c("python3 sim_lps.py --sweep"), "Robustness table, about 10 s"],
    [c("python3 sim_lps.py --check-policy"), "Checks that the simulated policy is the firmware's"],
], [0.55, 0.45]))
story.append(P("The simulated drone takes off at (2.70, 3.36); " + c("--start X Y") + " moves it. "
               "Use exactly the mission flags you are going to fly with. A run takes a few seconds and prints:"))
story.append(code("""
result: completed  ->  OK
  tracking error on hover (true vs setpoint): RMS 9.0 cm (horizontal 2.7, vertical 8.5),
  max 12.3 cm   (what the LPS estimate shows: RMS 5.9 cm)
  worst error in flight: 14.6 cm   max tilt 2.3 deg   touchdown 0.09 m/s
  log + plot: /Users/sajidjavid/RL_Project/lps_flight/runs/20261009-..._sim_hover/
"""))
story.append(callout(
    "ok", "Pass criteria",
    "Fly a mission only if its simulation ends with " + c("completed -> OK") + ". For a new setting (heavier "
    "drone, new policy), also run " + c("--sweep") + ": every row at LPS noise ×1 and ×2 should be OK."))
story.append(H2("6.2 Watching in 3D"))
story.append(P("In a first terminal, start the viewer and keep it running:"))
story.append(code("ui-server"))
story.append(P("Open <b>http://localhost:13337</b> in a browser. Then, in a second terminal, add " + c("--ui") +
               " to any single run:"))
story.append(code("""
cd ~/RL_Project/lps_flight
python3 sim_lps.py --mission square --ui
"""))
story.append(P(
    "The flight plays in real time, centred on the take-off point. The page stays white until a simulation "
    "connects, and it can be opened or refreshed at any time. Only the drone is shown; the anchors, the geofence "
    "and the target path are in the plots. To watch the heading-error spiral, run " +
    c("python3 sim_lps.py --ui --yaw-error 60") + ". For eight drones flown by RAPTOR, run " +
    c("python3 ~/RL_Project/ui_demo.py") + "."))
story.append(H2("6.3 Reading the results"))
story.append(P(
    "Each run saves " + c("runs/<time>_sim_<mission>/flight.csv") + ", " + c("flight.png") + " (Figure 2) and " +
    c("meta.json") + ". Runs "
    "with non-default settings get them in the folder name, for example " + c("_sim_hover_yaw60") + ". Appendix E "
    "lists the robustness results."))
story.append(figure(FIG_HOVER,
                    "Figure 2. Simulated 0.5 m hover with your LPS noise. Black dashed: target; blue: LPS estimate; "
                    "orange: true position. The drone sits about 5 cm below the target even with perfect state "
                    "estimates; this comes from the policy itself, which has no integral term."))

# --- 7 step 3
story.append(H1("7. Step 3: Build the firmware"))
story.append(H2("7.1 RAPTOR: already built"))
story.append(P(c("~/RL_Project/crazyflie-controller/build/cf2.bin") + " (534 KB) contains the learned controller "
               "and the RAPTOR policy. It uses 52 % of the Crazyflie's flash and 73 % of its RAM."))
story.append(H2("7.2 Rebuilding"))
story.append(code("~/RL_Project/lps_flight/build_firmware.sh"))
story.append(P("It prints the memory use, the checkpoint that went in and the flash command:"))
story.append(code("""
Flash |  533372/1032192 (52%),  498820 free | text: 525940, data: 7432, ccmdata: 0
RAM   |   95836/131072  (73%),   35236 free | bss: 88404, data: 7432
checkpoint: logs/2025-04-19_16-16-17
built /Users/sajidjavid/RL_Project/crazyflie-controller/build/cf2.bin
"""))
story.append(callout(
    "warn", "Do not use the plain make commands on macOS",
    "The firmware's configuration script needs GNU versions of " + c("readlink") + ", " + c("sed") + " and " + c("cp") +
    ". On macOS it fails silently, the learned controller is left out of the configuration, and the build stops "
    "with " + c("'ControllerTypeOot' undeclared") + ". " + c("build_firmware.sh") + " fixes the configuration after " +
    c("make cf2_defconfig") + " and checks that the learned controller made it into the binary."))
story.append(H2("7.3 Using your own policy (untested)"))
story.append(numbered([
    "Work in a copy of the app so the RAPTOR build stays intact (Section 13.6 shows the commands).",
    "Copy the checkpoint to the copy's " + c("external/blob/actor.h") + ". A policy in the paper's 2023 format must be "
    "converted first with " + c("convert_l2f_actor.py") + ".",
    "In the copy's " + c("rl_tools_inference_executor.cpp") + ", set " + c("ACTION_HISTORY_LENGTH") +
    " to the policy's action-history length: 1 for RAPTOR, 16 for the RLtools TD3 recipe, 32 for the paper's setup. "
    "The firmware builds a policy input of 18 + 4 × history numbers.",
    "Run " + c("build_firmware.sh") + " with the copy's folder and check that it prints the new checkpoint name.",
    "After flashing, check the self-test line in the boot console (Section 8.2).",
]))

# --- 8 step 4
story.append(H1("8. Step 4: Flash"))
story.append(H2("8.1 Flash the firmware"))
story.append(P("Close cfclient, switch the drone on, keep it within radio range, then run:"))
story.append(code("""
~/crazyflie/cfclient_venv/bin/cfloader flash \\
    ~/RL_Project/crazyflie-controller/build/cf2.bin stm32-fw \\
    -w radio://0/80/2M/E7E7E7E7E7
"""))
story.append(P(c("-w") + " reboots the drone into its bootloader over the radio, so no button press is needed."))
story.append(H2("8.2 Check the boot console"))
story.append(P("Connect with cfclient straight after the reboot and open the Console tab (if the lines below are "
               "missing, switch the drone off and on and connect again at once). You should see:"))
story.append(code("""
Using OutOfTree (6) controller
Checkpoint: logs/2025-04-19_16-16-17
RLtools controller test, abs diff: <a small number>
"""))
story.append(P("The last line is the firmware running the checkpoint's test sequence; the controller's self-test "
               "fails if the difference is above 0.2. Close cfclient again afterwards."))
story.append(H2("8.3 If the radio misbehaves"))
story.append(bullets([
    "\"Too many packets lost\" or unstable connections: the rl-tools README recommends nRF radio firmware "
    "2023.02 on a Crazyflie 2.x when only the STM32 firmware is flashed.",
    "cfloader cannot find the Crazyradio on macOS: the rl-tools README suggests prefixing the command with " +
    c("DYLD_LIBRARY_PATH=/opt/homebrew/lib") + ".",
]))
story.append(H2("8.4 Going back to normal flying"))
story.append(P("Your usual scripts (for example " + c("lps_positions.py") + " with the high-level commander) "
               "need the stock Bitcraze firmware, built in " + c("~/crazyflie/crazyflie-firmware") + ":"))
story.append(code("""
~/crazyflie/cfclient_venv/bin/cfloader flash \\
    ~/crazyflie/crazyflie-firmware/build/cf2.bin stm32-fw \\
    -w radio://0/80/2M/E7E7E7E7E7
"""))
story.append(P("Flash a learned-controller image again for learned flights. The comparison in Section 14 switches "
               "between all three images."))

# --- 9 step 5
story.append(CondPageBreak(9 * cm))
story.append(H1("9. Step 5: Ground checks"))
story.append(H2("9.1 Dry run"))
story.append(P("Put the drone on the floor in the take-off area (Section 4.4), front pointing along LPS +x, props "
               "on. Then run "
               "the dry run, naming the image you flashed (" + c("--policy l2f") + " for the Learning-to-Fly image, "
               + c("--controller pid") + " on the stock firmware):"))
story.append(code("""
cd ~/RL_Project/lps_flight
~/crazyflie/cfclient_venv/bin/python3 fly_lps.py --policy raptor --dry-run
"""))
story.append(P("The dry run never sends a target or a keep-alive, so the motors cannot start. Its only write to the "
               "drone is a Kalman-filter reset. It runs these checks:"))
story += spaced(table([
    ["Check", "Passes when"],
    ["Firmware", "rl-tools image (the drone has the " + c("rlt.*") + " parameters) or stock; it must suit " +
     c("--policy") + " / " + c("--controller")],
    ["Loco Positioning deck", c("deck.bcLoco") + " = 1"],
    ["LPS mode", "The mode actually running is TDoA2 (" + c("--lps-mode") + ")"],
    ["Estimator", c("stabilizer.estimator") + " = 2 (Kalman)"],
    ["Controller", c("stabilizer.controller") + " = 6 (OutOfTree) on the rl-tools firmware, 1–4 on stock; a real "
     "flight sets it"],
    ["Estimator reset", "After the reset, the position variance settles within 10 s"],
    ["Anchors", "The drone ranges with exactly the anchors in the anchor file, at the file's positions (within 5 cm)"],
    ["Supervisor (stock firmware)", "Not tumbled, locked or crashed"],
    ["Take-off point", "Its x and y are inside the geofence; its height reading becomes the zero of every mission "
     "height"],
    ["Still", "Estimated speed below 0.15 m/s"],
    ["Level", "Roll and pitch within ±10°"],
    ["Battery", "At least 2.5 V (" + c("--min-vbat") + ")"],
    ["Mission", "Every point of the planned mission is inside the geofence"],
], [0.32, 0.68]))
story.append(P("Then it shows the live position for 10 s (" + c("--watch") + "). It should stay steady to within a few "
               "cm, with the yaw near 0. A good dry run ends like this (example from the simulated test):"))
story.append(code("""
pre-flight:
  firmware                    : rl-tools (learned controller)
  flying with                 : raptor
  Loco Positioning deck       : detected
  LPS mode requested          : auto
  estimator                   : 2 (Kalman)
  controller                  : 6
  resetting the Kalman filter ... converged
  LPS mode running            : TDoA2
  anchors ranging             : 0 1 2 3 4 5 6 7  (anchor file: 0 1 2 3 4 5 6 7)
  position                    : (2.73, 3.35, -0.00) m, speed 0.09 m/s,
                                roll/pitch -0.2/-0.5 deg, yaw -0.3 deg
  battery                     : 3.95 V
  geofence                    : x [0.50, 4.54]  y [1.50, 5.30]  z [-0.35, 1.45] m
                                (heights from the take-off reading)
...
dry run finished - all checks passed
"""))
story.append(callout(
    "note", "Tip",
    "The dry run also works on the stock firmware with " + c("--controller pid") + ": every check applies, so you "
    "can test LPS and the anchors before flashing anything."))
story.append(H2("9.2 Bench test (optional, props OFF)"))
story.append(callout(
    "untested", "Untested: worked out from the controller source code",
    "This uses the controller's hand-test mode. It has not been tried; the motors <b>will spin</b>, so remove the "
    "propellers first."))
story.append(P("A wrong motor order or direction would flip the drone the moment it takes off. This test catches "
               "that on the bench:"))
story.append(numbered([
    "Remove the propellers. Flash " + c("cf2.bin") + " and connect with cfclient.",
    "In cfclient's Parameters tab set " + c("rlt.motor_div = 4") + " and " + c("rlt.ht = 3") + ", then " +
    c("rlt.smo = 1") + ". The motors idle at 25 % for 0.5 s and then follow the policy at a quarter of its command. "
    "In this mode the policy sees the real orientation and rotation rates but no position or velocity error.",
    "Tilt the drone by hand: the motors on the side that dips should speed up, pushing back towards level.",
    "Set " + c("rlt.smo = 0") + " or switch the drone off to stop. Parameters reset on power-up, and " +
    c("fly_lps.py") + " sets all three back before every flight anyway.",
]))

# --- 10 step 6
story.append(H1("10. Step 6: First flight"))
story.append(H2("10.1 Checklist"))
story.append(checklist([
    "The same mission passed in the simulator (" + c("completed -> OK") + ").",
    "The dry run passed and the live position was steady.",
    "Propellers on and secure; battery fully charged (about 4.1 V or more).",
    "Drone on the take-off spot, front pointing along LPS +x.",
    "Flight area clear; one person ready on Ctrl-C.",
    "cfclient closed.",
]))
story.append(H2("10.2 Start the flight"))
story.append(code("""
cd ~/RL_Project/lps_flight
~/crazyflie/cfclient_venv/bin/python3 fly_lps.py --policy raptor
"""))
story.append(P("The script repeats the dry-run checks, writes the 12 learned-controller parameters and the controller "
               "selection and reads each one back (Appendix C), prints the mission, and asks you to type "
               "<b>fly</b>. After a 3-2-1 countdown it starts streaming. Status lines appear twice a second."))
story.append(H2("10.3 What happens during the default hover"))
story += spaced(table([
    ["Time", "Phase", "What the drone does"],
    ["0 – 1.5 s", "spinup", "Keep-alives start. Motors idle at 25 % for 0.5 s, then the policy takes over on the "
     "ground with the target at the take-off point."],
    ["1.5 – 5.2 s", "takeoff", "The target rises smoothly to 0.5 m above the take-off point."],
    ["5.2 – 10.2 s", "hover", "The target holds still for 5 s (" + c("--hover-time") + ")."],
    ["10.2 – 14.0 s", "land", "The target descends smoothly back to the take-off height."],
    ["14.0 – 14.5 s", "settle", "The target stays on the ground."],
    ["after 14.5 s", "", "Keep-alives stop; the firmware cuts the motors 200 ms later."],
], [0.17, 0.13, 0.70]))
story.append(H2("10.4 What the script watches"))
story.append(P("Every 20 ms the script compares the latest estimate with the target:"))
story += spaced(table([
    ["Condition", "Action"],
    ["No new position estimate for 0.5 s (radio link?)", "Cut the motors"],
    ["Estimate is not a valid number", "Cut the motors"],
    ["Roll or pitch above 60°", "Cut the motors"],
    ["More than 1.0 m from the target", "Cut the motors (there is no gentler landing step before this; see below)"],
    ["Battery below 2.5 V while flying", "Land (the firmware already switches the drone off after 5 s below 3.0 V)"],
    ["Ctrl-C", "Land; a second Ctrl-C cuts the motors"],
], [0.62, 0.38]))
story.append(P("\"Cut the motors\" means the script stops sending keep-alives; the firmware stops the motors 200 ms "
               "later. On the stock firmware (Section 14) it sends a stop command and an emergency stop instead. "
               "There used to be a gentler rule, landing when 0.5 m off for 0.3 s; it stopped the stock PID, which "
               "trails fast targets by 0.5–0.8 m by design, so its limit is now 1.0 m for every controller "
               "(" + c("--max-error") + "), where the motor cut acts first. Simulated policy flights stay within "
               "about 35 cm of the target."))
story.append(H2("10.5 After the flight"))
story.append(P("The script prints the result (" + c("completed") + ", " + c("landed early: <why>") + " or " +
               c("motors cut: <why>") + ") and the tracking error, and saves " +
               c("runs/<time>_flight_hover_raptor/") + " with " + c("flight.csv") + ", " + c("flight.png") + " and " +
               c("meta.json") + ". Open the plot next to the simulator's plot of the same mission."))
story += spaced(table([
    ["In the plot", "Expect (from the simulator)", "If very different"],
    ["Height during hover", "About 5 cm below the target (more if heavier)", "Check the weight; see Section 12"],
    ["x and y during hover", "Within a few cm of the target", "Drift or circling: check the heading"],
    ["Take-off", "Leaves the ground about 1.5 s after the target starts rising", "Much later: drone heavier than modelled"],
    ["Oscillation", "None visible", "Noisy LPS or a mechanical problem"],
], [0.25, 0.42, 0.33]))
story.append(P("The CSV has the target, the LPS estimate, roll/pitch/yaw, battery voltage, the Kalman variances, the "
               "four motor commands, whether the policy was in control, and the target the firmware saw."))

# --- 11 step 7
story.append(H1("11. Step 7: Build up step by step"))
story.append(P("Move to the next stage only when the previous one looks like its simulation. Rehearse each stage in "
               "the simulator with the same flags first."))
story += spaced(table([
    ["Stage", "Flags", "Move on when"],
    ["1. First hover", "(defaults)", "Completed; plot looks like the simulation"],
    ["2. Long hover", c("--hover-time 20"), "Steady for 20 s, as in the paper's position test"],
    ["3. Higher hover", c("--height 1.0"), "Same quality as at 0.5 m"],
    ["4. Square", c("--mission square --side 1.0"), "Corners tracked within about 20 cm"],
    ["5. Waypoints", c("--mission waypoints --waypoint DX DY H") + " (repeat)", "Smooth moves, no overshoot"],
    ["6. Your demos", c("--mission rectangle") + ", " + c("helix") + ", " + c("figure8"),
     "Each completed; then the comparison (Section 14)"],
    ["7. Papers' figure-eight", c("--mission lissajous --period 15") + ", then 5.5 and 3.5",
     "The paper's tracking test"],
], [0.2, 0.42, 0.38]))
story.append(P("Waypoints are offsets from the take-off point plus a height above it (DX DY H). After the last one "
               "the drone returns above the take-off point and lands there. A mission with any point outside the geofence is refused before take-off. "
               "The firmware also has its own figure-eight mode (" + c("rlt.wn = 4") + "), which the authors used; "
               + c("fly_lps.py") + " does not use it."))

# --- 12 step 8
story.append(H1("12. Step 8: Close the sim-to-real gap"))
story.append(H2("12.1 Compare real and simulated flights"))
story.append(P("Simulate every real flight with the same flags and compare: height offset in hover, oscillation, "
               "drift, take-off delay and landing. Differences tell you what the simulator gets wrong about your drone."))
story.append(H2("12.2 Update the simulator"))
story.append(bullets([
    "<b>Mass:</b> " + c("--mass-scale") + " from the weighed drone.",
    "<b>LPS errors:</b> recalibrate the noise model from new logs (Appendix F).",
    "<b>Motors:</b> the simulator's Crazyflie model has its own thrust curve and motor delays; a system "
    "identification of your drone would replace them.",
    "<b>Heading:</b> " + c("--yaw-error") + " shows how a misaligned start behaves.",
]))
story.append(H2("12.3 Retrain and repeat"))
story.append(P("With an updated simulator, train again (Step 1), rehearse (Step 2), build (Step 3), flash (Step 4), "
               "check (Step 5) and fly (Steps 6 and 7)."))
story.append(H2("12.4 A caveat about measuring errors"))
story.append(callout(
    "warn", "Your errors are measured against LPS, not ground truth",
    "Every real-flight error in your logs compares the target with the <i>LPS estimate</i>, which has its own "
    "slowly drifting bias of a few cm. The paper measured against Vicon motion capture. Without external ground "
    "truth, your numbers are not directly comparable with the paper's Table III."))
story.append(H2("12.5 Improvement directions"))
story.append(bullets([
    "Train with LPS-level observation noise instead of the paper's Vicon-level noise.",
    "Remove the steady height offset: give the policy an integral term or memory (the paper's future-work section "
    "suggests integral compensation or meta-RL).",
    "Train on your drone's actual mass and motor model.",
    "Simulate the anchor ranging and the Kalman filter, so position accuracy depends on where the drone is and "
    "anchor dropouts can be tested.",
    "Evaluate with the paper's protocol: 20 s position control (" + c("--mission hover --hover-time 20") + ") and "
    "the figure-eight at the three speeds (" + c("--mission lissajous --period 15") + ", 5.5 and 3.5).",
]))

# --- 13 learning to fly
story.append(CondPageBreak(9 * cm))
story.append(H1("13. The Learning-to-Fly paper policy"))
story.append(P(
    "Besides RAPTOR, a second firmware image carries the policy from the <i>Learning to Fly in Seconds</i> paper "
    "itself: the trained policy that ships with the paper's own firmware repository, converted to run in the same "
    "newer firmware as RAPTOR. The procedure of Sections 4 to 12 does not change. The same scripts fly it, and you "
    "switch policies by flashing the other image."))
story.append(H2("13.1 What it is"))
story += spaced(table([
    ["Item", "Value"],
    ["Source", c("arplaboratory/learning_to_fly_controller") + ", file " + c("data/actor.h")],
    ["Training", "25 October 2023, 3 million steps. The " + c("e-") + " tag in its name likely marks the configuration "
     "without exploration-noise decay; the paper chose a no-exploration-noise configuration for its figure-eight "
     "tests, so this may be that policy."],
    ["Network", "MLP: 146 inputs (the state plus the last 32 actions) → 64 → 64 → 4, fast-tanh activations, "
     "13,828 parameters"],
    ["Firmware image", c("~/RL_Project/crazyflie-controller-l2f/build/cf2.bin") + ": 482 KB, 47 % of flash, 74 % of RAM"],
    ["Action history setting", c("ACTION_HISTORY_LENGTH = 32") + " in the copy's " +
     c("rl_tools_inference_executor.cpp")],
], [0.25, 0.75]))
story.append(P("Its checkpoint name, which the drone prints at boot:"))
story.append(code("l2f-paper/2023_10_25_15_52_51_d+o+a+r+h+c+f+w+e-_001_actor_000000003000000"))
story.append(H2("13.2 How it was converted"))
story.append(P(
    "The paper's checkpoint is written for a 2023 version of RLtools and does not compile in the newer firmware. "
    + c("convert_l2f_actor.py") + " rewrites the identical weights in the current format and fixes one real "
    "incompatibility."))
story.append(callout(
    "warn", "The action history runs in opposite directions",
    "The paper's firmware gave the policy its last 32 actions oldest first; the newer firmware gives them newest "
    "first. Fed unchanged, the policy would see time running backwards, and its motor commands would differ by up "
    "to 0.26 on the −1 to 1 scale. The converter reverses the order of the history inputs in the network's first "
    "layer, so the converted policy computes exactly what the original computed on the paper's firmware."))
story.append(H2("13.3 How it was checked"))
story += spaced(table([
    ["Check", "Result"],
    ["The converter reproduces the example input and output stored in the paper's checkpoint",
     "Max difference 1.2 × 10<super>−7</super>"],
    ["The firmware's boot self-test, run with the firmware's own policy code compiled for the Mac",
     "Total difference 1.1 × 10<super>−7</super>"],
    ["2 s of flight-like input at the drone's 1 kHz call rate through the firmware's policy code, against a model of "
     "the paper's firmware using the original, unconverted weights", "Max difference 1.3 × 10<super>−6</super>"],
], [0.72, 0.28]))
story.append(H2("13.4 Rehearse it in simulation"))
story.append(P("Add " + c("--policy l2f") + " to any simulator command. The simulator reads the policy from the "
               "copy's " + c("actor.h") + " and checks it against the self-test data when it loads it:"))
story.append(code("""
cd ~/RL_Project/lps_flight
python3 sim_lps.py --policy l2f
python3 sim_lps.py --policy l2f --sweep
"""))
story.append(P("Compared with RAPTOR in the simulator, with your LPS noise and the simulator's 30.6 g Crazyflie:"))
story += spaced(table([
    ["", "RAPTOR", "Learning to Fly"],
    ["Network", "22 inputs → 16 → GRU (16) → 4; 2,084 parameters", "146 inputs → 64 → 64 → 4; 13,828 parameters"],
    ["Hover error (RMS, median of 4 runs)", "9.4 cm", "17.9 cm"],
    ["Steady offset in hover", "About 5 cm low", "6–9 cm off in x and y, about 8 cm low"],
    ["Largest tilt during a hover flight", "About 2°", "About 15°"],
    ["Heading error tolerated at start", "30°", "15°; at 30° it tips past 60° and the motors are cut"],
    ["Weight changes", "Adapts in flight", "No adaptation: sags 2.6 cm at the paper's 27 g, 7.6 cm at 30.6 g"],
], [0.32, 0.30, 0.38]))
story.append(P(
    "It completes every hover at your LPS noise and at twice it, for drones up to 20 % heavier (Appendix E), but it is "
    "clearly less precise than RAPTOR and much more sensitive to the starting heading. The simulator's Crazyflie "
    "model differs from both the paper's drone and yours, so the offsets on the real drone may be different."))
story.append(figure(FIG_L2F, "Figure 3. Simulated 0.5 m hover with the Learning-to-Fly policy and your LPS noise. "
                             "Compare with Figure 2 (RAPTOR): it settles 6–9 cm off target in x and y and hovers lower."))
story.append(H2("13.5 Fly it"))
story.append(numbered([
    "Rehearse the mission with " + c("--policy l2f") + " and the same flags you will fly with.",
    "Close cfclient and flash the Learning-to-Fly image with the command below.",
    "Check the boot console (Section 8.2): it should show the checkpoint name from Section 13.1 and a small "
    "self-test difference.",
    "Run the dry run and the first flight as in Sections 9 and 10 with " + c("--policy l2f") + " instead of " +
    c("--policy raptor") + ", with the drone's front aligned to LPS +x within about 15°.",
    "To go back to RAPTOR, flash " + c("crazyflie-controller/build/cf2.bin") + " again.",
]))
story.append(code("""
~/crazyflie/cfclient_venv/bin/cfloader flash \\
    ~/RL_Project/crazyflie-controller-l2f/build/cf2.bin stm32-fw \\
    -w radio://0/80/2M/E7E7E7E7E7
"""))
story.append(H2("13.6 Converting a policy you train with the paper's code"))
story.append(P("Policies trained with the paper's code in " + c("~/RL_Project/learning-to-fly") + " come out in the same "
               "2023 format. Replace " + c("OLD_ACTOR.h") + " below with your checkpoint, and " + c("32") + " with the "
               "action-history length the converter prints:"))
story.append(code("""
cd ~/RL_Project/lps_flight
python3 convert_l2f_actor.py OLD_ACTOR.h new_actor.h
cp -Rc ~/RL_Project/crazyflie-controller ~/RL_Project/crazyflie-controller-mine
rm -rf ~/RL_Project/crazyflie-controller-mine/build
cp new_actor.h ~/RL_Project/crazyflie-controller-mine/external/blob/actor.h
sed -i '' 's/ACTION_HISTORY_LENGTH = 1;/ACTION_HISTORY_LENGTH = 32;/' \\
    ~/RL_Project/crazyflie-controller-mine/rl_tools_inference_executor.cpp
./build_firmware.sh ~/RL_Project/crazyflie-controller-mine
python3 sim_lps.py --policy l2f \\
    --actor ~/RL_Project/crazyflie-controller-mine/external/blob/actor.h
"""))
story.append(P("The converter writes nothing unless its own re-implementation reproduces the checkpoint's stored "
               "example, and the simulator checks the result against the self-test data when it loads it."))
story.append(callout(
    "note", "Why not the paper's own firmware?",
    "The paper's firmware (" + c("learning_to_fly_controller") + ", 2023) uses the same keep-alive packet, but when "
    "the keep-alives stop it hands the motors to the normal PID controller instead of cutting them. "
    + c("fly_lps.py") + " relies on the cut. Running the paper's policy in the newer firmware keeps the safety "
    "behaviour of Sections 3 and 10.4 identical for both policies."))

# --- 14 comparison
story.append(CondPageBreak(9 * cm))
story.append(H1("14. Comparing the stock PID, RAPTOR and Learning to Fly"))
story.append(P(
    "This section turns the setup into an experiment: fly the same four trajectories, taken from your own "
    "stock-firmware demo scripts, with three controllers, and compare how closely each follows its target. No code "
    "changes are needed. Per flight you choose only three things: which firmware is flashed, the " +
    c("--controller") + " or " + c("--policy") + " flag, and where the drone sits. Everything else stays the same in "
    "all three blocks."))
story += spaced(table([
    ["Block", "Controller", "Flag", "Firmware image"],
    ["A", "PID, stock firmware", c("--controller pid"), c("~/crazyflie/crazyflie-firmware/build/cf2.bin")],
    ["B", "RAPTOR", c("--policy raptor"), c("~/RL_Project/crazyflie-controller/build/cf2.bin")],
    ["C", "Learning to Fly", c("--policy l2f"), c("~/RL_Project/crazyflie-controller-l2f/build/cf2.bin")],
], [0.085, 0.165, 0.19, 0.56]))
story.append(P(
    "Each block flies the four trajectories three times: 36 scored flights in all. The error is the distance between "
    "the target and the LPS estimate over the scored part of each mission; take-off and landing are never scored. As "
    "Section 12.4 explains, this leaves out the LPS estimate's own bias of a few cm, which is the same for every "
    "controller."))

story.append(H2("14.1 Your demos as test trajectories"))
story.append(P(
    "The five scripts in " + c("~/RL_Project/crazyflie/demo") + " contain three trajectories (" +
    c("lps_positions.py") + " and " + c("new_logging_sajid_anchor.py") + " are the same rectangle). They are built "
    "into the missions of " + c("lps_common.py") + ", so all three controllers follow exactly the same streamed "
    "target and are logged the same way:"))
story += spaced(table([
    ["Mission", "From", "Identical to the demo", "Different", "Flight"],
    [c("hover"), "–", "1.0 m for 20 s (" + c("--height 1.0 --hover-time 20") + ")", "–", "37 s"],
    [c("rectangle"), c("lps_positions.py"), "The same 7 waypoints and the onboard planner's move shape, as offsets "
     "from the take-off point", "Shortened to about the hover's length: half size (1 × 1 m), 3 s moves and 1 s holds "
     "instead of 6 s and 6 s (the same 0.73 m/s top speed), at 1.0 m instead of 1.5 m", "50 s"],
    [c("figure8"), c("eight_figure_sajid.py"), "Your exact curve: ±1 m × ±0.54 m, 8 s per lap, at 1.0 m, relative to "
     "the take-off point", "–", "32 s"],
    [c("helix"), c("helix_figure_sajid.py"), "Radius 0.5 m, 0.5 → 1.3 m, 2 turns of 8 s", "Smooth instead of 72 "
     "stop-and-go steps; heading held at 0, because the policies only hold heading 0", "41 s"],
], [0.12, 0.245, 0.285, 0.24, 0.11]))
story.append(P(
    "Your original scripts are untouched and still work on the stock firmware. They cannot be the comparison "
    "themselves: they use the drone's onboard planner and never send the keep-alive, so on a learned-controller "
    "image the motors stay off (or, with " + c("rlt.gate = 0") + ", the firmware silently flies its built-in PID "
    "instead of the policy)."))

story.append(H2("14.2 Settings you might change"))
story += spaced(table([
    ["Setting", "Current value", "How to change", "When"],
    ["Drone address", c("radio://0/80/2M/E7E7E7E7E7") + ", as in your demos", c("--uri") + " on every " +
     c("fly_lps.py") + " command, and " + c("URI=") + " in the terminal setup", "Your drone uses another address"],
    ["Anchor positions", c("new_lps_anchors.yaml") + " in " + c("~/RL_Project") + ": all 8 anchors",
     "Export again from cfclient's LPS tab, or " + c("--anchors FILE"), "An anchor is moved, fixed or replaced"],
    ["LPS mode", "TDoA2; the pre-flight check refuses any other", c("--lps-mode"),
     "Only if you switch the anchors to another mode"],
    ["Geofence", "x 0.50–4.54, y 1.50–5.30; heights from 0.3 m below to 1.5 m above the take-off reading. Checked "
     "before take-off only, never cuts the motors in flight (Section 4.1)", c("--margin") + ", " + c("--z-max"),
     "Rarely"],
    ["Take-off spot", "Anywhere with x 1.5–3.5, y 2.1–4.7: every mission is flown relative to the take-off point, and from "
     "there all four fit inside the geofence", "Move the drone; " + c("--start X Y") + " in the simulator",
     "Roughly the same area for every controller"],
    ["Hover", "1.0 m for 20 s in the comparison", c("--height") + ", " + c("--hover-time"), "–"],
    ["Rectangle", "Your demo's 7 waypoints as offsets from the take-off point at half size (1 × 1 m), 3 s moves "
     "and 1 s holds, 1.0 m", c("--height") + "; shape and timing in " + c("RECTANGLE_OFFSETS") + ", " +
     c("RECTANGLE_SCALE") + ", " + c("RECTANGLE_MOVE_S") + ", " + c("RECTANGLE_HOLD_S") + " (" + c("lps_common.py") +
     ")", "–"],
    ["Figure-eight", "Your curve, 8 s per lap, 1 lap, 1.0 m", c("--period") + ", " + c("--laps") + ", " +
     c("--scale") + ", " + c("--height"), "For example " + c("--laps 3") + " for more data per flight"],
    ["Helix", "Radius 0.5 m, 0.5 → 1.3 m, 2 turns of 8 s", c("--radius") + ", " + c("--climb") + ", " +
     c("--turns") + ", " + c("--period") + ", " + c("--height"), "–"],
    ["Safety", "Cuts the motors at 1.0 m off target or 60° tilt; no early landing below that", c("--max-error") +
     "; the rest in " + c("SafetyLimits") + " (" + c("lps_common.py") + ")", "Leave as is"],
    ["Battery", "≥ 2.5 V at rest to take off; lands at 2.5 V in flight; the firmware powers off after 5 s below "
     "3.0 V", c("--min-vbat"),
     "See the battery routine (Section 14.5)"],
    ["Simulator noise", "Your calibrated LPS noise ×1", c("--noise") + " (simulator only)",
     "Use 1.5 until it is recalibrated for TDoA2"],
    ["Learned-controller parameters", "Set automatically (Appendix C)", "–", "Never for this comparison"],
], [0.17, 0.33, 0.29, 0.21]))
story.append(bullets([
    "<b>Same settings everywhere.</b> Keep every setting identical in all three blocks. The comparison groups runs by "
    "the mission's full name, which includes the height, period and laps, so a changed setting shows up as a "
    "separate mission rather than mixing in.",
    "<b>The take-off point is the origin</b> of every mission: each target is an offset from where the drone "
    "stands, and heights count from whatever LPS reads there. The pre-flight check refuses only if, from that point, "
    "the mission would leave the geofence; from anywhere with x 1.5–3.5, y 2.1–4.7 all four missions fit.",
    "<b>Anchors:</b> before every flight the script checks that the drone ranges with exactly the anchors in the "
    "file, at the file's positions. Every run records its anchors, and the comparison warns when one mission mixes "
    "runs with different anchors.",
]))
story.append(callout(
    "warn", "If your flight area has a cage or a net",
    "The geofence only knows the anchors (Section 4.1), so it would not stop the drone hitting a cage or net inside "
    "them. Choose the take-off point so the mission stays clear of it, or ask for an option that fences the drone to "
    "the cage."))

story.append(H2("14.3 Rehearse in simulation"))
story.append(P("Optional, no drone needed. These all completed with the 8 anchors and the noise raised to ×1.5 "
               "for TDoA2:"))
story.append(code("""
cd ~/RL_Project/lps_flight
python3 sim_lps.py --policy raptor --noise 1.5 --mission hover --height 1.0 --hover-time 20
python3 sim_lps.py --policy raptor --noise 1.5 --mission rectangle
python3 sim_lps.py --policy raptor --noise 1.5 --mission helix
python3 sim_lps.py --policy raptor --noise 1.5 --mission figure8
python3 sim_lps.py --policy l2f --noise 1.5 --mission hover --height 1.0 --hover-time 20
python3 sim_lps.py --policy l2f --noise 1.5 --mission rectangle
python3 sim_lps.py --policy l2f --noise 1.5 --mission helix
python3 sim_lps.py --policy l2f --noise 1.5 --mission figure8
python3 compare_flights.py --sim
"""))
story += spaced(table([
    ["Mission", "RAPTOR", "Learning to Fly"],
    ["Hover, 1.0 m for 20 s", "6.7 cm (true 10.0 cm)", "14.2 cm (true 17.6 cm)"],
    ["Rectangle", "7.4 cm (true 11.1 cm)", "14.3 cm (true 20.1 cm)"],
    ["Figure-eight", "14.2 cm (true 16.3 cm)", "17.1 cm (true 16.2 cm)"],
    ["Helix", "7.4 cm (true 10.2 cm)", "14.6 cm (true 17.6 cm)"],
], [0.34, 0.33, 0.33]))
story.append(P("RMS error against the LPS estimate, as the real flights will measure it, with the simulator's true "
               "error in brackets; one run each. The stock PID cannot be simulated: its numbers come only from "
               "Block A.", "Small"))
story.append(figure(FIG_COMPARE, "Figure 4. One of the plots " + c("compare_flights.py") + " makes: your figure-eight "
                                 "in simulation. Left, the paths; middle, the distance from the target over the lap; "
                                 "right, the RMS error per run. Both policies swing wide at the ends of the loops."))

story.append(H2("14.4 Before every lab session"))
story.append(P("In every new terminal window, run once:"))
story.append(code("""
cd ~/RL_Project/lps_flight
PY=~/crazyflie/cfclient_venv/bin/python3
CFL=~/crazyflie/cfclient_venv/bin/cfloader
URI=radio://0/80/2M/E7E7E7E7E7
"""))
story.append(P(c("$PY") + " is the cfclient environment, which has cflib: use it for " + c("fly_lps.py") + ". Plain " +
               c("python3") + " has l2f: use it for " + c("sim_lps.py") + " and " + c("compare_flights.py") + "."))
story.append(numbered([
    "<b>Anchors:</b> power all eight anchors, in TDoA2 mode.",
    "<b>Radio:</b> close cfclient (it holds the radio) and plug in the Crazyradio.",
    "<b>Batteries:</b> one set of the four missions is about 2.7 min of flight (hover 37 s, rectangle 50 s, "
    "helix 41 s, figure-eight 32 s). Have 3–4 charged batteries and recharge between sets.",
    "<b>People:</b> keep everyone out of the anchor area during runs; bodies block the radio ranging.",
    "<b>Take-off spot:</b> start the live position readout below and put the drone on the floor anywhere with "
    "x 1.5–3.5, y 2.1–4.7, clear of obstacles. It needn't be the same spot every time.",
    "<b>Heading:</b> +x points from anchor 0 at (0, 1.0) towards anchor 7 at (5.04, 1.0). Put the drone down with its "
    "nose that way; the blue LEDs are at the back. Check it once in the same readout: push the drone 0.5 m straight "
    "forward, and x should rise by about 0.5 while y stays put.",
]))
story.append(P("The live position readout (on a learned-controller image, use " +
               c("$PY fly_lps.py --policy raptor --dry-run --watch 60") + " instead):"))
story.append(code("$PY fly_lps.py --controller pid --dry-run --watch 60"))
story.append(P("Its pre-flight output should include these lines:"))
story.append(code("""
  LPS mode running            : TDoA2
  anchors ranging             : 0 1 2 3 4 5 6 7  (anchor file: 0 1 2 3 4 5 6 7)
  geofence                    : x [0.50, 4.54]  y [1.50, 5.30]  z [-0.63, 1.17] m
                                (heights from the take-off reading)
"""))
story.append(P("The script resets the position estimate before every flight, so just keep the drone still until "
               "it prints " + c("converged") + "."))

story.append(H2("14.5 Block A: stock firmware (PID baseline)"))
story.append(code("""
$CFL flash ~/crazyflie/crazyflie-firmware/build/cf2.bin stm32-fw -w $URI
$PY fly_lps.py --controller pid --dry-run
"""))
story.append(P("Expect " + c("firmware : stock") + ", " + c("flying with : pid-stock") + ", the anchors line above "
               "and " + c("all checks passed") + ". Then fly this set three times:"))
story.append(code("""
$PY fly_lps.py --controller pid --mission hover --height 1.0 --hover-time 20
$PY fly_lps.py --controller pid --mission rectangle
$PY fly_lps.py --controller pid --mission helix
$PY fly_lps.py --controller pid --mission figure8
"""))
story.append(bullets([
    "<b>Each flight:</b> drone on the floor in the take-off area, facing +x; run the command, read the pre-flight "
    "output, type " +
    c("fly") + " and press Enter.",
    "<b>Aborting:</b> Ctrl-C once lands; Ctrl-C twice cuts the motors. On the stock firmware a cut also sends an "
    "emergency stop, which locks the drone until you power-cycle it.",
    "<b>No early landing:</b> the script keeps flying up to 1.0 m off target and then cuts the motors, so the drone "
    "drops. The stock PID trails the figure-eight by up to about 0.8 m.",
    "<b>Battery routine</b>, identical in every block so no controller gets fuller batteries: a fresh battery for "
    "hover + rectangle, then a fresh battery for helix + figure-eight.",
]))

story.append(H2("14.6 Block B: RAPTOR"))
story.append(code("""
$CFL flash ~/RL_Project/crazyflie-controller/build/cf2.bin stm32-fw -w $URI
$PY fly_lps.py --policy raptor --dry-run
$PY fly_lps.py --policy raptor
"""))
story.append(P("The last command is a short shakedown hover (0.5 m for 5 s); it forms its own group in the "
               "comparison. Then fly this set three times:"))
story.append(code("""
$PY fly_lps.py --policy raptor --mission hover --height 1.0 --hover-time 20
$PY fly_lps.py --policy raptor --mission rectangle
$PY fly_lps.py --policy raptor --mission helix
$PY fly_lps.py --policy raptor --mission figure8
"""))
story.append(callout(
    "warn", "No onboard safety net on this firmware",
    "The laptop's keep-alive is the only kill switch (Section 3). If the radio link drops, the motors stop within "
    "0.2 s and the drone falls, so keep the Crazyradio close and unobstructed."))
story.append(bullets([
    "<b>Labels:</b> the " + c("--policy") + " flag is the only label, because the drone cannot tell which policy it "
    "carries. Always flash before you switch flags.",
    "<b>Optional:</b> fly a slower figure-eight before the scored ones: " +
    c("$PY fly_lps.py --policy raptor --mission figure8 --period 12") + ".",
]))

story.append(H2("14.7 Block C: Learning to Fly"))
story.append(code("""
$CFL flash ~/RL_Project/crazyflie-controller-l2f/build/cf2.bin stm32-fw -w $URI
$PY fly_lps.py --policy l2f --dry-run
$PY fly_lps.py --policy l2f
"""))
story.append(P("Then fly this set three times:"))
story.append(code("""
$PY fly_lps.py --policy l2f --mission hover --height 1.0 --hover-time 20
$PY fly_lps.py --policy l2f --mission rectangle
$PY fly_lps.py --policy l2f --mission helix
$PY fly_lps.py --policy l2f --mission figure8
"""))
story.append(P("Expect it to sit 10–15 cm off the path, as in simulation, and keep its heading within about 15° of "
               "+x (Section 13.4)."))

story.append(H2("14.8 Compare the results"))
story.append(code("python3 compare_flights.py"))
story.append(bullets([
    "<b>Reads</b> every real flight in " + c("runs/") + "; add " + c("--since 20261012") + " to start from a given day.",
    "<b>Writes</b> " + c("runs/compare_<time>/") + " with " + c("summary.md") + ", " + c("comparison.csv") + " and "
    "one plot per mission (Figure 4).",
    "<b>Per flight</b>, each run also has its own folder " + c("runs/<time>_flight_<mission>_<controller>/") +
    " with " + c("flight.csv") + ", " + c("flight.png") + " and " + c("meta.json") + ".",
]))
story.append(P("To drop a spoiled run (someone walked through, the radio dropped), move it out before comparing:"))
story.append(code("""
mkdir -p ~/RL_Project/lps_flight/runs_excluded
mv runs/<folder> runs_excluded/
"""))
story.append(P("Decide that before you look at the numbers. A run that landed early because the controller could not "
               "keep up is a result, not a spoiled run: it shows as \"2 / 3 completed\". Afterwards, flash the stock "
               "firmware again for normal flying (Section 8.4). Plan on roughly an hour per block, including battery "
               "swaps."))

story.append(H2("14.9 Optional extra baselines"))
story.append(bullets([
    "<b>Stock Mellinger:</b> Block A with " + c("--controller mellinger") + ". It also uses the target's velocity "
    "and acceleration, which the stock PID ignores, so it is the fairer classic baseline on the figure-eight. Fly a "
    "hover first: it is tuned for motion capture.",
    "<b>PID inside the RAPTOR image:</b> in Block B, " + c("--controller pid") + " flies the firmware's PID through "
    "the same keep-alive pipeline as the policy, without reflashing.",
]))

# --- 15 troubleshooting
story.append(CondPageBreak(9 * cm))
story.append(H1("15. Troubleshooting"))
story += spaced(table([
    ["Symptom", "Likely cause", "What to do"],
    [c("cflib not found"), "Script started with python3", "Use " + c("~/crazyflie/cfclient_venv/bin/python3")],
    [c("l2f / foundation_policy not found"), "Simulator started with the cfclient venv", "Use " + c("python3")],
    [c("'ControllerTypeOot' undeclared") + " during the build", "Plain " + c("make") + " on macOS",
     "Use " + c("build_firmware.sh") + " (Section 7.2)"],
    ["cfloader cannot find the Crazyradio", "cfclient still open, or libusb not found",
     "Close cfclient; try the " + c("DYLD_LIBRARY_PATH") + " prefix (Section 8.3)"],
    ["\"Too many packets lost\"", "Radio firmware mismatch", "nRF firmware 2023.02 (Section 8.3)"],
    ["Dry run says " + c("firmware : stock") + " when you expected a policy", "Stock firmware still on the drone",
     "Flash the image (Section 8.1)"],
    [c("which policy image is flashed?"), c("fly_lps.py") + " on an rl-tools image without " + c("--policy"),
     "Add " + c("--policy raptor") + " or " + c("--policy l2f") + ", whichever you flashed"],
    [c("stock firmware has no learned policy"), "Stock firmware on the drone",
     "Flash a learned-controller image, or fly the baseline with " + c("--controller pid")],
    [c("LPS is running TWR, expected TDOA2"), "The anchors are not in TDoA2 mode",
     "Switch the anchors to TDoA2 (cfclient's LPS tab); the drone follows by itself"],
    [c("anchor N is in new_lps_anchors.yaml but is not ranging"), "That anchor is off, out of power or blocked",
     "Fix it; if it is gone for good, export the positions without it and re-fly every run you compare"],
    [c("anchor N: the drone uses (...), new_lps_anchors.yaml says (...)"), "The anchors and the file disagree",
     "Write the file's positions to the anchors (cfclient LPS tab), or export them to the file again"],
    [c("anchor N has not sent its position to the drone yet"), "Just after power-up", "Wait a few seconds, rerun"],
    [c("supervisor reports tumbled / locked / crashed"), "Stock firmware after a crash or a safety cut",
     "Power-cycle the drone"],
    ["The flash command cannot reach the drone", "The firmware is not answering on the radio",
     "Switch the drone off, hold its power button about 3 s until the blue LEDs blink, then run the flash command "
     "without " + c("-w radio://...")],
    ["Dry run: estimate did not converge", "Anchors off, wrong LPS mode, drone outside the anchors",
     "Check the anchors in cfclient's Loco Positioning tab"],
    ["Dry run: the estimate is moving", "LPS not settled", "Wait a few seconds and rerun"],
    [c("from this take-off point the mission leaves the geofence ..."), "The drone is too close to the edge the "
     "message names", "Move it away from that edge; all four missions fit from x 1.5–3.5, y 2.1–4.7"],
    [c("the take-off point (x, y) is outside the geofence"), "The drone stands outside x 0.50–4.54, y 1.50–5.30",
     "Move it inside"],
    ["Learning-to-Fly policy drifts or tips over after take-off", "Heading more than about 15° off +x, or a "
     "heavier drone than the paper's 27 g", "Realign carefully; expect larger offsets than RAPTOR (Section 13.4)"],
    ["Drone circles or spirals after take-off", "Heading not along +x at the estimator reset",
     "Land, realign the drone, rerun the script"],
    ["Hovers 5–15 cm below the target", "The policy's steady offset; more when heavier",
     "Expected; see Section 12.5"],
    ["Motors never start", "Keep-alives not arriving, or a parameter not set",
     "Read the dry-run output and the script's parameter step"],
    ["3D viewer page stays white", "ui-server not running, or no simulation streaming",
     "Start " + c("ui-server") + " and run the simulator with " + c("--ui")],
    [c("ui-server") + ": address already in use", "A viewer is already running",
     "Use it (open the page), or stop it: " + c("lsof -ti tcp:13337 | xargs kill")],
    ["A pasted command fails with \"unrecognized arguments\" or \"command not found: #\"",
     "zsh does not treat " + c("#") + " as a comment on pasted lines",
     "Paste only the command, or add " + c("setopt interactivecomments") + " to " + c("~/.zshrc")],
    ["Usual cfclient or high-level-commander flights do nothing", "Learned-controller firmware is flashed",
     "Flash the stock firmware (Section 8.4)"],
], [0.32, 0.32, 0.36]))

# --- appendices
story.append(PageBreak())
story.append(H1("Appendix A. fly_lps.py reference"))
story.append(P("Run with " + c("~/crazyflie/cfclient_venv/bin/python3 fly_lps.py [flags]") + " from " +
               c("~/RL_Project/lps_flight") + "."))
story += spaced(table([
    ["Flag", "Default", "Meaning"],
    [c("--controller"), "policy", "policy (the flashed rl-tools image), or pid, mellinger, indi, brescianini"],
    [c("--policy"), "", "raptor or l2f: which learned-policy image is flashed (labels the run); needed with "
     "--controller policy"],
    [c("--mission"), "hover", "hover, square, waypoints, rectangle, figure8, helix or lissajous"],
    [c("--height"), "0.5", "Take-off height above the start point [m]; rectangle 1.0, figure8 1.0, helix 0.5"],
    [c("--hover-time"), "5.0", "Hover after take-off [s]"],
    [c("--side"), "1.0", "Square side length [m]"],
    [c("--v-max"), "0.3", "Peak speed between waypoints [m/s]"],
    [c("--waypoint DX DY H"), "", "Offset from the take-off point and height above it [m]; repeat for more"],
    [c("--period"), "8 or 10", "Seconds per lap (figure8 8, lissajous 10) or per turn (helix 8)"],
    [c("--laps"), "1", "figure8 / lissajous laps"],
    [c("--scale"), "1.0", "figure8 / lissajous size (1 = ±1 m in x)"],
    [c("--radius") + ", " + c("--climb") + ", " + c("--turns"), "0.5, 0.8, 2", "Helix radius [m], climb [m], turns"],
    [c("--anchors"), c("../new_lps_anchors.yaml"), "Anchor file: geofence, plots and the pre-flight anchor check"],
    [c("--lps-mode"), "tdoa2", "LPS mode the anchors must be running: tdoa2, twr, tdoa3 or any"],
    [c("--margin"), "0.5", "Geofence inset from the anchor box [m]"],
    [c("--z-max"), "1.5", "Geofence ceiling above the floor reading [m]"],
    [c("--uri"), c("radio://0/80/2M/E7E7E7E7E7"), "Crazyflie radio address"],
    [c("--dry-run"), "off", "Checks and live position only; the motors never spin"],
    [c("--watch"), "10", "Seconds of live position in the dry run"],
    [c("--min-vbat"), "2.5", "Minimum resting battery voltage to take off [V]"],
    [c("--max-error"), "1.0", "Land when this far from the target for 0.3 s [m]; at 1.0 m the motor cut acts first"],
    [c("--yes"), "off", "Skip typing 'fly' (not recommended)"],
], [0.27, 0.27, 0.46]))
story.append(H1("Appendix B. sim_lps.py reference"))
story.append(P("Run with " + c("python3 sim_lps.py [flags]") + ". It accepts all the mission flags above, plus:"))
story += spaced(table([
    ["Flag", "Default", "Meaning"],
    [c("--start X Y"), "2.70 3.36", "True take-off point in the LPS frame"],
    [c("--noise"), "1.0", "Scale of the LPS estimate errors (0 = perfect state)"],
    [c("--mass-scale"), "1.0", "Mass relative to the simulator's 30.6 g Crazyflie"],
    [c("--yaw-error"), "0", "Heading error at the estimator reset [degrees]"],
    [c("--seed"), "0", "Random seed"],
    [c("--max-error"), "1.0", "As in " + c("fly_lps.py")],
    [c("--ui"), "off", "Stream to ui-server in real time"],
    [c("--sweep"), "off", "Robustness table instead of a single run"],
    [c("--seeds"), "4", "Runs per row in the sweep"],
    [c("--policy"), "raptor", "raptor, or l2f for the Learning-to-Fly paper policy (Section 13)"],
    [c("--actor ACTOR_H"), "the l2f copy", "With " + c("--policy l2f") + ": a different converted actor.h"],
    [c("--check-policy [ACTOR_H]"), "firmware blob", "Compare the Python RAPTOR with the firmware's policy"],
], [0.30, 0.20, 0.50]))
story.append(H1("Appendix C. Parameters set before each flight"))
story.append(P(c("fly_lps.py") + " writes these to the drone and reads each one back before take-off. They reset when "
               "the drone is switched off."))
story += spaced(table([
    ["Parameter", "Value", "Meaning"],
    [c("rlt.wn"), "0", "Normal mode: the target comes from the streamed setpoints"],
    [c("rlt.trigger"), "0", "Motors are gated by the learned-controller keep-alive packet"],
    [c("rlt.gate"), "1", "Without keep-alives the motors are off (not the PID fallback)"],
    [c("rlt.smo"), "0", "No motor override (the bench-test switch)"],
    [c("rlt.orig"), "0", "0: fly the learned policy; 1–4: the firmware's PID, Mellinger, INDI or Brescianini "
     "instead (" + c("--controller") + ")"],
    [c("rlt.ht"), "0", "Hand-test mode off"],
    [c("rlt.motor_warmup"), "1", "0.5 s at 25 % before the policy takes over"],
    [c("rlt.motor_div"), "1.0", "Full motor authority"],
    [c("rlt.pdlp"), "0.5", "Position error clip [m]"],
    [c("rlt.vdlp"), "2.0", "Velocity error clip [m/s]"],
    [c("rlt.vcmdm"), "1.0", "Velocity-command multiplier (only for velocity setpoints)"],
    [c("rlt.vcmdp"), "0.0", "Velocity-command position term (only for velocity setpoints)"],
    [c("stabilizer.controller"), "6", "Use the out-of-tree (learned) controller"],
], [0.30, 0.12, 0.58]))
story.append(P("The keep-alive is a CRTP packet on port 7 (generic commander), channel 1 (meta command), with the "
               "single payload byte 0x01. The target is a full-state setpoint (position, velocity and acceleration)."))
story.append(P("On the stock firmware none of the " + c("rlt.*") + " parameters exist. The script sets only " +
               c("stabilizer.controller") + " (1 PID, 2 Mellinger, 3 INDI, 4 Brescianini), sends an arming request "
               "(needed only if the firmware was built to require arming) and sends no keep-alives; the motors stay "
               "off until take-off."))

story.append(CondPageBreak(9 * cm))
story.append(H1("Appendix D. Firmware facts"))
story += spaced(table([
    ["Item", "Value"],
    ["App", c("rl-tools/crazyflie-controller") + " (out-of-tree controller)"],
    ["Firmware fork", c("rl-tools/crazyflie-firmware") + ", branch rltools-2026.08, commit d92f2b0 (15 September "
     "2026), CRTP protocol 12"],
    ["Controller selection", c("CONFIG_CONTROLLER_OOT=y") + ": the learned controller is chosen automatically"],
    ["Supervisor", "Disabled: " + c("canFly") + " is hard-coded to true and " + c("supervisorUpdate()") + " is "
     "commented out, so there is no arming, tumble detection or emergency stop"],
    ["Motor output", "Only the learned controller writes the motors (the stabilizer's own motor update is "
     "commented out)"],
    ["Policy", "RAPTOR, checkpoint " + c("logs/2025-04-19_16-16-17") + ", 22 inputs, 4 outputs"],
    ["Image", c("build/cf2.bin") + ", 534 KB: 52 % of flash, 73 % of RAM"],
    ["Learning-to-Fly image", c("crazyflie-controller-l2f/build/cf2.bin") + ", 482 KB: 47 % of flash, 74 % of RAM; "
     "the same firmware with the converted paper policy and " + c("ACTION_HISTORY_LENGTH = 32") + " (Section 13)"],
    ["Classic controllers inside", c("rlt.orig") + " 1–4 flies the firmware's PID, Mellinger, INDI or Brescianini "
     "through the same keep-alive pipeline as the policy"],
    ["Stock image", c("~/crazyflie/crazyflie-firmware/build/cf2.bin") + ": Bitcraze 2025.02 (+129 commits), "
     "arms itself, supervisor active. Its PID ignores the target velocity in position mode."],
], [0.25, 0.75]))

story.append(H1("Appendix E. Simulation results"))
story.append(P("Robustness sweep of the hover mission, 4 runs per row, errors measured between the <i>true</i> "
               "position and the target. A run is OK when it completes without any safety action, never tilts past "
               "60° and touches down slower than 2 m/s (about a 20 cm drop)."))
story += spaced(table([
    ["LPS noise", "Mass", "Heading error", "OK", "Hover RMS (median)", "Worst error", "Worst touchdown"],
    ["none", "×1.0", "0°", "4/4", "5.3 cm", "8.6 cm", "0.15 m/s"],
    ["none", "×1.1", "0°", "4/4", "9.2 cm", "10.6 cm", "0.20 m/s"],
    ["none", "×1.2", "0°", "4/4", "14.6 cm", "14.9 cm", "0.24 m/s"],
    ["yours", "×1.0", "0°", "4/4", "9.4 cm", "17.9 cm", "0.49 m/s"],
    ["yours", "×1.1", "0°", "4/4", "12.5 cm", "20.2 cm", "0.25 m/s"],
    ["yours", "×1.2", "0°", "4/4", "17.1 cm", "23.8 cm", "0.28 m/s"],
    ["2× yours", "×1.0", "0°", "4/4", "15.6 cm", "34.8 cm", "1.09 m/s"],
    ["2× yours", "×1.1", "0°", "4/4", "18.1 cm", "38.9 cm", "0.83 m/s"],
    ["2× yours", "×1.2", "0°", "4/4", "22.3 cm", "44.0 cm", "0.33 m/s"],
    ["yours", "×1.1", "15°", "4/4", "12.5 cm", "19.9 cm", "0.26 m/s"],
    ["yours", "×1.1", "30°", "4/4", "12.6 cm", "19.8 cm", "0.26 m/s"],
    ["yours", "×1.1", "60°", "0/4", "52.0 cm", "76.5 cm", "1.03 m/s"],
    ["yours", "×1.1", "90°", "0/4", "never hovered", "76.6 cm", "1.78 m/s"],
], [0.13, 0.09, 0.14, 0.08, 0.2, 0.16, 0.2]))
story.append(P("The square mission gives the same picture. Most of the hover error is the policy's own steady offset "
               "below the target, which grows with mass: with perfect state estimates the drone hovers 5.2 cm low at "
               "nominal mass. In the 60° and 90° rows the drone spiralled; the safety check landed it, and at 90° "
               "it also cut the motors after a tilt past 60°."))
story.append(P("The same sweep with the Learning-to-Fly paper policy (Section 13):"))
story += spaced(table([
    ["LPS noise", "Mass", "Heading error", "OK", "Hover RMS (median)", "Worst error", "Worst touchdown"],
    ["none", "×1.0", "0°", "4/4", "14.0 cm", "17.2 cm", "0.18 m/s"],
    ["none", "×1.1", "0°", "4/4", "18.2 cm", "23.6 cm", "0.24 m/s"],
    ["none", "×1.2", "0°", "4/4", "23.9 cm", "32.1 cm", "0.25 m/s"],
    ["yours", "×1.0", "0°", "4/4", "17.9 cm", "23.2 cm", "0.67 m/s"],
    ["yours", "×1.1", "0°", "4/4", "20.8 cm", "28.6 cm", "0.29 m/s"],
    ["yours", "×1.2", "0°", "4/4", "27.0 cm", "38.2 cm", "0.30 m/s"],
    ["2× yours", "×1.0", "0°", "4/4", "23.3 cm", "34.1 cm", "1.49 m/s"],
    ["2× yours", "×1.1", "0°", "4/4", "24.8 cm", "36.1 cm", "1.17 m/s"],
    ["2× yours", "×1.2", "0°", "4/4", "30.6 cm", "44.0 cm", "0.60 m/s"],
    ["yours", "×1.1", "15°", "4/4", "25.2 cm", "38.1 cm", "0.27 m/s"],
    ["yours", "×1.1", "30°", "0/4", "35.3 cm", "45.9 cm", "1.99 m/s"],
    ["yours", "×1.1", "60°", "0/4", "never hovered", "54.2 cm", "1.95 m/s"],
    ["yours", "×1.1", "90°", "0/4", "never hovered", "57.7 cm", "1.95 m/s"],
], [0.13, 0.09, 0.14, 0.08, 0.2, 0.16, 0.2]))
story.append(P("From 30° of heading error upwards it tipped past 60° and the safety check cut the motors in every "
               "run."))
story.append(P("<b>Test of the real flight script.</b> " + c("fly_lps.py") + " was also run unchanged against a fake "
               "Crazyflie whose firmware was this simulator. The dry run sent no target and no keep-alive. The full "
               "hover completed with 725 keep-alives in 14.5 s (exactly 50 Hz) and all 12 parameters confirmed. One "
               "Ctrl-C landed the drone; a second Ctrl-C cut the motors. Version 1.2 added tests of the stock-firmware "
               "path (no keep-alives, motors off until take-off, controller selected, arming requested, an emergency "
               "stop only after a cut) and of the anchor check (passes when the anchors match the file; refuses when "
               "an extra anchor appears, a position differs by 0.3 m, or an anchor stops). Version 1.3 added the LPS "
               "mode check (passes in TDoA2, refuses when TWR is running)."))
story.append(figure(FIG_SQUARE, "Figure 5. Simulated 1 m square at 0.5 m with your LPS noise. The drone tracks the "
                                "corners to within about 15 cm."))
story.append(figure(FIG_YAW60, "Figure 6. Simulated hover with a 60° heading error at the estimator reset. The "
                               "drone spirals outwards and hits the floor; the safety check lands it. This is why "
                               "the drone must start facing LPS +x."))

story.append(H1("Appendix F. LPS noise model"))
story.append(P("The simulator adds errors to the true state before the controller sees it, mimicking the onboard "
               "Kalman estimate fed by LPS. The values come from your logs " + c("~/crazyflie/flight_data_full.csv") +
               " and " + c("flight_data_full_new.csv") + " (TWR, 8 anchors, January 2026):"))
story.append(bullets([
    "Measured distances to each anchor scatter 0.10–0.19 m around the onboard estimate, with per-anchor biases of "
    "−0.02 to −0.19 m.",
    "The estimate itself moves only about 1.2 cm (x, y) and 2 cm (z) between 10 Hz samples in hover.",
    "So the estimate has small fast noise on top of a slowly wandering bias of a few cm.",
]))
story += spaced(table([
    ["Error", "Model", "Size at noise ×1"],
    ["Position, fast", "White noise", "0.8 cm (x, y), 1.4 cm (z)"],
    ["Position, slow", "Random walk returning to zero (time constant 5 s)", "4 cm (x, y), 5 cm (z)"],
    ["Velocity, fast", "White noise", "3 cm/s"],
    ["Velocity, slow", "Random walk returning to zero (time constant 0.5 s)", "2 cm/s"],
    ["Orientation", "White noise", "0.3°"],
    ["Rotation rates", "White noise", "0.01 rad/s"],
    ["Heading", "Constant offset, " + c("--yaw-error"), "0° unless set"],
], [0.22, 0.5, 0.28]))
story.append(P(c("--noise") + " scales every random term (0 = perfect state, 2 = twice your LPS). To recalibrate, log "
               "the anchor distances (" + c("ranging.distance0") + " to " + c("ranging.distance7") + ") with the "
               "estimate, as your earlier scripts did, and compare them with the distances computed from the anchor "
               "positions."))
story.append(P("This model was calibrated in TWR with the original 8-anchor layout. The anchors now run TDoA2, "
               "usually somewhat noisier, so rehearse with " + c("--noise 1.5") + " until the model is recalibrated "
               "from TDoA2 flight logs."))

story.append(H1("Appendix G. Differences from the paper"))
story += spaced(table([
    ["", "In the paper", "In this setup"],
    ["Training code", "TD3 with an asymmetric critic, curriculum and action history, in " +
     c("learning-to-fly"), "Cloned to " + c("~/RL_Project/learning-to-fly") + ", not built. The " + c("l2f") +
     " package has no training code."],
    ["Simulator", "L2F as of 2023", "Current L2F (" + c("l2f") + " 2.0.18)"],
    ["Crazyflie model", "27 g; motor time constant 0.15 s", "30.6 g; 0.055 s speeding up, 0.25 s slowing down"],
    ["Policy inputs", "Position, orientation, velocities + last 32 actions (146 numbers)",
     "RAPTOR: last action only (22 numbers); " + c("l2f") + " default: last 16 actions"],
    ["Training noise", "1 mm position, 2 mm/s velocity (Vicon level)", "None by default in " + c("l2f")],
    ["Disturbances", "Random force (5 % of weight) and torque", "Off by default in " + c("l2f")],
    ["Policy on the drone", "MLP, two hidden layers of 64, trained about 18 s for one Crazyflie",
     "RAPTOR, a recurrent policy trained for many drones (a later paper), or the paper's own policy, converted "
     "into a second image (Section 13)"],
    ["Firmware", c("learning_to_fly_controller"), c("crazyflie-controller") + " (2026); runs any action-history "
     "length. The paper's policy runs in a copy, " + c("crazyflie-controller-l2f")],
    ["Positioning", "Vicon motion capture", "LPS with 8 anchors in TDoA2, roughly 10–50× noisier"],
    ["Real tests", "20 s position control; figure-eight with periods 15, 5.5 and 3.5 s",
     "Hover, square, waypoints, your three demos and the papers' figure-eight; not flown yet"],
    ["Reported tracking error", "RMSE 0.08 / 0.17 / 0.24 m (slow / normal / fast figure-eight)",
     "Not measured yet; against LPS rather than ground truth (Section 12.4)"],
], [0.18, 0.41, 0.41]))
story.append(P("The current RLtools TD3 recipe (" + c("src/rl/zoo/l2f/td3.h") + ") has changed too: two hidden layers "
               "of 32, ReLU, a 16-step action history, no observation noise and 400,000 training steps."))

story.append(H1("Appendix H. Glossary"))
story += spaced(table([
    ["Term", "Meaning"],
    ["L2F", "\"Learning to Fly\": the quadrotor simulator from the paper, now part of RLtools and available as the "
     "Python package " + c("l2f") + "."],
    ["RLtools", "The C++ deep-learning library used to train the policies and run them on the Crazyflie."],
    ["Policy", "The neural network that maps the drone's state to motor commands."],
    ["RAPTOR", "A pretrained policy that adapts to the drone it is flying; the one in the firmware."],
    ["Target / setpoint", "Where the drone should be (and how fast it should move) at each moment."],
    ["Keep-alive", "The small packet that must arrive at least every 200 ms for the motors to run."],
    ["Geofence", "The box the drone may fly in: 0.5 m inside the area enclosed by both anchor layers."],
    ["Stock firmware", "Bitcraze's standard Crazyflie firmware, with the PID, Mellinger, INDI and Brescianini "
     "controllers and the supervisor."],
    ["PID", "The stock firmware's default controller: nested proportional-integral-derivative loops for position, "
     "velocity, attitude and rotation rates."],
    ["Mellinger", "A geometric tracking controller in the stock firmware that also uses the target's velocity and "
     "acceleration."],
    ["DOP", "Dilution of precision: how much the anchor geometry amplifies ranging errors into position errors."],
    ["TWR", "Two-way ranging: the LPS mode in which the drone measures its distance to each anchor."],
    ["TDoA2", "Time difference of arrival: the LPS mode in which the anchors transmit and the drone only listens; "
     "the one used now."],
    ["Kalman filter", "The onboard estimator that fuses LPS distances with the motion sensors."],
    ["Out-of-tree controller", "A controller compiled into the firmware from outside the main firmware source."],
    ["Software in the loop", "Running the real flight code against a simulated drone."],
], [0.25, 0.75]))

story.append(H1("Appendix I. References"))
story.append(numbered([
    "J. Eschmann, D. Albani and G. Loianno, \"Learning to Fly in Seconds,\" <i>IEEE Robotics and Automation "
    "Letters</i>, vol. 9, no. 7, pp. 6336–6343, July 2024. doi:10.1109/LRA.2024.3396025",
    "\"RAPTOR: A Foundation Policy for Quadrotor Control,\" arXiv:2509.11481, 2025. Project page: raptor.rl.tools",
    "Paper code: github.com/arplaboratory/learning-to-fly",
    "L2F Python package: github.com/rl-tools/l2f (" + c("pip install l2f") + ")",
    "Learned-controller firmware: github.com/rl-tools/crazyflie-controller",
    "RLtools: github.com/rl-tools/rl-tools",
    "Bitcraze documentation for the Crazyflie and the Loco Positioning System: bitcraze.io",
], style="Small"))



def glue(flowables):
    """Keep each heading, and each intro line ending in ':', on the same page as the block after it.
    (ReportLab's keepWithNext does not apply when the next block is itself a KeepTogether.)"""
    def lead(f):
        return isinstance(f, Paragraph) and (f.style.name in ("H1", "H2", "H3") or
                                             (f.style.name == "Body" and f.getPlainText().rstrip().endswith(":")))
    out, i = [], 0
    while i < len(flowables):
        group = []
        while i < len(flowables) and lead(flowables[i]):
            group.append(flowables[i])
            i += 1
        if not group:
            out.append(flowables[i])
            i += 1
            continue
        if i < len(flowables) and not isinstance(flowables[i], (PageBreak, CondPageBreak, NextPageTemplate)):
            nxt = flowables[i]
            i += 1
            if isinstance(nxt, Table) and nxt.wrap(FRAME_W, A4[1])[1] > 12 * cm:
                # a long table may start under its heading and continue on the next page, rather than jumping
                # to a new page and leaving most of this one blank
                for f in group:
                    f.keepWithNext = 0
                out += [CondPageBreak(6 * cm)] + group + [nxt]
            else:
                out.append(KeepTogether(group + (list(nxt._content) if isinstance(nxt, KeepTogether) else [nxt])))
        else:
            out.extend(group)
    return out

# ----------------------------------------------------------------------------- build
doc = GuideDoc(OUT)
doc.multiBuild(glue(story))
print("wrote", OUT, os.path.getsize(OUT), "bytes")
