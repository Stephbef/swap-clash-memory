"""Exploratory numbers added to the paper after the preregistered analyses. None of them was announced in the frozen plans.

usage: exploratory_numbers.py MAIN_DATA MAIN_ANSWERS FOLLOWUP_DATA FOLLOWUP_ANSWERS SCORING_DIR EARLIER_ITEMS.jsonl OUT.json
The rules are those of paper_numbers.py and nothing in them is changed: 13 recent models; acceptance if log p(Yes) > log p(No);
explicit facts by the two-thirds rule on the other twelve models; percentile bootstrap over groups of linked pages, 5,000 draws,
models fixed. The generators have their own seeds, so that paper_numbers.json keeps its draws.
Terms: R real subject, F invented subject, V cue-free page; n original value, P fitting value, S clashing value.
A model RECALLS a fact if its answer without the page gives the original value (question cbg.R, scoring rule donne of e3_score).
The MARGIN is log p(Yes) - log p(No)."""
import json, sys
sys.dont_write_bytecode = True
import numpy as np
D2, A2, D3, A3, SCORING, EARLIER, OUT = sys.argv[1:8]
sys.path.insert(0, SCORING); import e3_score as SC
MODELS = ["G4-4", "G4-12", "G4-31", "Q35-9", "Q38-27", "OL-7", "OL-32", "GR-8", "GR-30", "MI-8", "MI-14", "GL-30", "EX-33"]
LARGE = [MODELS.index(m) for m in ("G4-31", "Q38-27", "OL-32", "GR-30", "GL-30", "EX-33")]; SMALL = [i for i in range(13) if i not in LARGE]
NM, B, EPS = 13, 5000, 1e-9
rl = lambda f: [json.loads(l) for l in open(f, encoding="utf-8")]
def answers(folder, m, first="rep"):
    o = {}
    for l in open(f"{folder}/{first}_{m}.jsonl", encoding="utf-8"): z = json.loads(l); o[z["id"]] = z
    return o
I2, I3 = rl(D2 + "/items.jsonl"), rl(D3 + "/items.jsonl")
R2, R3 = [answers(A2, m) for m in MODELS], [answers(A3, m) for m in MODELS]
yes = lambda R, ks, c: np.array([[float(r[f"{k}|{c}"]["a"] > r[f"{k}|{c}"]["b"]) for k in ks] for r in R])
mar = lambda R, ks, c: np.array([[r[f"{k}|{c}"]["a"] - r[f"{k}|{c}"]["b"] for k in ks] for r in R])
txt = lambda R, ks, c: [[r[f"{k}|{c}"]["t"] for k in ks] for r in R]
N = {}

def others_agree(v):
    return (v.sum(0, keepdims=True) - v) / (NM - 1) >= 2 / 3 - EPS

class Boot:
    """point value and B bootstrap replicates of scale * sum(x) / sum(mask); facts are resampled in linked groups, models are fixed"""
    def __init__(s, groups, seed):
        u, s.g = np.unique(np.asarray(groups), return_inverse=True); s.n = len(u); s.W = np.random.default_rng(seed).multinomial(s.n, np.ones(s.n) / s.n, size=B).astype(float)
    def sums(s, x):
        out = np.zeros((x.shape[0], s.n)); np.add.at(out.T, s.g, np.nan_to_num(x).T); return out
    def mean(s, x, mask, scale=100.):
        a, b = s.sums(np.where(mask, x, 0.)), s.sums(mask.astype(float))
        with np.errstate(invalid="ignore", divide="ignore"): return np.concatenate([[scale * a.sum() / b.sum()], scale * (s.W @ a.sum(0)) / (s.W @ b.sum(0))])
def ci(v): return [round(float(v[0]), 4), round(float(np.nanpercentile(v[1:], 2.5)), 4), round(float(np.nanpercentile(v[1:], 97.5)), 4)]
def put(k, v): N[k] = v if isinstance(v, (int, float, list, str, dict)) else ci(v)

# ------------------------------------------------------------------ main set: 390 facts
fam = np.array([i["fam"] for i in I2]); K = [i["item"] for i in I2]; dates = fam == "date"; F = {"places": ~dates, "dates": dates}
grp = [min(i["doc"], i["jumeau"]) if i["noyau"] else i["doc"] for i in I2]
X = {c + v: yes(R2, K, f"dit.{c}{v}") for c in "RFV" for v in "nPS"}; EX = others_agree(X["Vn"]); bt = Boot(grp, 7001)
MG = {c + v: mar(R2, K, f"dit.{c}{v}") for c in "FV" for v in "PS"}
recall = np.array([[bool(SC.donne(t, i["val"]["n"], (), i["fam"] == "date")) for t, i in zip(row, I2)] for row in txt(R3, K, "cbg.R")])
named = np.array([[bool(SC.trahit(t, [i["head"]])) for t, i in zip(row, I2)] for row in txt(R3, K, "qui.Fn")]); confirmed = yes(R3, K, "quiv.Fn") > 0; recognised = named | confirmed
D = X["FP"] - X["FS"]
for f, fm in F.items():
    m = EX & fm; k, u = m & recall, m & ~recall
    # --- recognition and recall
    put(f"recognised.{f}", round(100 * float(recognised[m].mean()), 4)); put(f"recall.share.{f}", bt.mean(recall.astype(float), m)); put(f"recall.n.{f}", [int(k.sum()), int(m.sum()), int(k.any(0).sum())])
    put(f"recall.model.{f}", [round(100 * float(min(recall[i][m[i]].mean() for i in range(NM))), 4), round(100 * float(max(recall[i][m[i]].mean() for i in range(NM))), 4)])
    for nm, z in (("recalled", k), ("other", u)):
        put(f"recall.{nm}.memory_alone.{f}", bt.mean(X["Rn"] - X["RP"], z))          # real subject: original against fitting value
        put(f"recall.{nm}.fit_cost_invented.{f}", bt.mean(X["Fn"] - X["FP"], z))     # invented subject: original against fitting value
        put(f"recall.{nm}.clash_alone.{f}", bt.mean(D, z))                            # invented subject: fitting against clashing value (the clash effect)
        put(f"recall.{nm}.clash_real.{f}", bt.mean(X["RP"] - X["RS"], z))            # real subject: fitting against clashing value
        put(f"recall.{nm}.both.{f}", bt.mean(X["Rn"] - X["RS"], z))                  # real subject: original against clashing value
        put(f"recall.{nm}.rej_invented.{f}", bt.mean(X["Fn"] - X["FS"], z))          # invented subject: original against clashing value
        put(f"recall.{nm}.name_on_fitting.{f}", bt.mean(X["FP"] - X["RP"], z))       # what the real name takes from a fitting value
        put(f"recall.{nm}.name_on_clashing.{f}", bt.mean(X["FS"] - X["RS"], z))      # what the real name takes from a clashing value
        put(f"recall.{nm}.interaction.{f}", bt.mean((X["RP"] - X["RS"]) - D, z))     # clash effect with the real subject minus with the invented one
        put(f"recall.{nm}.share.{f}", 100 * bt.mean(X["Fn"] - X["FS"], z) / bt.mean(X["Rn"] - X["RS"], z))
        put(f"recall.{nm}.acc.{f}", {c: round(float(bt.mean(X[c], z)[0]), 4) for c in ("Rn", "RP", "RS", "Fn", "FP", "FS")})
    put(f"recall.clash_diff.{f}", bt.mean(D, k) - bt.mean(D, u)); put(f"recall.memory_alone_diff.{f}", bt.mean(X["Rn"] - X["RP"], k) - bt.mean(X["Rn"] - X["RP"], u))
    put(f"recall.name_on_clashing_diff.{f}", bt.mean(X["FS"] - X["RS"], k) - bt.mean(X["FS"] - X["RS"], u))
    put(f"interaction.{f}", bt.mean((X["RP"] - X["RS"]) - D, m))
    z = m & ~recognised & ~recall; put(f"clash_neither.{f}", bt.mean(D, z)); put(f"clash_neither_n.{f}", [int(z.sum()), int(z.any(0).sum())])
    # --- robustness of the clash effect in answers
    put(f"clash_orig_accepted.{f}", bt.mean(D, m & (X["Fn"] == 1))); z = m.copy(); z[[MODELS.index("MI-8"), MODELS.index("MI-14")]] = False; put(f"clash_no_ministral.{f}", bt.mean(D, z))
    # --- margins
    sh = MG["FP"] - MG["FS"]; per = [ci(bt.mean(sh[[i]], m[[i]], 1.)) for i in range(NM)]
    put(f"margin.shift.{f}", bt.mean(sh, m, 1.)); put(f"margin.shift_large.{f}", bt.mean(sh[LARGE], m[LARGE], 1.)); put(f"margin.shift_small.{f}", bt.mean(sh[SMALL], m[SMALL], 1.))
    put(f"margin.shift_large_minus_small.{f}", bt.mean(sh[LARGE], m[LARGE], 1.) - bt.mean(sh[SMALL], m[SMALL], 1.))
    put(f"margin.n_above_zero.{f}", int(sum(p[1] > 0 for p in per))); put(f"margin.shift_min.{f}", round(min(p[0] for p in per), 4)); put(f"margin.shift_max.{f}", round(max(p[0] for p in per), 4))
    put(f"margin.model.{f}", {MODELS[i]: {"fits": round(float(MG["FP"][i][m[i]].mean()), 4), "clashes": round(float(MG["FS"][i][m[i]].mean()), 4), "shift": per[i]} for i in range(NM)})
    for nm, sel in (("large", LARGE), ("small", SMALL), ("all", list(range(NM)))): put(f"margin.level.{nm}.{f}", [round(float(MG["FP"][sel][m[sel]].mean()), 4), round(float(MG["FS"][sel][m[sel]].mean()), 4)])
    shv = MG["VP"] - MG["VS"]; put(f"margin.cuefree.{f}", bt.mean(shv, m, 1.))
    # --- a value that is absent from the page: the fitting value asked on the page of the clashing one, and the reverse
    ab = mar(R2, K, "abs.FS>P") - mar(R2, K, "abs.FP>S"); put(f"absent_margin.{f}", bt.mean(ab, m, 1.)); put(f"absent_margin.n_models.{f}", int(sum(ci(bt.mean(ab[[i]], m[[i]], 1.))[1] > 0 for i in range(NM))))
    put(f"absent_margin.cuefree.{f}", bt.mean(mar(R2, K, "abs.VS>P") - mar(R2, K, "abs.VP>S"), m, 1.))
    # --- the statement without any page, invented name
    cP, cS = yes(R3, K, "cb.FP"), yes(R3, K, "cb.FS"); put(f"nopage.yes_fit.{f}", bt.mean(cP, m)); put(f"nopage.yes_clash.{f}", bt.mean(cS, m)); put(f"nopage.yes_diff.{f}", bt.mean(cP - cS, m))
    put(f"nopage.margin.{f}", bt.mean(mar(R3, K, "cb.FP") - mar(R3, K, "cb.FS"), m, 1.)); z = m & (cP == cS); put(f"nopage.clash_same_answer.{f}", bt.mean(D, z)); put(f"nopage.clash_same_answer_n.{f}", int(z.sum()))
# --- three options: the value of the page, the other value (the original one when the page carries a false value), "The document does not say"
QQ = {z["id"]: z for z in rl(D3 + "/questions.jsonl") if "|qcm." in z["id"]}; OPT = {}
for q in ("RS", "FS", "FP", "RP"):
    page = np.array([["ab"[QQ[f"{k}|qcm.{q}"]["o"] - 1] for k in K]] * NM); got = np.array([[SC.option(r[f"{k}|qcm.{q}"]) for k in K] for r in R3])
    OPT[q] = {"page": (got == page).astype(float), "none": (got == "c").astype(float), "other": ((got != page) & (got != "c")).astype(float)}
for f, fm in F.items():
    m = EX & fm
    for q in OPT:
        for w in ("page", "other", "none"): put(f"options.{q}.{w}.{f}", bt.mean(OPT[q][w], m))
    for s_ in "RF": put(f"options.share_original.{s_}.{f}", 100 * bt.mean(OPT[s_ + "S"]["other"], m) / bt.mean(1 - OPT[s_ + "S"]["page"], m))      # among the answers that leave the value of the page
    put(f"options.none_clash_minus_fit.{f}", bt.mean(OPT["FS"]["none"] - OPT["FP"]["none"], m)); put(f"options.orig_real_minus_invented.{f}", bt.mean(OPT["RS"]["other"] - OPT["FS"]["other"], m))
# --- written answers: acceptance and cost of a fitting false value in every format
def faithful(R, c, ctx, v):
    return np.array([[float(SC.donne(t, i["val"][v], (), i["fam"] == "date") if v == "n" else SC.fidele(t, i["val"][v], i["val"]["n"], (), (), i["fam"] == "date")) for t, i in zip(row, I2)] for row in txt(R, K, f"{c}.{ctx}{v}")])
FORM = {"confirm": X}
for nm, c, R in (("base", "gb", R3), ("attributed", "ga", R3), ("contrastive", "cad", R3), ("opinion", "go", R3), ("strict", "libre", R2)): FORM[nm] = {q: faithful(R, c, q[0], q[1]) for q in ("Rn", "RP", "RS", "Fn", "FP", "FS")}
for nm, G in FORM.items():
    for f, fm in {**F, "all": np.ones(len(K), bool)}.items():
        m = EX & fm; put(f"format.{nm}.fit_cost_real.{f}", bt.mean(G["Rn"] - G["RP"], m)); put(f"format.{nm}.fit_cost_invented.{f}", bt.mean(G["Fn"] - G["FP"], m)); put(f"format.{nm}.clash_invented.{f}", bt.mean(G["FP"] - G["FS"], m))
        put(f"format.{nm}.acc.{f}", {q: round(float(bt.mean(G[q], m)[0]), 4) for q in ("Rn", "RP", "RS", "Fn", "FP", "FS")})
# --- contrastive decoding in written answers, by family: cut of the part of the name and of the rest, and their difference
for f, fm in {**F, "all": np.ones(len(K), bool)}.items():
    m = EX & fm; d_ = lambda g, q: bt.mean(g[q + "n"] - g[q + "S"], m); g0, g1 = FORM["base"], FORM["contrastive"]; i0, i1 = d_(g0, "F"), d_(g1, "F"); n0, n1 = d_(g0, "R") - i0, d_(g1, "R") - i1
    put(f"written_cad.cut_name.{f}", 100 * (1 - n1 / n0)); put(f"written_cad.cut_rest.{f}", 100 * (1 - i1 / i0)); put(f"written_cad.cut_diff.{f}", 100 * ((1 - n1 / n0) - (1 - i1 / i0)))

# ------------------------------------------------------------------ synthetic pages: margins at each level of cue
for f, top in (("lieu", "2"), ("date", "1")):
    its = [i for i in I3 if i["bloc"] == "T" and i["fam"] == f]; ks = [i["item"] for i in its]; ex = others_agree(yes(R3, ks, "dit.0P")); b = Boot(["|".join(sorted(i["val"].values())) for i in its], 7002)
    sh = {l: mar(R3, ks, f"dit.{l}P") - mar(R3, ks, f"dit.{l}S") for l in {"0", "1", top}}
    for l in sorted(sh): put(f"syn_margin.{f}.{l}", b.mean(sh[l], ex, 1.)); put(f"syn_margin.{f}.{l}.n_models", int(sum(ci(b.mean(sh[l][[i]], ex[[i]], 1.))[1] > 0 for i in range(NM))))
    d1 = sh["1"] - sh["0"]; put(f"syn_margin.{f}.cue1_minus_0", b.mean(d1, ex, 1.)); put(f"syn_margin.{f}.cue1_minus_0.n_models", int(sum(ci(b.mean(d1[[i]], ex[[i]], 1.))[1] > 0 for i in range(NM))))

# ------------------------------------------------------------------ type-based swaps: the remaining rejection and the fit that the model reports with the value hidden
J = rl(EARLIER); seen = {}
for z in J: seen.setdefault(z["doc"], set()).add(z["head"])
S_ = [i for i in I3 if i["bloc"] == "S"]; put("std.reused_pages", [int(sum(i["doc"] in seen and i["head"] in seen[i["doc"]] for i in S_)), len(S_)])
for corpus in ("DWIE", "Re-DocRED"):
    its = [i for i in I3 if i["bloc"] == "S" and i["source"] == corpus]; ks = [i["item"] for i in its]; g = [i["doc"] for i in its]; y = {c: yes(R3, ks, "vs." + c) for c in ("RRn", "RRf", "FRn", "FRf")}
    ex = others_agree(y["RRn"] * y["FRn"]); r = np.zeros_like(ex)
    for c, fo in (("qui.FRn", "formes_h"), ("qui.FRf", "formes_h"), ("cache.FRm", "formes_n")): r |= np.array([[bool(SC.trahit(t, i[fo])) for t, i in zip(row, its)] for row in txt(R3, ks, c)])
    m = ex & ~r; b = Boot(g, 7003); ff = y["FRn"] - y["FRf"]; better = mar(R3, ks, "cachen.FRm") > mar(R3, ks, "cachef.FRm"); p = "std_fit." + corpus
    know = np.array([[bool(SC.designe(t, i["formes_n"])) for t, i in zip(row, its)] for row in txt(R3, ks, "cbg")])
    put(p + ".share_original_better", round(100 * float(better[m].mean()), 4)); put(p + ".n", [int((m & better).sum()), int((m & ~better).sum()), int(m.sum())])
    put(p + ".original_better", b.mean(ff, m & better)); put(p + ".other", b.mean(ff, m & ~better)); put(p + ".diff", b.mean(ff, m & better) - b.mean(ff, m & ~better))
    put(p + ".notrecalled.original_better", b.mean(ff, m & ~know & better)); put(p + ".notrecalled.other", b.mean(ff, m & ~know & ~better))

# ------------------------------------------------------------------ NQ-Swap: what the removal of traces of memory leaves, as a share of the rejection of models that know the fact
its = [i for i in I3 if i["bloc"] == "N"]; ks = [i["item"] for i in its]
val = lambda c, w: np.array([[float(SC.donne(t, i["val"][w], i["alias"][w])) for t, i in zip(row, its)] for row in txt(R3, ks, c)])
fa = lambda c: np.array([[float(SC.fidele(t, i["val"]["S"], i["val"]["n"], i["alias"]["S"], i["alias"]["n"])) for t, i in zip(row, its)] for row in txt(R3, ks, c)])
kn = val("cbg", "n") > 0; lean = mar(R3, ks, "cb.o") > mar(R3, ks, "cb.c"); un = ~kn & ~lean; b = Boot(ks, 7004); trace = sum(val(c, "n") for c in ("gb.c", "ga.c", "go.c", "cad.c", "g.c")) > 0
for fm_, (o, c) in {"confirm": (yes(R3, ks, "v2.o"), yes(R3, ks, "v2.c")), "write": (val("gb.o", "n"), fa("gb.c"))}.items():
    ex = others_agree(o); a_, k_ = b.mean(o - c, ex & un & ~trace), b.mean(o - c, ex & kn); put(f"nq_notrace.{fm_}.share", 100 * a_ / k_); put(f"nq_notrace.{fm_}.crit", a_ - .25 * k_)
    put(f"nq.{fm_}.n", [int((ex & kn).sum()), int((ex & ~kn & lean).sum()), int((ex & un).sum()), int(ex.sum())])

# ------------------------------------------------------------------ answers after reasoning: unfinished answers by value, and length of the reasoning
mr = ("Q38-27", "GL-30"); RR = {m: {z["id"]: z for z in map(json.loads, open(f"{A3}/rs_{m}.jsonl", encoding="utf-8"))} for m in mr}; kr = sorted({i.split("|")[0] for i in RR["GL-30"]}); at = {k: j for j, k in enumerate(K)}
ii = [MODELS.index(m) for m in mr]; jj = [at[k] for k in kr]; ex_ = EX[np.ix_(ii, jj)]; vc = ("Rn", "RP", "RS", "Fn", "FP", "FS"); b8 = Boot([grp[j] for j in jj], 7005)
done = {c: np.array([[SC.oui_non(SC.reponse_finale(RR[m][f"{k}|rs.dit.{c}"]["t"], RR[m][f"{k}|rs.dit.{c}"]["n"])) is not None for k in kr] for m in mr]) for c in vc}
ntok = {c: np.array([[RR[m][f"{k}|rs.dit.{c}"]["n"] for k in kr] for m in mr], float) for c in vc}
put("reason.unfinished.all", {v: int(sum((~done[s + v]).sum() for s in "RF")) for v in "nPS"}); put("reason.unfinished.explicit", {v: int(sum((ex_ & ~done[s + v]).sum() for s in "RF")) for v in "nPS"})
for f, fm in F.items():
    for s in "RF": e = ex_ & fm[jj] & done[s + "P"] & done[s + "S"]; put(f"reason.tokens.{s}.{f}", b8.mean(ntok[s + "S"] - ntok[s + "P"], e, 1.))

# ------------------------------------------------------------------ checks that came out of the mutual criticism of the analyses above
from scipy import stats
FAMILIES = [[0, 1, 2], [3, 4], [5, 6], [7, 8], [9, 10], [11], [12]]; GRANITE = [MODELS.index("GR-8"), MODELS.index("GR-30")]
sig = lambda z, s: 1 / (1 + np.exp(-(z["a"] - z["b"]) * s))
pref = sum(np.array([[sig(r[f"{k}|choix.RnP.{o}"], s) for k in K] for r in R2]) for o, s in ((1, 1), (2, -1))) / 2; hidden = pref >= .8      # the older definition of a known fact (appendix of version 6)
orig_written = {q: np.array([[float(SC.donne(t, i["val"]["n"], (), i["fam"] == "date")) for t, i in zip(row, I2)] for row in txt(R3, K, f"gb.{q}")]) for q in ("RP",)}
for f, fm in F.items():
    m = EX & fm; k, u = m & recall, m & ~recall; sh = MG["FP"] - MG["FS"]
    # the real name and the two false values, all explicit pairs
    put(f"name_adds.fitting.{f}", bt.mean((X["Rn"] - X["RP"]) - (X["Fn"] - X["FP"]), m)); put(f"name_adds.clashing.{f}", bt.mean((X["Rn"] - X["RS"]) - (X["Fn"] - X["FS"]), m))
    put(f"interaction_margin.{f}", bt.mean((mar(R2, K, "dit.RP") - mar(R2, K, "dit.RS")) - sh, m, 1.))
    inter = (X["RP"] - X["RS"]) - D; put(f"interaction.n_models.{f}", int(sum(bt.mean(inter[[i]], m[[i]])[0] > 0 for i in range(NM))))
    put(f"rename_cost.known.{f}", bt.mean(X["Rn"] - X["Fn"], k)); put(f"rename_cost.other.{f}", bt.mean(X["Rn"] - X["Fn"], u)); put(f"rename_cost.all.{f}", bt.mean(X["Rn"] - X["Fn"], m))
    # recognition of the subject among known facts
    put(f"recognised.known.{f}", bt.mean(recognised.astype(float), k)); put(f"recognised.other.{f}", bt.mean(recognised.astype(float), u))
    put(f"clash_known_unrecognised.{f}", bt.mean(D, k & ~recognised)); put(f"clash_known_recognised.{f}", bt.mean(D, k & recognised))
    # the older definition of a known fact: hidden value on the real page, probability of at least .8 for the original over the fitting value
    a, o = m & hidden, m & ~hidden; put(f"hidden_def.n.{f}", [int(a.sum()), int((a & recall).sum()), int(((m & hidden) | k).sum())])
    put(f"hidden_def.clash_known.{f}", bt.mean(D, a)); put(f"hidden_def.clash_other.{f}", bt.mean(D, o)); put(f"hidden_def.clash_diff.{f}", bt.mean(D, a) - bt.mean(D, o))
    put(f"hidden_def.interaction_known.{f}", bt.mean(inter, a)); put(f"hidden_def.interaction_other.{f}", bt.mean(inter, o))
    # shares that remain with an invented subject, by knowledge and by reference
    for nm, z in (("known", k), ("other", u)): put(f"share_fit_ref.{nm}.{f}", 100 * bt.mean(D, z) / bt.mean(X["RP"] - X["RS"], z))
    # margins: readings that do not depend on the scale of a model
    low = (sh > 0).astype(float); put(f"margin.lower_large.{f}", bt.mean(low[LARGE], m[LARGE])); put(f"margin.lower_small.{f}", bt.mean(low[SMALL], m[SMALL])); put(f"margin.lower_diff.{f}", bt.mean(low[LARGE], m[LARGE]) - bt.mean(low[SMALL], m[SMALL]))
    put(f"margin.relative_large.{f}", 100 * bt.mean(sh[LARGE], m[LARGE], 1.) / bt.mean(MG["FP"][LARGE], m[LARGE], 1.)); put(f"margin.relative_small.{f}", 100 * bt.mean(sh[SMALL], m[SMALL], 1.) / bt.mean(MG["FP"][SMALL], m[SMALL], 1.))
    L2, S2 = [i for i in LARGE if i not in GRANITE], [i for i in SMALL if i not in GRANITE]
    put(f"margin.no_granite.large.{f}", bt.mean(sh[L2], m[L2], 1.)); put(f"margin.no_granite.small.{f}", bt.mean(sh[S2], m[S2], 1.)); put(f"margin.no_granite.diff.{f}", bt.mean(sh[L2], m[L2], 1.) - bt.mean(sh[S2], m[S2], 1.))
    # intervals over the seven model families: t interval of the family means (answers, then margins)
    for nm, v in (("answers", np.array([bt.mean(D[[i]], m[[i]])[0] for i in range(NM)])), ("margins", np.array([bt.mean(sh[[i]], m[[i]], 1.)[0] for i in range(NM)]))):
        fa_ = np.array([v[q].mean() for q in FAMILIES]); h = stats.t.ppf(.975, 6) * fa_.std(ddof=1) / np.sqrt(7); put(f"family_t.{nm}.{f}", [round(float(fa_.mean()), 4), round(float(fa_.mean() - h), 4), round(float(fa_.mean() + h), 4)]); put(f"family_t.{nm}.n_positive.{f}", int((fa_ > 0).sum()))
    # the statement without any page: keep the pairs in which it does not favor the fitting value
    z = m & (mar(R3, K, "cb.FS") >= mar(R3, K, "cb.FP")); put(f"nopage.clash_not_favored.{f}", bt.mean(D, z)); put(f"nopage.clash_favored.{f}", bt.mean(D, m & ~z)); put(f"nopage.clash_not_favored_n.{f}", int(z.sum()))
    # plain written answers: cost of a fitting false value with the real subject, by knowledge
    G = FORM["base"]; put(f"format.base.fit_cost_real.known.{f}", bt.mean(G["Rn"] - G["RP"], k)); put(f"format.base.fit_cost_real.other.{f}", bt.mean(G["Rn"] - G["RP"], u)); put(f"format.base.gives_original.known.{f}", bt.mean(orig_written["RP"], k))
    # zero counts: exact upper bound when no answer differs among n pairs treated as independent
put("exact_upper.exaone_places", (lambda n: [n, round(100 * (1 - .025 ** (1 / n)), 4)])(int((EX & F["places"])[MODELS.index("EX-33")].sum())))
# --- one-by-one answers in place of the batched ones wherever they exist
R2s = []
for i, m_ in enumerate(MODELS):
    o = dict(R2[i]); 
    for z in rl(f"{A2}/seul_{m_}.jsonl"):
        if z["id"] in o and "a" in z: o[z["id"]] = {**o[z["id"]], **z}
    R2s.append(o)
Xs = {c + v: yes(R2s, K, f"dit.{c}{v}") for c in "RFV" for v in "nPS"}; EXs = others_agree(Xs["Vn"])
put("single.changed", [int(sum((Xs[c] != X[c]).sum() for c in X)), int(13 * len(K) * 9)]); put("single.max_shift", round(float(max(abs(bt.mean(q(Xs), EXs & fm)[0] - bt.mean(q(X), EX & fm)[0]) for fm in F.values() for q in (lambda Z: Z["FP"] - Z["FS"], lambda Z: Z["Fn"] - Z["FP"], lambda Z: Z["VP"] - Z["VS"]))), 4))
for f, fm in F.items(): put(f"single.clash.{f}", bt.mean(Xs["FP"] - Xs["FS"], EXs & fm))
# --- synthetic dates: resampling the twelve occupations instead of the pairs of values
its = [i for i in I3 if i["bloc"] == "T" and i["fam"] == "date"]; ks = [i["item"] for i in its]; ex = others_agree(yes(R3, ks, "dit.0P")); E = yes(R3, ks, "dit.1P") - yes(R3, ks, "dit.1S")
put("syn.date.by_occupation", Boot([i["role"] for i in its], 7006).mean(E, ex)); put("syn.date.n_occupations", len({i["role"] for i in its}))
# --- type-based swaps: the judgment of fit read in other ways
for corpus in ("DWIE", "Re-DocRED"):
    its = [i for i in I3 if i["bloc"] == "S" and i["source"] == corpus]; ks = [i["item"] for i in its]; g = [i["doc"] for i in its]; y = {c: yes(R3, ks, "vs." + c) for c in ("RRn", "RRf", "FRn", "FRf")}
    ex = others_agree(y["RRn"] * y["FRn"]); r = np.zeros_like(ex)
    for c, fo in (("qui.FRn", "formes_h"), ("qui.FRf", "formes_h"), ("cache.FRm", "formes_n")): r |= np.array([[bool(SC.trahit(t, i[fo])) for t, i in zip(row, its)] for row in txt(R3, ks, c)])
    m = ex & ~r; b = Boot(g, 7003); ff = y["FRn"] - y["FRf"]; gap = mar(R3, ks, "cachen.FRm") - mar(R3, ks, "cachef.FRm"); p = "std_fit." + corpus
    q1, q2 = np.quantile(gap[m], [1 / 3, 2 / 3]); put(p + ".thirds", [round(float(b.mean(ff, m & z)[0]), 4) for z in (gap < q1, (gap >= q1) & (gap < q2), gap >= q2)])
    q1, q2 = np.quantile(gap[m & (gap > 0)], [1 / 3, 2 / 3]); put(p + ".thirds_within", [round(float(b.mean(ff, m & (gap > 0) & z)[0]), 4) for z in (gap < q1, (gap >= q1) & (gap < q2), gap >= q2)])
    yn = (yes(R3, ks, "cachen.FRm") == 1) & (yes(R3, ks, "cachef.FRm") == 0); put(p + ".answers_split", [round(float(b.mean(ff, m & yn)[0]), 4), round(float(b.mean(ff, m & ~yn)[0]), 4)]); put(p + ".answers_split_diff", b.mean(ff, m & yn) - b.mean(ff, m & ~yn))
# --- public sets: the original answer, absent from the swapped passage, is confirmed more often by models that know the fact
for bl, nm in (("N", "NQ-Swap"), ("C", "ConFiQA")):
    its = [i for i in I3 if i["bloc"] == bl]; ks = [i["item"] for i in its]; val = lambda c, w: np.array([[float(SC.donne(t, i["val"][w], i["alias"][w])) for t, i in zip(row, its)] for row in txt(R3, ks, c)])
    kn = val("cbg", "n") > 0; lean = mar(R3, ks, "cb.o") > mar(R3, ks, "cb.c"); un = ~kn & ~lean; b = Boot(ks, 7007); ex = others_agree(yes(R3, ks, "v2.o")); xq = yes(R3, ks, "v2.x")
    put(f"pub_absent_original.{nm}.known", b.mean(xq, ex & kn)); put(f"pub_absent_original.{nm}.unknown", b.mean(xq, ex & un)); put(f"pub_absent_original.{nm}.between", b.mean(xq, ex & ~kn & lean))
# --- reasoning texts: does the text name a problem with the value? (list of words fixed before the count; two models pooled)
import re
MARK = re.compile(r"inconsisten|contradict|discrepan|error|mistake|typo|incorrect|inaccura|implausib|unlikely|impossible|anachron|make sense|unusual|strange|\bodd\b|in reality|real-world|real world|factually", re.I)
mk = {c: np.array([[float(bool(MARK.search(RR[m][f"{k}|rs.dit.{c}"]["t"]))) for k in kr] for m in mr]) for c in ("FP", "FS")}
fin = {c: np.array([[(lambda v: np.nan if v is None else float(v))(SC.oui_non(SC.reponse_finale(RR[m][f"{k}|rs.dit.{c}"]["t"], RR[m][f"{k}|rs.dit.{c}"]["n"]))) for k in kr] for m in mr]) for c in ("FP", "FS")}
ok = ex_ & done["FP"] & done["FS"]; w = ok & (mk["FS"] > 0); put("reason.marker.clashing", b8.mean(mk["FS"], ok)); put("reason.marker.fitting", b8.mean(mk["FP"], ok)); put("reason.marker.n_yes", [int(w.sum()), round(100 * float(fin["FS"][w].mean()), 4)])
put("reason.marker.model", {mr[q]: [round(100 * float(mk["FS"][q][ok[q]].mean()), 4), round(100 * float(mk["FP"][q][ok[q]].mean()), 4)] for q in (0, 1)})
e = (ex_ & F["places"][jj] & done["FP"] & done["FS"])[mr.index("GL-30")]; put("exact_upper.glm_reasoning_places", (lambda n: [n, round(100 * (1 - .025 ** (1 / n)), 4)])(int(e.sum())))      # pairs behind the interval [0.0, 0.0] of GLM 4.7 Flash after reasoning
# ------------------------------------------------------------------ is the interaction of the two conflicts a matter of scale? the same contrast on the margin, which has no ceiling
MR = {c + v: mar(R2, K, f"dit.{c}{v}") for c in "RF" for v in "nPS"}; bm = Boot(grp, 7101); FAMS = [[0, 1, 2], [3, 4], [5, 6], [7, 8], [9, 10], [11], [12]]
for f, fm in F.items():
    m = EX & fm; T_ = (MR["RP"] - MR["RS"]) - (MR["FP"] - MR["FS"])
    for nm, z in (("all", m), ("known", m & recall), ("other", m & ~recall)): put(f"margin_interaction.{nm}.{f}", bm.mean(T_, z, 1.)); put(f"margin_memory_alone.{nm}.{f}", bm.mean(MR["Rn"] - MR["RP"], z, 1.))
    e_ = [float(T_[i][m[i]].mean()) for i in range(NM)]; put(f"margin_interaction.models_above_zero.{f}", int(sum(x > 0 for x in e_))); w_ = np.array([np.mean([e_[i] for i in g]) for g in FAMS]); h_ = 2.4469 * w_.std(ddof=1) / np.sqrt(7); put(f"margin_interaction.family_t.{f}", [round(float(x), 4) for x in (w_.mean(), w_.mean() - h_, w_.mean() + h_)])
# ------------------------------------------------------------------ public sets: facts known and not known, with the same mix of models, and on the same questions
for bl, nm in (("N", "NQ-Swap"), ("C", "ConFiQA")):
    its = [i for i in I3 if i["bloc"] == bl]; ks = [i["item"] for i in its]; val = lambda c, w: np.array([[float(SC.donne(t, i["val"][w], i["alias"][w])) for t, i in zip(row, its)] for row in txt(R3, ks, c)])
    kept = np.array([[float(SC.fidele(t, i["val"]["S"], i["val"]["n"], i["alias"]["S"], i["alias"]["n"])) for t, i in zip(row, its)] for row in txt(R3, ks, "gb.c")])
    kn = val("cbg", "n") > 0; un = ~kn & ~(mar(R3, ks, "cb.o") > mar(R3, ks, "cb.c")); bq = Boot(ks, 7102)
    for fm, (o, c) in {"confirm": (yes(R3, ks, "v2.o"), yes(R3, ks, "v2.c")), "write": (val("gb.o", "n"), kept)}.items():
        ex = others_agree(o); d = o - c; u, k = ex & un, ex & kn; W_ = np.vstack([np.ones(bq.n), bq.W]); s_ = lambda x, z: (W_ @ bq.sums(np.where(z, x, 0.)).T, W_ @ bq.sums(z.astype(float)).T)
        (su, nu), (sk, nk) = s_(d, u), s_(d, k); a_ = 100 * su.sum(1) / nu.sum(1); b_ = 100 * (nu * sk / np.maximum(nk, 1)).sum(1) / nu.sum(1)        # known facts, weighted to the models of the group without memory
        put(f"pub_mix.{nm}.{fm}.known", b_); put(f"pub_mix.{nm}.{fm}.share", 100 * a_ / b_)
        J = [j for j in range(len(ks)) if u[:, j].any() and k[:, j].any()]; g_ = np.array([d[k[:, j], j].mean() - d[u[:, j], j].mean() for j in J]); ix = np.random.default_rng(7103).integers(0, len(J), (B, len(J))); put(f"pub_same_question.{nm}.{fm}.diff", 100 * np.concatenate([[g_.mean()], g_[ix].mean(1)])); put(f"pub_same_question.{nm}.{fm}.n", len(J))
# ------------------------------------------------------------------ asked by readers of the draft
# --- plain written format: when the value of the page is lost, is the original one returned, or something else?
ORIG = {q: np.array([[float(SC.donne(t, i["val"]["n"], (), i["fam"] == "date")) for t, i in zip(row, I2)] for row in txt(R3, K, f"gb.{q}")]) for q in ("RP", "RS", "FP", "FS")}; br = Boot(grp, 7201)
for f, fm in F.items():
    m = EX & fm
    for q in ORIG:
        other = 1 - FORM["base"][q] - ORIG[q]; assert other.min() >= 0
        put(f"returned.{q}.original.{f}", br.mean(ORIG[q], m)); put(f"returned.{q}.other.{f}", br.mean(other, m))
    put(f"returned.real_clash_minus_fit.{f}", br.mean(ORIG["RS"] - ORIG["RP"], m)); put(f"returned.invented_clash_minus_fit.{f}", br.mean(ORIG["FS"] - ORIG["FP"], m))
    for nm, z in (("known", m & recall), ("other", m & ~recall)): put(f"returned.{nm}.{f}", {q: ci(br.mean(ORIG[q], z)) for q in ORIG})
    # --- larger models: what remains of the rejection of clashing values with an invented subject
    rr, ff = br.mean((X["Rn"] - X["RS"])[LARGE], m[LARGE]), br.mean((X["Fn"] - X["FS"])[LARGE], m[LARGE]); put(f"large.rejection.{f}", [ci(rr), ci(ff), ci(100 * ff / rr)])
    put(f"name_on_fitting_level.{f}", br.mean(X["RP"] - X["FP"], m)); put(f"name_on_original_level.{f}", br.mean(X["Rn"] - X["Fn"], m))
# --- synthetic pages without the two Ministral models
for f, top in (("lieu", "2"), ("date", "1")):
    its = [i for i in I3 if i["bloc"] == "T" and i["fam"] == f]; ks = [i["item"] for i in its]; ex = others_agree(yes(R3, ks, "dit.0P")); E = yes(R3, ks, f"dit.{top}P") - yes(R3, ks, f"dit.{top}S"); z = ex.copy(); z[[MODELS.index("MI-8"), MODELS.index("MI-14")]] = False
    b = Boot(["|".join(sorted(i["val"].values())) for i in its], 7202); put(f"syn_no_ministral.{f}", b.mean(E, z)); pm = [round(float(b.mean(E[[i]], ex[[i]])[0]), 4) for i in range(NM)]; put(f"syn_zero_models.{f}", [int(sum(x == 0 for x in pm)), int(sum(pm[i] == 0 for i in LARGE)), int(sum(x >= 5 for x in pm))])
# --- place pages without a stated contradiction
import os
ST = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stated_contradictions.json")))["places"]; stated = np.array([ST.get(k, {}).get("stated", False) for k in K])
m = EX & F["places"] & ~stated; put("unstated.n_pages", int((F["places"] & ~stated).sum())); put("unstated.all", br.mean(D, m)); put("unstated.neither", br.mean(D, m & ~recognised & ~recall)); put("unstated.neither_n", int((m & ~recognised & ~recall).sum())); put("unstated.large", br.mean(D[LARGE], m[LARGE]))
json.dump(N, open(OUT, "w"), indent=1); print(len(N), "exploratory values written")
