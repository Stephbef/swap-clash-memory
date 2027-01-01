"""Figure 2 of the paper, drawn from paper_numbers.json only.  usage: python3 analysis/make_figure.py analysis/paper_numbers.json paper/figures/main_result.pdf"""
import json, sys
import numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
N = json.load(open(sys.argv[1])); OUT = sys.argv[2]
plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8.5, "legend.fontsize": 7.6, "xtick.labelsize": 7.2, "ytick.labelsize": 7.2, "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": .7, "legend.frameon": False, "pdf.fonttype": 42, "axes.titlelocation": "left"})
C = {"R": "#4C6E9A", "F": "#C8553D", "V": "#8A8A8A"}; MK = {"R": "s", "F": "D", "V": "^"}; LB = {"R": "real subject", "F": "invented subject", "V": "no cues"}
NAME = {"G4-4": "Gemma 4 E4B", "G4-12": "Gemma 4 12B", "G4-31": "Gemma 4 31B", "Q35-9": "Qwen3.5 9B", "Q38-27": "Qwen3.8 27B", "OL-7": "Olmo 3 7B", "OL-32": "Olmo 3.1 32B", "GR-8": "Granite 4.1 8B", "GR-30": "Granite 4.1 30B", "MI-8": "Ministral 3 8B", "MI-14": "Ministral 3 14B", "GL-30": "GLM 4.7 Flash", "EX-33": "EXAONE 4.5 33B"}
fig, ax = plt.subplots(1, 3, figsize=(6.0, 2.35), layout="constrained", gridspec_kw=dict(width_ratios=[.82, 1.05, 1.12]))
for a, f, vs, lab in ((ax[0], "places", "nPS", ["original", "fits", "clashes"]), (ax[1], "dates", "nPMS", ["original", "fits", "mid", "clashes"])):
    for c, dx in (("R", -.06), ("F", 0), ("V", .06)):
        v = np.array([N[f"acc.{f}.{c}{x}"] for x in vs]); a.errorbar(np.arange(len(vs)) + dx, v[:, 0], yerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], color=C[c], marker=MK[c], ms=4.2, lw=1.5 if c != "V" else 1.1, ls="-" if c != "V" else "--", elinewidth=.9, capsize=0, label=LB[c], zorder=3)
    a.set_xticks(range(len(vs)), lab); a.set_ylim(48, 102); a.set_xlim(-.35, len(vs) - .65); a.set_yticks([50, 60, 70, 80, 90, 100]); a.grid(axis="y", lw=.4, color="#DDDDDD", zorder=0)
ax[0].set_ylabel("Acceptance (%)"); ax[0].set_title("Places"); ax[1].set_title("Dates"); ax[1].tick_params(labelleft=False); ax[0].legend(loc="lower left", handlelength=1.8, borderaxespad=.2)
a = ax[2]; P_, D_ = N["clash_model.places"], N["clash_model.dates"]; o = sorted(NAME, key=lambda m: P_[m][0] + D_[m][0])
for j, m in enumerate(o):
    for V_, mk, fc, dy in ((P_, "o", "white", .13), (D_, "D", "#C8553D", -.13)): e, l, h = V_[m]; a.plot([l, h], [j + dy] * 2, color="#C8553D", lw=.8, alpha=.65, zorder=2); a.plot(e, j + dy, mk, ms=3.7, mfc=fc, mec="#C8553D", mew=1, zorder=3)
a.set_yticks(range(13), [NAME[m] for m in o]); a.set_xlabel("Clash effect (points)"); a.set_title("Invented subject, by model"); a.set_ylim(-.6, 12.6); a.set_xlim(-3, 76); a.grid(axis="x", lw=.4, color="#DDDDDD", zorder=0); a.set_xticks([0, 20, 40, 60])
a.plot([], [], "o", ms=3.7, mfc="white", mec="#C8553D", label="places"); a.plot([], [], "D", ms=3.7, mfc="#C8553D", mec="#C8553D", label="dates"); a.legend(loc="lower right", handlelength=1)
for z, l, dx in zip(ax, "abc", (-.3, -.13, -.22)): z.text(dx, 1.03, l, transform=z.transAxes, fontsize=9.5, fontweight="bold", va="bottom")
fig.savefig(OUT, bbox_inches="tight", pad_inches=.02)
