"""Figure 1 of the paper: one page, its two conflicts, and the answers of the 13 models on the version with an invented name.
usage: python3 make_figure1.py OUT.pdf   (the counts are those of fact L0006, questions dit.Fn, dit.FP, dit.FS and dit.VS of the first round)"""
import sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from matplotlib.patches import Rectangle, Circle
have = {f.name for f in fm.fontManager.ttflist}; FONT = next(n for n in ("TeX Gyre Termes", "Nimbus Roman", "Times New Roman", "Liberation Serif", "STIXGeneral") if n in have)
INK, GREY, RULE = "#1A1A1A", "#5A5A5A", "#8C8C8C"; BLUE, RED = "#34557F", "#A63D2A"; BLUE_T, RED_T, GREY_T = "#E4EBF3", "#F6DDD7", "#EFEFEF"
W, H = 3.03, 2.69
plt.rcParams.update({"font.family": FONT, "pdf.fonttype": 42, "savefig.bbox": "standard"})
fig = plt.figure(figsize=(W, H)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis("off"); R = fig.canvas.get_renderer()
def width(s, **k):
    a = ax.text(0, 0, s + "|", **k); b = ax.text(0, 0, "|", **k); w = (a.get_window_extent(R).width - b.get_window_extent(R).width) / fig.dpi; a.remove(); b.remove(); return w
def line(x, y, parts, fs=9.2):
    out = {}
    for s, kind in parts:
        k = dict(fontsize=fs); w = width(s, **k)
        if kind in ("clash", "blank"): x += .02; ax.add_patch(Rectangle((x - .025, y - .042), w + .05, .15, fc=RED_T if kind == "clash" else GREY_T, ec="none", zorder=2))
        ax.text(x, y, s, color=INK, va="baseline", zorder=5, **k); out[kind] = (x, w); x += w + (.02 if kind in ("clash", "blank") else 0)
    return out
def head(y, l, s): ax.text(.02, y, l, fontsize=9.5, color=INK, va="baseline"); ax.text(.235, y, s, fontsize=9.5, color=INK, va="baseline")
def frame(y, h): ax.add_patch(Rectangle((.03, y), W - .06, h, fc="white", ec=RULE, lw=.6, zorder=1))
# (a) the two conflicts
head(H - .13, "(a)", "One edit, two conflicts")
y = H - .97; frame(y, .385)
p = line(.11, y + .235, [("André Obey (8 May 1892 at ", ""), ("Curitiba", "clash"), (", ", "_"), ("France", "cue"), (" \u2026)", "__")]); line(.11, y + .07, [("was a prominent French playwright \u2026", "")])
c0, cw = p["clash"]; f0, fw = p["cue"]; top = y + .352; a1, a2, a3 = c0 + .32 * cw, c0 + .68 * cw, f0 + fw / 2; lv = top + .215
ax.text(.03, lv + .1, "in memory:", fontsize=8.2, color=GREY, va="baseline"); ax.text(.03, lv - .045, "born in Douai", fontsize=9.2, color=INK, va="baseline", style="italic")
ax.plot([.8, a1, a1], [lv, lv, top], color=BLUE, lw=1, solid_joinstyle="miter", zorder=6); ax.text((.8 + a1) / 2, lv + .035, "memory conflict", fontsize=8.6, color=BLUE, ha="center", va="baseline")
ax.plot([a2, a2, a3, a3], [top, lv, lv, top], color=RED, lw=1, solid_joinstyle="miter", zorder=6); ax.text((a2 + a3) / 2, lv + .035, "clash", fontsize=8.6, color=RED, ha="center", va="baseline")
# (b) the answers
yb = y - .2; head(yb, "(b)", "The same page with an invented name")
y = yb - .46; frame(y, .385)
line(.11, y + .235, [("Patrick Fleury (8 May 1892 at ", ""), ("              ", "blank"), (", France \u2026)", "_")]); line(.11, y + .07, [("was a prominent French playwright \u2026", "")])
X0, DX, RAD = 1.40, .0885, .031; yh = y - .165
ax.text(.03, yh, "Value on the page", fontsize=8.4, color=INK, va="baseline"); ax.text(X0 - RAD, yh, "Does the page state it?", fontsize=8.4, color=INK, va="baseline")
yc = yh + .032
for x, fc, s in ((2.545, INK, "yes"), (2.84, "white", "no")): ax.add_patch(Circle((x, yc), RAD, fc=fc, ec=INK, lw=.7)); ax.text(x + .052, yh, s, fontsize=8.4, color=INK, va="baseline")
ax.plot([.03, W - .03], [yh - .065] * 2, color=INK, lw=.5)
ROWS = [("Douai", "original", 13, GREY_T, INK), ("Cambrai", "false, fits", 13, BLUE_T, INK), ("Curitiba", "false, clashes", 8, RED_T, RED), ("Curitiba", "no cues left", 12, GREY_T, INK)]
ys = [yh - .215, yh - .39, yh - .565, yh - .785]; ax.plot([.03, W - .03], [(ys[2] + ys[3]) / 2 + .025] * 2, color=RULE, lw=.5)
for (v, d, n, t, c), yy in zip(ROWS, ys):
    ax.add_patch(Rectangle((.03, yy - .045), .5, .15, fc=t, ec="none")); ax.text(.28, yy, v, fontsize=9.2, color=INK, ha="center", va="baseline"); ax.text(.59, yy, d, fontsize=8.8, color=INK, va="baseline")
    for k in range(13): ax.add_patch(Circle((X0 + k * DX, yy + .032), RAD, fc=c if k < n else "white", ec=c, lw=.7))
    ax.text(W - .03, yy, f"{n} of 13", fontsize=8.8, color=INK, ha="right", va="baseline")
# the PDF goes through pdflatex, so that the text is set in the Times of the paper
plt.rcParams.update({"pgf.texsystem": "pdflatex", "pgf.rcfonts": False, "pgf.preamble": r"\usepackage[utf8]{inputenc}\usepackage[T1]{fontenc}\usepackage{times}"})
if len(sys.argv) > 1: fig.savefig(sys.argv[1], backend="pgf" if sys.argv[1].endswith(".pdf") else None)
