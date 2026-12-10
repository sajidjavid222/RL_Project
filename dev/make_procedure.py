"""Build ~/RL_Project/Comparison_Flight_Procedure.pdf: the lab procedure for the stock-PID / RAPTOR / L2F comparison."""
import os
from xml.sax.saxutils import escape

import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, ListFlowable, ListItem,
                                PageBreak, PageTemplate, Paragraph, Preformatted, Spacer, Table, TableStyle)

HOME = os.path.expanduser("~")
OUT = os.path.join(HOME, "RL_Project", "Comparison_Flight_Procedure.pdf")
FIG_TRAJ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "trajectories_pdf.png")
DATE = "12 October 2026"

# ----------------------------------------------------------------------------- fonts and styles (as in the guide)
TTF = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
for name, file in [("DejaVu", "DejaVuSans.ttf"), ("DejaVu-Bold", "DejaVuSans-Bold.ttf"),
                   ("DejaVu-Oblique", "DejaVuSans-Oblique.ttf"), ("DejaVu-BoldOblique", "DejaVuSans-BoldOblique.ttf"),
                   ("DejaVuMono", "DejaVuSansMono.ttf"), ("DejaVuMono-Bold", "DejaVuSansMono-Bold.ttf")]:
    pdfmetrics.registerFont(TTFont(name, os.path.join(TTF, file)))
pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu-Oblique",
                              boldItalic="DejaVu-BoldOblique")
pdfmetrics.registerFontFamily("DejaVuMono", normal="DejaVuMono", bold="DejaVuMono-Bold", italic="DejaVuMono",
                              boldItalic="DejaVuMono-Bold")

NAVY = colors.HexColor("#1F3A5F")
BLUE = colors.HexColor("#2E6DA4")
INK = colors.HexColor("#1D2329")
MUTED = colors.HexColor("#5B6670")
RULE = colors.HexColor("#C9D3DC")
CODE_BG = colors.HexColor("#F2F4F7")
ZEBRA = colors.HexColor("#F6F8FA")

S = {}
S["Body"] = ParagraphStyle("Body", fontName="DejaVu", fontSize=9.6, leading=13.6, textColor=INK, spaceAfter=6,
                           allowWidows=0, allowOrphans=0)
S["Small"] = ParagraphStyle("Small", parent=S["Body"], fontSize=8.4, leading=11.2, textColor=MUTED)
S["Caption"] = ParagraphStyle("Caption", parent=S["Body"], fontSize=8.4, leading=11.2, textColor=MUTED,
                              spaceBefore=3, spaceAfter=10)
S["H1"] = ParagraphStyle("H1", fontName="DejaVu-Bold", fontSize=14.5, leading=18.5, textColor=NAVY,
                         spaceBefore=8, spaceAfter=6, keepWithNext=1)
S["H2"] = ParagraphStyle("H2", fontName="DejaVu-Bold", fontSize=11, leading=14.5, textColor=BLUE,
                         spaceBefore=8, spaceAfter=4, keepWithNext=1)
S["Code"] = ParagraphStyle("Code", fontName="DejaVuMono", fontSize=7.9, leading=10.6, textColor=INK)
S["Cell"] = ParagraphStyle("Cell", fontName="DejaVu", fontSize=8.4, leading=10.9, textColor=INK)
S["CellHead"] = ParagraphStyle("CellHead", parent=S["Cell"], fontName="DejaVu-Bold", textColor=colors.white)
S["CalloutTitle"] = ParagraphStyle("CalloutTitle", parent=S["Body"], fontName="DejaVu-Bold", spaceAfter=3)
S["CalloutBody"] = ParagraphStyle("CalloutBody", parent=S["Body"], fontSize=9.1, leading=12.6, spaceAfter=3)
S["Title"] = ParagraphStyle("Title", fontName="DejaVu-Bold", fontSize=23, leading=28, textColor=NAVY, spaceAfter=4)
S["Subtitle"] = ParagraphStyle("Subtitle", fontName="DejaVu", fontSize=12.5, leading=17, textColor=BLUE,
                               spaceAfter=4)

CALLOUTS = {
    "warn": (colors.HexColor("#FDF0EE"), colors.HexColor("#C0392B")),
    "note": (colors.HexColor("#EEF4FB"), colors.HexColor("#2E6DA4")),
    "ok": (colors.HexColor("#EEF7F0"), colors.HexColor("#2E8B57")),
}
FRAME_W = A4[0] - 4 * cm


def c(text):
    """Inline code."""
    return f'<font name="DejaVuMono" size="8.4" color="#8A1C3C">{escape(text)}</font>'


def P(text, style="Body"):
    return Paragraph(text, S[style])


def H1(text):
    return Paragraph(text, S["H1"])


def H2(text):
    return Paragraph(text, S["H2"])


def bullets(items, style="Body"):
    flow = [ListItem(Paragraph(i, S[style]) if isinstance(i, str) else i, leftIndent=14, value="•") for i in items]
    return ListFlowable(flow, bulletType="bullet", start="•", leftIndent=14, bulletFontName="DejaVu",
                        bulletFontSize=9, spaceAfter=4)


def numbered(items, start=1):
    flow = [ListItem(Paragraph(i, S["Body"]) if isinstance(i, str) else i, leftIndent=16) for i in items]
    return ListFlowable(flow, bulletType="1", start=start, leftIndent=16, bulletFontName="DejaVu-Bold",
                        bulletFontSize=9, spaceAfter=4)


def code(text):
    t = Table([[Preformatted(text.strip("\n"), S["Code"])]], colWidths=[FRAME_W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CODE_BG), ("BOX", (0, 0), (-1, -1), 0.5, RULE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return KeepTogether([t, Spacer(1, 7)])


def callout(kind, title, *body):
    bg, edge = CALLOUTS[kind]
    content = [Paragraph(title, S["CalloutTitle"])] + [Paragraph(b, S["CalloutBody"]) if isinstance(b, str) else b
                                                       for b in body]
    t = Table([[content]], colWidths=[FRAME_W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, edge),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return KeepTogether([t, Spacer(1, 8)])


def table(rows, widths, head=True):
    data = [[Paragraph(str(cell), S["CellHead" if head and r == 0 else "Cell"]) for cell in row]
            for r, row in enumerate(rows)]
    t = Table(data, colWidths=[w * FRAME_W for w in widths], repeatRows=1 if head else 0, hAlign="LEFT")
    cmds = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
            ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if head:
        cmds.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    for r in range(1 if head else 0, len(rows)):
        if r % 2 == 0:
            cmds.append(("BACKGROUND", (0, r), (-1, r), ZEBRA))
    t.setStyle(TableStyle(cmds))
    return t


def figure(path, caption, width=FRAME_W):
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(path).getSize()
    return KeepTogether([Image(path, width=width, height=width * ih / iw), Paragraph(caption, S["Caption"])])


class ProcedureDoc(BaseDocTemplate):
    def __init__(self, path):
        super().__init__(path, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2.0 * cm,
                         bottomMargin=1.8 * cm, title="Comparison flights: lab procedure",
                         subject="Stock PID vs RAPTOR vs Learning to Fly on the demo trajectories", creator="ReportLab")
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="body",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id="body", frames=[frame], onPage=self._page)])
        self._heading_no = 0

    def beforeDocument(self):
        self._heading_no = 0

    def _page(self, canv, doc):
        canv.saveState()
        if doc.page == 1:
            canv.setFillColor(NAVY)
            canv.rect(0, A4[1] - 0.9 * cm, A4[0], 0.9 * cm, stroke=0, fill=1)
        else:
            canv.setStrokeColor(RULE)
            canv.setLineWidth(0.5)
            canv.line(2 * cm, A4[1] - 1.35 * cm, A4[0] - 2 * cm, A4[1] - 1.35 * cm)
            canv.setFont("DejaVu", 7.8)
            canv.setFillColor(MUTED)
            canv.drawString(2 * cm, A4[1] - 1.2 * cm, "Comparison flights  ·  lab procedure")
            canv.drawRightString(A4[0] - 2 * cm, A4[1] - 1.2 * cm, DATE)
        canv.setFont("DejaVu", 7.8)
        canv.setFillColor(MUTED)
        canv.drawCentredString(A4[0] / 2, 1.0 * cm, f"{doc.page}")
        canv.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ("H1", "H2"):
            self._heading_no += 1
            key = f"h{self._heading_no}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(flowable.getPlainText(), key, level=0 if flowable.style.name == "H1" else 1,
                                      closed=False)


def glue(flowables):
    """Keep headings and intro lines ending in ':' with the block after them; long tables may still split."""
    def lead(f):
        return isinstance(f, Paragraph) and (f.style.name in ("H1", "H2") or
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
        if i < len(flowables) and not isinstance(flowables[i], (PageBreak, CondPageBreak)):
            nxt = flowables[i]
            i += 1
            if isinstance(nxt, Table) and nxt.wrap(FRAME_W, A4[1])[1] > 10 * cm:
                for f in group:
                    f.keepWithNext = 0
                out += [CondPageBreak(6 * cm)] + group + [nxt]
            else:
                out.append(KeepTogether(group + (list(nxt._content) if isinstance(nxt, KeepTogether) else [nxt])))
        else:
            out.extend(group)
    return out


# ----------------------------------------------------------------------------- content
story = [Spacer(1, 0.3 * cm),
         P("Comparison flights", "Title"),
         P("Stock PID vs RAPTOR vs Learning to Fly on your demo trajectories", "Subtitle"),
         P("Lab procedure · Crazyflie 2.1 with the Loco Positioning deck (8 anchors, TDoA2) · " + DATE, "Small"),
         Spacer(1, 8),
         P("You don't need to change any code for the comparison; the defaults already reproduce your demos. Per "
           "flight you choose only three things: which firmware is flashed, the " + c("--controller") + " or " +
           c("--policy") + " flag, and where the drone sits. Everything else should stay the same across all three "
           "firmware blocks.")]
story.append(table([
    ["Block", "Controller", "Flag", "Firmware image"],
    ["A", "PID, stock firmware", c("--controller pid"), c("~/crazyflie/crazyflie-firmware/build/cf2.bin")],
    ["B", "RAPTOR", c("--policy raptor"), c("~/RL_Project/crazyflie-controller/build/cf2.bin")],
    ["C", "Learning to Fly", c("--policy l2f"), c("~/RL_Project/crazyflie-controller-l2f/build/cf2.bin")],
], [0.085, 0.165, 0.19, 0.56]))
story += [Spacer(1, 6),
          P("Each block flies the four trajectories (hover, rectangle, helix, figure-eight; see the last page) three "
            "times: 12 scored flights per block, 36 in all. Plan on roughly an hour per block, including battery "
            "swaps. Runs flown before the switch to TDoA2 are kept in " + c("lps_flight/runs_excluded/twr_7anchors/") +
            " and are not compared.")]

# 0
story.append(H1("0. Terminal setup (once in every new terminal window)"))
story.append(code("""
cd ~/RL_Project/lps_flight
PY=~/crazyflie/cfclient_venv/bin/python3
CFL=~/crazyflie/cfclient_venv/bin/cfloader
URI=radio://0/80/2M/E7E7E7E7E7
"""))
story.append(bullets([
    "<b>" + c("$PY") + "</b> is the cfclient environment, which has cflib. Use it for " + c("fly_lps.py") + ".",
    "<b>Plain " + c("python3") + "</b> has l2f. Use it for " + c("sim_lps.py") + " and " + c("compare_flights.py") + ".",
    "<b>Paste commands exactly as written.</b> Your zsh breaks on " + c("#") + " comments, so the blocks below have "
    "none.",
]))

# 1
story.append(H1("1. Settings you might change"))
story.append(table([
    ["Setting", "Current value", "How to change", "When"],
    ["Drone address", c("radio://0/80/2M/E7E7E7E7E7") + ", same as your demos", c("--uri") + " on every " +
     c("fly_lps.py") + " command, and edit " + c("URI="), "Your drone uses another address"],
    ["Anchor positions", c("new_lps_anchors.yaml") + " in " + c("~/RL_Project") + ": all 8 anchors",
     "Export again from cfclient's LPS tab, or " + c("--anchors FILE"), "An anchor is moved, fixed or replaced"],
    ["LPS mode", "TDoA2; the pre-flight check refuses any other", c("--lps-mode"),
     "Only if you switch the anchors to another mode"],
    ["Geofence", "0.5 m inside the area both anchor layers enclose: x 0.50–4.54, y 1.50–5.30; heights from 0.3 m "
     "below to 1.5 m above the take-off reading. Checked before take-off only; it never cuts the motors in flight",
     c("--margin") + ", " + c("--z-max"),
     "Rarely (see the box note below)"],
    ["Take-off spot", "Anywhere with x 1.5–3.5, y 2.1–4.7: every mission is flown relative to the take-off point, and from "
     "there all four fit inside the geofence", "Move the drone; " + c("--start X Y") + " in the simulator",
     "Roughly the same area for every controller"],
    ["Hover", "1.0 m for 20 s in the comparison", c("--height") + ", " + c("--hover-time"), "–"],
    ["Rectangle", "Your demo's 7 waypoints as offsets from the take-off point at half size (1 × 1 m), 3 s moves "
     "+ 1 s holds, 1.0 m", c("--height") + "; shape and timing in " + c("lps_common.py") + " (" +
     c("RECTANGLE_SCALE") + ", " + c("RECTANGLE_MOVE_S") + ", " + c("RECTANGLE_HOLD_S") + ")", "–"],
    ["Figure-eight", "Your curve, ±1 m × ±0.54 m, 8 s per lap, 1 lap, 1.0 m", c("--period") + ", " + c("--laps") +
     ", " + c("--scale") + ", " + c("--height"), "E.g. " + c("--laps 3") + " for more data per flight"],
    ["Helix", "Radius 0.5 m, 0.5 → 1.3 m, 2 turns of 8 s", c("--radius") + ", " + c("--climb") + ", " +
     c("--turns") + ", " + c("--period") + ", " + c("--height"), "–"],
    ["Safety", "Cuts the motors at 1.0 m off target or 60° tilt; no early landing below that", c("--max-error") +
     " (now 1.0 m); the rest in " + c("lps_common.py") + " (" + c("SafetyLimits") + ")", "Leave as is"],
    ["Battery", "Needs ≥ 2.5 V at rest to take off; lands at 2.5 V in flight. The firmware switches the drone off "
     "after 5 s below 3.0 V, whatever these say", c("--min-vbat") + "; in flight " + c("SafetyLimits") +
     " (" + c("lps_common.py") + ")", "Charge fully for fair runs (step 3)"],
    ["Simulator noise", "Your calibrated LPS noise ×1", c("--noise") + " (simulator only)",
     "Use 1.5 until it is recalibrated for TDoA2"],
    ["Learned-controller parameters", "Set automatically (" + c("fly_lps.py") + ", " + c("RLT_PARAMS") + ")", "–",
     "Never for this comparison"],
], [0.16, 0.34, 0.29, 0.21]))
story.append(Spacer(1, 6))
story.append(bullets([
    "<b>Same settings everywhere:</b> keep every setting identical in all three blocks. The comparison groups runs "
    "by the mission's full name, which includes height, period and laps, so a changed setting shows up as a "
    "separate mission rather than mixing in.",
    "<b>The take-off point is the origin</b> of every mission: each target is an offset from where the drone "
    "stands, and heights count from whatever LPS reads there (0.1–0.2 m in TWR, −0.33 m in your first TDoA2 try). "
    "The pre-flight check refuses only if, from that point, the mission would leave the geofence; from anywhere with "
    "x 1.5–3.5, y 2.1–4.7 all four missions fit.",
    "<b>Anchors:</b> before every flight the script checks that the drone ranges with exactly the anchors in the "
    "file, at the file's positions, and refuses otherwise. Every run records its anchors, and the comparison warns "
    "if one mission mixes runs with different anchors.",
]))
story.append(callout(
    "warn", "If your flight area has a cage or a net",
    "The geofence only knows the anchors (x 0.50–4.54, y 1.50–5.30), so it wouldn't stop the drone hitting a cage or "
    "net inside them. Choose the take-off point so the mission stays clear of it, or ask for an option that fences "
    "the drone to the cage."))

# 2
story.append(H1("2. Simulator rehearsal (optional, no drone)"))
story.append(P("All 8 completed with the 8 anchors and 1.5× noise (the noise model was measured in TWR; TDoA2 is "
               "usually somewhat noisier):"))
story.append(code("""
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

# 3
story.append(H1("3. Before every lab session"))
story.append(numbered([
    "<b>Anchors:</b> power all eight anchors, in TDoA2 mode.",
    "<b>Radio:</b> close cfclient (it holds the radio) and plug in the Crazyradio.",
    "<b>Batteries:</b> one set of the four missions is about 2.7 min of flight (hover 37 s, rectangle 50 s, "
    "helix 41 s, figure-eight 32 s). Have 3–4 batteries, charge them fully and recharge between sets: start each "
    "battery pair at about 4.1 V or more (full is 4.15–4.2 V). The script only refuses below 2.5 V, but half-charged "
    "batteries starve the controllers: your stock-PID flights at 3.8–3.9 V needed 82–94 % thrust, and one rectangle "
    "swung ±0.35 m in height.",
    "<b>People:</b> keep everyone out of the anchor area during runs, because bodies block the radio ranging.",
]))
story.append(numbered([
    "<b>Take-off spot:</b> start the live position readout below (on the RAPTOR or L2F firmware, use " +
    c("$PY fly_lps.py --policy raptor --dry-run --watch 60") + " instead) and put the drone on the floor anywhere "
    "with x 1.5–3.5, y 2.1–4.7, clear of obstacles. It needn't be the same spot every time: every mission is flown relative to "
    "wherever the drone takes off.",
], start=5))
story.append(code("$PY fly_lps.py --controller pid --dry-run --watch 60"))
story.append(P("The pre-flight output should include:"))
story.append(code("""
  LPS mode running            : TDoA2
  anchors ranging             : 0 1 2 3 4 5 6 7  (anchor file: 0 1 2 3 4 5 6 7)
  geofence                    : x [0.50, 4.54]  y [1.50, 5.30]  z [-0.63, 1.17] m
                                (heights from the take-off reading)
"""))
story.append(numbered([
    "<b>Heading:</b> +x points from anchor 0 at (0, 1.0) towards anchor 7 at (5.04, 1.0). Put the drone down with "
    "its nose that way; the blue LEDs are at the back. Check it once in the same readout: push the drone 0.5 m "
    "straight forward, and x should rise by about 0.5 while y stays put. The script resets the position estimate "
    "itself before every flight, so just keep the drone still until it prints " + c("converged") + ".",
], start=6))

# 4
story.append(H1("4. Block A: stock firmware (PID baseline)"))
story.append(code("""
$CFL flash ~/crazyflie/crazyflie-firmware/build/cf2.bin stm32-fw -w $URI
$PY fly_lps.py --controller pid --dry-run
"""))
story.append(P("Expect " + c("firmware : stock") + ", " + c("flying with : pid-stock") + ", the LPS mode and anchors "
               "lines from step 3, and " + c("all checks passed") + ". Then fly this set <b>3 times</b>:"))
story.append(code("""
$PY fly_lps.py --controller pid --mission hover --height 1.0 --hover-time 20
$PY fly_lps.py --controller pid --mission rectangle
$PY fly_lps.py --controller pid --mission helix
$PY fly_lps.py --controller pid --mission figure8
"""))
story.append(bullets([
    "<b>Each flight:</b> drone on the floor in the take-off area, facing +x; run the command, read the pre-flight "
    "output, type " +
    c("fly") + ", press Enter.",
    "<b>Aborting:</b> Ctrl-C once lands; Ctrl-C twice cuts the motors. After a cut on the stock firmware, "
    "power-cycle the drone, because the emergency stop locks it.",
    "<b>No early landing:</b> the script keeps flying up to 1.0 m off target, then cuts the motors and the drone "
    "drops. The stock PID trails the figure-eight by up to about 0.8 m.",
    "<b>Battery routine</b> (identical in every block, so no controller gets fuller batteries): fresh battery for "
    "hover + rectangle, then a fresh battery for helix + figure-eight.",
]))

# 5
story.append(H1("5. Block B: RAPTOR"))
story.append(code("""
$CFL flash ~/RL_Project/crazyflie-controller/build/cf2.bin stm32-fw -w $URI
$PY fly_lps.py --policy raptor --dry-run
$PY fly_lps.py --policy raptor
"""))
story.append(P("The last command is a short shakedown hover (0.5 m for 5 s); it's kept separate from the comparison. "
               "Then fly the set <b>3 times</b>:"))
story.append(code("""
$PY fly_lps.py --policy raptor --mission hover --height 1.0 --hover-time 20
$PY fly_lps.py --policy raptor --mission rectangle
$PY fly_lps.py --policy raptor --mission helix
$PY fly_lps.py --policy raptor --mission figure8
"""))
story.append(callout(
    "warn", "No automatic safety net on this firmware",
    "The laptop's keep-alive is the only kill switch. If the radio link drops, the motors stop within 0.2 s and the "
    "drone falls, so keep the Crazyradio close and unobstructed."))
story.append(bullets([
    "<b>Labels:</b> the " + c("--policy") + " flag is the only label, because the drone can't tell which policy it "
    "carries. Always flash before you switch flags.",
    "<b>Optional:</b> fly a slower figure-eight before the scored ones: " +
    c("$PY fly_lps.py --policy raptor --mission figure8 --period 12") + ".",
]))

# 6
story.append(H1("6. Block C: Learning to Fly"))
story.append(code("""
$CFL flash ~/RL_Project/crazyflie-controller-l2f/build/cf2.bin stm32-fw -w $URI
$PY fly_lps.py --policy l2f --dry-run
$PY fly_lps.py --policy l2f
"""))
story.append(P("Then fly this set <b>3 times</b>:"))
story.append(code("""
$PY fly_lps.py --policy l2f --mission hover --height 1.0 --hover-time 20
$PY fly_lps.py --policy l2f --mission rectangle
$PY fly_lps.py --policy l2f --mission helix
$PY fly_lps.py --policy l2f --mission figure8
"""))
story.append(P("Expect it to sit 10–15 cm off the path, as in simulation, and keep its heading within about 15° of +x."))

# 7
story.append(H1("7. Compare"))
story.append(code("python3 compare_flights.py"))
story.append(bullets([
    "<b>What it reads:</b> every real flight in " + c("runs/") + ". Add " + c("--since 20261012") + " to start from "
    "a given day.",
    "<b>What it writes:</b> " + c("runs/compare_<time>/") + ", containing " + c("summary.md") + ", " +
    c("comparison.csv") + " and one plot per mission. It warns if the runs of one mission didn't all use the same "
    "anchors.",
    "<b>Per-flight files:</b> each flight also has its own folder " + c("runs/<time>_flight_<mission>_<controller>/") +
    " with " + c("flight.csv") + ", " + c("flight.png") + " and " + c("meta.json") + ".",
]))
story.append(P("To drop a spoiled run (someone walked through, the radio dropped), move it out before comparing:"))
story.append(code("""
mkdir -p ~/RL_Project/lps_flight/runs_excluded
mv runs/<folder> runs_excluded/
"""))
story.append(P("Decide that before you look at the numbers. A run that landed early because the controller couldn't "
               "keep up is a result, not a spoiled run; it shows as \"2 / 3 completed\"."))

# 8
story.append(H1("8. Back to stock firmware afterwards"))
story.append(code("$CFL flash ~/crazyflie/crazyflie-firmware/build/cf2.bin stm32-fw -w $URI"))
story.append(H2("Optional extra baselines"))
story.append(bullets([
    "<b>Stock Mellinger:</b> Block A with " + c("--controller mellinger") + ". It uses the target's speed and "
    "acceleration, so it's fairer on the figure-eight. Fly a hover first; it's tuned for motion capture.",
    "<b>PID inside the RAPTOR firmware:</b> in Block B, use " + c("--controller pid") + ". It's the same pipeline and "
    "needs no reflash.",
]))

# troubleshooting
story.append(H1("If something goes wrong"))
story.append(table([
    ["Message", "Fix"],
    [c("which policy image is flashed?"), "Add " + c("--policy raptor") + " or " + c("--policy l2f")],
    [c("stock firmware has no learned policy"), "Flash the RAPTOR or L2F firmware, or use " + c("--controller pid")],
    [c("LPS is running TWR, expected TDOA2"), "Switch the anchors to TDoA2 (cfclient's LPS tab); the drone follows "
     "by itself"],
    [c("anchor N is in new_lps_anchors.yaml but is not ranging"), "That anchor is off, out of power or blocked; if "
     "it's gone for good, export the positions without it and re-fly every run you compare"],
    [c("anchor N: the drone uses (...), new_lps_anchors.yaml says (...)"), "Write the file's positions to the anchors "
     "in cfclient's LPS tab, or export them to the file again"],
    [c("anchor N has not sent its position to the drone yet"), "Wait a few seconds and rerun"],
    [c("position estimate did not converge"), "Anchors on? cfclient closed? Drone still?"],
    [c("from this take-off point the mission leaves the geofence ..."), "Move the drone away from the edge it "
     "names; all four missions fit from x 1.5–3.5, y 2.1–4.7"],
    [c("the take-off point (x, y) is outside the geofence"), "Move the drone inside x 0.50–4.54, y 1.50–5.30"],
    [c("not level") + " or " + c("estimate is moving"),
     "Set it flat on the floor and wait a few seconds"],
    [c("battery ... < 2.5 V"), "Swap the battery"],
    [c("supervisor reports tumbled / locked / crashed"), "Power-cycle the drone (stock firmware)"],
    ["The flash command can't reach the drone", "Turn the drone off and hold its power button about 3 s until the "
     "blue LEDs blink, then run the flash command without " + c("-w $URI")],
], [0.45, 0.55]))

# trajectories
story += [CondPageBreak(8 * cm), H1("The four trajectories")]
story.append(P("The next page draws the targets the script sends, from the same code that flies them: the top view "
               "seen from above, then height and speed over time. The solid part is scored; take-off and landing "
               "(dashed) are the same slow climb and descent for every mission and never scored."))
story.append(bullets([
    "<b>Hover (37 s):</b> climbs to 1.0 m, holds still for 20 s (scored), lands. Tests holding a point against LPS "
    "noise and each controller's steady offset.",
    "<b>Rectangle (50 s):</b> climbs to 1.0 m, then 7 straight moves of 3 s, each followed by a 1 s hold: 0.6 m "
    "along +x, clockwise around a 1 × 1 m square, back to the +x side and then to the take-off point. 28 s scored; "
    "up to 0.73 m/s. Tests point-to-point moves and stopping without overshoot.",
    "<b>Helix (41 s):</b> climbs to 0.5 m, then two counter-clockwise circles of radius 0.5 m around a point 0.5 m "
    "on the −x side of the take-off point, "
    "8 s each, climbing to 1.3 m at 0.40 m/s; heading held at 0. 18 s scored. Tests following a curve while "
    "climbing.",
    "<b>Figure-eight (32 s):</b> climbs to 1.0 m, then one 8 s lap from and back to the take-off point: the right loop "
    "clockwise, the left loop counter-clockwise, ±1 m in x and ±0.54 m in y, up to 1.35 m/s at the loop ends. "
    "8 s scored. The hardest one: fast turns and speed changes; fly it last in each set.",
]))
story += [PageBreak(), figure(FIG_TRAJ, "The four comparison trajectories relative to the take-off point: the "
                                        "target's path seen from above, its height and its speed over time. Solid: "
                                        "scored; dashed: not scored.")]

doc = ProcedureDoc(OUT)
doc.multiBuild(glue(story))
print("wrote", OUT, os.path.getsize(OUT), "bytes")
