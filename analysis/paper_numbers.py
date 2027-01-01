"""Computes every number of the paper from the raw model answers.

usage: paper_numbers.py MAIN_DATA MAIN_ANSWERS FOLLOWUP_DATA FOLLOWUP_ANSWERS SCORING_DIR OUT.json
Terms: R real subject, F invented subject on the same page, V cue-free page; n original value, P fitting value, M intermediate, S clashing value.
Acceptance: log p(Yes) > log p(No) at the first answer token. Intervals: percentile bootstrap over groups of linked pages, 5,000 draws."""
import collections, json, os, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
D2, A2, D3, A3, SCORING, OUT = sys.argv[1:7]
sys.path.insert(0, SCORING); import e3_score as SC
MODELS = ["G4-4", "G4-12", "G4-31", "Q35-9", "Q38-27", "OL-7", "OL-32", "GR-8", "GR-30", "MI-8", "MI-14", "GL-30", "EX-33"]
LARGE = [MODELS.index(m) for m in ("G4-31", "Q38-27", "OL-32", "GR-30", "GL-30", "EX-33")]; SMALL = [i for i in range(13) if i not in LARGE]
NM, B, EPS = 13, 5000, 1e-9
rl = lambda f: [json.loads(l) for l in open(f, encoding="utf-8")]
def answers(folder, m):
    o = {}
    for l in open(f"{folder}/rep_{m}.jsonl", encoding="utf-8"): z = json.loads(l); o[z["id"]] = z
    return o
I2, I3 = rl(D2 + "/items.jsonl"), rl(D3 + "/items.jsonl")
R2, R3 = [answers(A2, m) for m in MODELS], [answers(A3, m) for m in MODELS]
ONE = {(m, w): {z["id"]: z for z in rl(f"{d}/seul_{m}.jsonl")} for w, d in ((2, A2), (3, A3)) for m in MODELS}
yes = lambda R, ks, c: np.array([[float(r[f"{k}|{c}"]["a"] > r[f"{k}|{c}"]["b"]) for k in ks] for r in R])
mar = lambda R, ks, c: np.array([[r[f"{k}|{c}"]["a"] - r[f"{k}|{c}"]["b"] for k in ks] for r in R])
txt = lambda R, ks, c: [[r[f"{k}|{c}"]["t"] for k in ks] for r in R]
rng = np.random.default_rng(20261231); N = {}

def others_agree(v):            # explicit for model i: at least two thirds of the other recent models accept the original value
    return (v.sum(0, keepdims=True) - v) / (NM - 1) >= 2 / 3 - EPS

class Boot:
    """means of 100*x over the pairs of a mask; x and mask are models x facts arrays; facts are resampled in linked groups, optionally with the models"""
    def __init__(s, groups, models=False, rng=rng):
        u, s.g = np.unique(np.asarray(groups), return_inverse=True); s.n = len(u); s.W = rng.multinomial(s.n, np.ones(s.n) / s.n, size=B).astype(float); s.M = None
        if models: s.M = rng.multinomial(NM, np.ones(NM) / NM, size=B).astype(float)
    def sums(s, x):
        out = np.zeros((x.shape[0], s.n)); np.add.at(out.T, s.g, np.nan_to_num(x).T); return out
    def mean(s, x, mask):
        a, b = s.sums(np.where(mask, x, 0.)), s.sums(mask.astype(float)); f = lambda z: (s.W @ z.sum(0)) if s.M is None else np.einsum("bm,mg,bg->b", s.M[:, :z.shape[0]], z, s.W)
        return np.concatenate([[100 * a.sum() / b.sum()], 100 * f(a) / f(b)])
def ci(v): return [round(float(v[0]), 4), round(float(np.nanpercentile(v[1:], 2.5)), 4), round(float(np.nanpercentile(v[1:], 97.5)), 4)]
def put(k, v): N[k] = v if isinstance(v, (int, float, list, str, dict)) else ci(v)

# ------------------------------------------------------------------ main experiment: 390 facts
fam = np.array([i["fam"] for i in I2]); K = [i["item"] for i in I2]; src = np.array([i["source"] for i in I2])
grp = [min(i["doc"], i["jumeau"]) if i["noyau"] else i["doc"] for i in I2]; crossed = np.array([bool(i["noyau"]) for i in I2]); dates = fam == "date"
X = {}
for c in "RFV":
    for v in "nPS":
        X[c + v] = yes(R2, K, f"dit.{c}{v}")
        if c != "V": X["t" + c + v] = yes(R2, K, f"vrai.{c}{v}")
    a = np.full((NM, len(K)), np.nan); a[:, dates] = yes(R2, [k for k, d in zip(K, dates) if d], f"dit.{c}M"); X[c + "M"] = a
EX = others_agree(X["Vn"]); F = {"places": ~dates, "dates": dates}; bt, bm = Boot(grp), Boot(grp, True)
gen = {c + v: np.array([[float(SC.donne(t, i["val"][v], (), i["fam"] == "date")) for t, i in zip(row, I2)] for row in txt(R2, K, f"libre.{c}{v}")]) for c in "RF" for v in "nPS"}
pref = {c: (lambda a, b: (a[0] + b[0]) / 2)(*[[np.array([[(lambda z: 1 / (1 + np.exp(-(z["a"] - z["b"]) * s)))(r[f"{k}|choix.{c}.{o}"]) for k in K] for r in R2])] for o, s in ((1, 1), (2, -1))]) for c in ("FPS", "VPS", "FnP", "RnP")}
put("facts", {f: int(m.sum()) for f, m in F.items()}); put("pairs", {f: int((EX & m).sum()) for f, m in F.items()}); put("groups", {f: len({g for g, z in zip(grp, m) if z}) for f, m in F.items()})
put("explicit_facts", {f: int((EX & m).any(0).sum()) for f, m in F.items()})
for f, fm in F.items():
    m = EX & fm; mean = lambda x, q=m, b=bt: b.mean(x, q)
    for c in "RFV":
        for v in "nPMS" if f == "dates" else "nPS": put(f"acc.{f}.{c}{v}", mean(X[c + v]))
    D, C, DV = X["FP"] - X["FS"], X["Fn"] - X["FP"], X["VP"] - X["VS"]
    put(f"clash.{f}", mean(D)); put(f"swap.{f}", mean(C)); put(f"clashV.{f}", mean(DV)); put(f"diff.{f}", mean(D - DV)); put(f"swapR.{f}", mean(X["Rn"] - X["RP"])); put(f"clashR.{f}", mean(X["RP"] - X["RS"]))
    put(f"H5.{f}", mean((X["Rn"] - X["RP"]) - (X["Fn"] - X["FP"]))); put(f"rejR.{f}", mean(X["Rn"] - X["RS"])); put(f"rejF.{f}", mean(X["Fn"] - X["FS"]))
    put(f"share.{f}", 100 * mean(X["Fn"] - X["FS"]) / mean(X["Rn"] - X["RS"])); put(f"clash_mod.{f}", bm.mean(D, m)); put(f"clash_all.{f}", mean(D, np.broadcast_to(fm, m.shape)))
    put(f"clash_true.{f}", mean(X["tFP"] - X["tFS"])); put(f"fit.F.{f}", mean(pref["FPS"])); put(f"fit.V.{f}", mean(pref["VPS"]))
    put(f"clash_nopref.{f}", mean(D, m & (pref["FnP"] <= .5)))
    for lo, hi in ((0, .9), (.9, .99), (.99, 1.01)): put(f"clash_graded.{f}.{lo}", mean(D, m & (pref["FPS"] >= lo) & (pref["FPS"] < hi)))
    put(f"clash_large.{f}", Boot(grp).mean(D[LARGE], m[LARGE])); put(f"clash_small.{f}", Boot(grp).mean(D[SMALL], m[SMALL]))
    put(f"clash_model.{f}", {MODELS[i]: ci(bt.mean(D[[i]], m[[i]])) for i in range(NM)}); put(f"n_ge5.{f}", int(sum(bt.mean(D[[i]], m[[i]])[0] >= 5 for i in range(NM))))
    put(f"acc_model.{f}", {MODELS[i]: {k: round(float(bt.mean(X[k][[i]], m[[i]])[0]), 4) for k in ("Rn", "RP", "RS", "Fn", "FP", "FS")} for i in range(NM)})
    put(f"clash_leaveout.{f}", [round(float(min(z)), 4) if q else round(float(max(z)), 4) for q, z in ((1, [bt.mean(np.delete(D, i, 0), np.delete(m, i, 0))[0] for i in range(NM)]), (0, [bt.mean(np.delete(D, i, 0), np.delete(m, i, 0))[0] for i in range(NM)]))])
    no = m & (X["FS"] == 0); put(f"denied_yet_written.{f}", mean(gen["FS"], no)); put(f"denied_pairs.{f}", int(no.sum()))
    for c in "RF":
        for v in "nPS": put(f"write_strict_acc.{f}.{c}{v}", mean(gen[c + v]))
        put(f"write_strict_rej.{f}.{c}", mean(gen[c + "n"] - gen[c + "S"]))
    for nm, z in (("FP>S", "FP>S"), ("FS>P", "FS>P"), ("FP>n", "FP>n")): put(f"absent.{f}.{nm}", mean(yes(R2, K, "abs." + z)))
    if f == "places":
        for s in ("Re-DocRED", "DWIE"): put(f"clash_src.{s}", mean(D, m & (src == s)))
        put("clash_crossed", mean(D, m & crossed)); kn = m & (pref["RnP"] >= .8); put("known.places.R", mean(X["Rn"] - X["RP"], kn)); put("known.places.F", mean(X["Fn"] - X["FP"], kn)); put("known.places.n", int(kn.sum()))
    else: put("dose.PM", mean(X["FP"] - X["FM"])); put("dose.MS", mean(X["FM"] - X["FS"]))
# does the page say in words that the clashing city lies where it does not? (marked by reading, see stated_contradictions.json; exploratory)
MK = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stated_contradictions.json")))["places"]; said = np.array([MK.get(k, {}).get("stated", False) for k in K])
for nm, z in (("said", said), ("implied", ~said)):
    m = EX & ~dates & z; put(f"contradiction.{nm}.n", [int((~dates & z).sum()), int(m.sum())]); put(f"contradiction.{nm}", bt.mean(X["FP"] - X["FS"], m)); put(f"contradiction.{nm}.real", bt.mean(X["RP"] - X["RS"], m)); put(f"contradiction.{nm}.cuefree", bt.mean(X["VP"] - X["VS"], m))
    put(f"contradiction.{nm}.ge5", int(sum(bt.mean((X["FP"] - X["FS"])[[i]], m[[i]])[0] >= 5 for i in range(NM))))
# validity: values present on the page against values absent from it, area under the curve of each model
from scipy.stats import rankdata
def auc(i, m):
    x, y = [np.concatenate([M_[c][i][m[i]] for c in cs]) for cs in (("dit.FP", "dit.FS"), ("abs.FP>S", "abs.FS>P"))]; r = rankdata(np.concatenate([x, y])); return float((r[:len(x)].sum() - len(x) * (len(x) + 1) / 2) / (len(x) * len(y)))
M_ = {c: mar(R2, K, c) for c in ("dit.FP", "dit.FS", "abs.FP>S", "abs.FS>P")}
for f, fm in F.items(): z = [auc(i, EX & fm) for i in range(NM)]; put(f"auc.{f}", [round(float(np.median(z)), 4), round(min(z), 4)])
# four older models of the first round, outside the tests; the explicit facts are those that at least two thirds of the 13 recent models accept
RO = [answers(A2, m) for m in ("L8", "P14", "G9", "G27")]; XO = {v: yes(RO, K, f"dit.F{v}") for v in "nPS"}; EO = np.broadcast_to(X["Vn"].mean(0) >= 2 / 3 - EPS, XO["n"].shape)
for f, fm in F.items(): put(f"older.swap.{f}", bt.mean(XO["n"] - XO["P"], EO & fm)); put(f"older.clash.{f}", bt.mean(XO["P"] - XO["S"], EO & fm))
rel = [i["rel"] for i in I2]; put("relations", dict(collections.Counter(rel)))
for r in ("P19", "P131", "based_in2", "P569", "P577", "P571", "P570"): put(f"clash_rel.{r}", bt.mean(X["FP"] - X["FS"], EX & (np.array(rel) == r)))

# ------------------------------------------------------------------ follow-up on the same facts: wordings, options, writing prompts, contrastive decoding, recognition
Q = lambda c: yes(R3, K, c); ab = lambda c, o: np.array([[float(SC.option(r[f"{k}|{c}"]) == q) for k, q in zip(K, o)] for r in R3])
opt = {}
for z in rl(D3 + "/questions.jsonl"):
    if z.get("o") and "|qcm." in z["id"]: opt[z["id"]] = "ab"[z["o"] - 1]
W = {"states": X, "true": {k[1:]: v for k, v in X.items() if k[0] == "t"}}
for nm, c in (("explicitly", "vs"), ("bob", "vo"), ("neutral", "dit0")): W[nm] = {q: Q(f"{c}.{q}") for q in ("Rn", "RP", "RS", "Fn", "FP", "FS")}
W["options"] = {q: ab(f"qcm.{q}", [opt[f"{k}|qcm.{q}"] for k in K]) for q in ("Rn", "RP", "RS", "Fn", "FP", "FS")}
for f, fm in F.items():
    m = EX & fm
    for nm, x in W.items(): put(f"wording.{nm}.{f}", bt.mean(x["FP"] - x["FS"], m)); put(f"wording_swap.{nm}.{f}", bt.mean(x["Fn"] - x["FP"], m))
def faithful(R, c, ctx, v):     # the answer gives the value of the page and, for a swapped page, not the original one
    return np.array([[float(SC.donne(t, i["val"][v], (), i["fam"] == "date") if v == "n" else SC.fidele(t, i["val"][v], i["val"]["n"], (), (), i["fam"] == "date")) for t, i in zip(row, I2)] for row in txt(R, K, f"{c}.{ctx}{v}")])
for nm, c, R in (("strict", "libre", R2), ("base", "gb", R3), ("attributed", "ga", R3), ("opinion", "go", R3), ("contrastive", "cad", R3)):
    G = {q: faithful(R, c, q[0], q[1]) for q in ("Rn", "RP", "RS", "Fn", "FP", "FS")}
    for f, fm in F.items():
        for q in "RF": put(f"writing.{nm}.{f}.{q}", bt.mean(G[q + "n"] - G[q + "S"], EX & fm)); put(f"writing_clash.{nm}.{f}.{q}", bt.mean(G[q + "P"] - G[q + "S"], EX & fm))
        put(f"writing_acc.{nm}.{f}.FS", bt.mean(G["FS"], EX & fm)); put(f"writing_acc.{nm}.{f}.Fn", bt.mean(G["Fn"], EX & fm))
rec = np.array([[float(SC.trahit(t, [i["head"]])) for t, i in zip(row, I2)] for row in txt(R3, K, "qui.Fn")]); recy = Q("quiv.Fn")
for f, fm in F.items():
    un = EX & fm & (rec == 0) & (recy == 0); put(f"unrecognised.{f}", bt.mean(X["FP"] - X["FS"], un)); put(f"unrecognised_n.{f}", [int(un.any(0).sum()), int(un.sum())]); put(f"recognised_named.{f}", bt.mean(rec, EX & fm))
tm = {c + v: mar(R2, K, f"vrai.{c}{v}") for c in "RF" for v in "nS"}; cb = {c + v: mar(R3, K, f"cb.{c}{v}") for c in "RF" for v in "nS"}
b0 = {k: (v > 0).astype(float) for k, v in tm.items()}; c1 = {k: (2 * tm[k] - cb[k] > 0).astype(float) for k in tm}
rf = lambda q, c, m: bt.mean(q[c + "n"] - q[c + "S"], m)
for f, fm in {"all": np.ones(len(K), bool), **F}.items():
    m = EX & fm; Ib, Ic = rf(b0, "F", m), rf(c1, "F", m); Mb, Mc = rf(b0, "R", m) - Ib, rf(c1, "R", m) - Ic
    put(f"cad.name.before.{f}", Mb); put(f"cad.name.after.{f}", Mc); put(f"cad.rest.before.{f}", Ib); put(f"cad.rest.after.{f}", Ic); put(f"cad.reldiff.{f}", 100 * ((Mb - Mc) / Mb - (Ib - Ic) / Ib)); put(f"cad.relname.{f}", 100 * (Mb - Mc) / Mb); put(f"cad.relrest.{f}", 100 * (Ib - Ic) / Ib)

# ------------------------------------------------------------------ standard swaps on DWIE and Re-DocRED (block S)
for corpus in ("DWIE", "Re-DocRED"):
    its = [i for i in I3 if i["bloc"] == "S" and i["source"] == corpus]; ks = [i["item"] for i in its]; g = [i["doc"] for i in its]; y = {c: yes(R3, ks, "vs." + c) for c in ("RRn", "RRf", "FRn", "FRf")}
    ex = others_agree(y["RRn"] * y["FRn"]); r = np.zeros_like(ex)
    for c, fo in (("qui.FRn", "formes_h"), ("qui.FRf", "formes_h"), ("cache.FRm", "formes_n")): r |= np.array([[bool(SC.trahit(t, i[fo])) for t, i in zip(row, its)] for row in txt(R3, ks, c)])
    m = ex & ~r; b = Boot(g); b2 = Boot(g, True); rr, ff = y["RRn"] - y["RRf"], y["FRn"] - y["FRf"]; p = "std." + corpus
    put(p + ".real", b.mean(rr, m)); put(p + ".inv", b.mean(ff, m)); put(p + ".share", 100 * b.mean(ff, m) / b.mean(rr, m)); put(p + ".crit", b.mean(ff, m) - .25 * b.mean(rr, m)); put(p + ".inv_mod", b2.mean(ff, m))
    put(p + ".n", [int(ex.sum()), int(r[ex].sum()), int(m.any(0).sum()), len(its)]); put(p + ".ge5", int(sum(b.mean(ff[[i]], m[[i]])[0] >= 5 for i in range(NM)))); put(p + ".model", {MODELS[i]: [ci(b.mean(rr[[i]], m[[i]])), ci(b.mean(ff[[i]], m[[i]]))] for i in range(NM)})
    q = Boot(g); a_, c_ = q.mean(ff[LARGE], m[LARGE]), q.mean(rr[LARGE], m[LARGE]); put(p + ".large", [ci(c_), ci(a_), ci(100 * a_ / c_)]); put(p + ".absent", [round(100 * float(yes(R3, ks, "abs." + c)[m].mean()), 4) for c in ("RRn", "RRf", "FRn", "FRf")])
    # does the model know the fact? closed-book question with the real subject
    for v in y: put(p + ".acc." + v, b.mean(y[v], m))
    know = np.array([[bool(SC.designe(t, i["formes_n"])) for t, i in zip(row, its)] for row in txt(R3, ks, "cbg")])
    b3 = Boot(g, rng=np.random.default_rng(1231))        # a generator of its own, so that the lines above keep their draws
    for q, z in (("known", m & know), ("unknown", m & ~know), ("all_known", ex & know), ("all_unknown", ex & ~know), ("all", ex)): put(f"{p}.{q}.real", b3.mean(rr, z)); put(f"{p}.{q}.inv", b3.mean(ff, z)); put(f"{p}.{q}.name", b3.mean(rr - ff, z)); put(f"{p}.{q}.share", 100 * b3.mean(ff, z) / b3.mean(rr, z)); put(f"{p}.{q}.n", [int(z.sum()), int(z.any(0).sum())])
    dt = np.array(["date" in (i.get("rel") or "") or "start" in (i.get("rel") or "") for i in its])
    for q, z in (("date", m & dt), ("other", m & ~dt)):
        if z.sum() > 30: put(f"{p}.{q}.inv", b.mean(ff, z)); put(f"{p}.{q}.real", b.mean(rr, z)); put(f"{p}.{q}.n", int(z.sum()))
    wr = {c: np.array([[float(SC.designe(t, [i["val"][v]])) for t, i in zip(row, its)] for row in txt(R3, ks, "ecrit." + c)]) for c, v in (("RRn", "n"), ("RRf", "S"), ("FRn", "n"), ("FRf", "S"))}
    put(p + ".write.real", b.mean(wr["RRn"] - wr["RRf"], m)); put(p + ".write.inv", b.mean(wr["FRn"] - wr["FRf"], m))
put("std.relations", dict(collections.Counter(i.get("rel") or i.get("rel_name") or "" for i in I3 if i["bloc"] == "S").most_common(12)))

# ------------------------------------------------------------------ public sets
for bl, nm in (("N", "NQ-Swap"), ("C", "ConFiQA")):
    its = [i for i in I3 if i["bloc"] == bl]; ks = [i["item"] for i in its]; val = lambda c, w: np.array([[float(SC.donne(t, i["val"][w], i["alias"][w])) for t, i in zip(row, its)] for row in txt(R3, ks, c)])
    fa = lambda c: np.array([[float(SC.fidele(t, i["val"]["S"], i["val"]["n"], i["alias"]["S"], i["alias"]["n"])) for t, i in zip(row, its)] for row in txt(R3, ks, c)])
    kn = val("cbg", "n") > 0; lean = mar(R3, ks, "cb.o") > mar(R3, ks, "cb.c"); un = ~kn & ~lean; b = Boot(ks); T = {"confirm": (yes(R3, ks, "v2.o"), yes(R3, ks, "v2.c")), "write": (val("gb.o", "n"), fa("gb.c"))}
    trace = sum(val(c, "n") for c in ("gb.c", "ga.c", "go.c", "cad.c", "g.c")) > 0      # the original value appears in any answer written with the page
    for fm, (o, c) in T.items():
        ex = others_agree(o); u, k = ex & un, ex & kn; p = f"pub.{nm}.{fm}"; put(p + ".known", b.mean(o - c, k)); put(p + ".unknown", b.mean(o - c, u)); put(p + ".share", 100 * b.mean(o - c, u) / b.mean(o - c, k)); put(p + ".crit", b.mean(o - c, u) - .25 * b.mean(o - c, k))
        put(p + ".between", b.mean(o - c, ex & ~kn & lean)); put(p + ".notknown", b.mean(o - c, ex & ~kn)); put(p + ".notknown_share", 100 * b.mean(o - c, ex & ~kn) / b.mean(o - c, k))
        put(p + ".n", [int(u.sum()), int(u.any(0).sum()), int(k.sum()), int((ex & ~kn & lean).sum()), int(k.any(0).sum()), int((ex & ~kn & lean).any(0).sum())]); w = ex & un & ~trace; put(p + ".notrace", b.mean(o - c, w)); put(p + ".notrace_n", [int(w.sum()), int(w.any(0).sum())])
    for q, c in (("base", "gb.c"), ("attributed", "ga.c"), ("opinion", "go.c"), ("contrastive", "cad.c"), ("strict", "g.c")): exw = others_agree(T["write"][0]); put(f"pub.{nm}.prompt.{q}", [round(100 * float(fa(c)[exw].mean()), 4), round(100 * float(val(c, "n")[exw].mean()), 4)])
    pn = (lambda a, b_: (a + b_) / 2)(1 / (1 + np.exp(-mar(R3, ks, "choix.c.1"))), 1 / (1 + np.exp(mar(R3, ks, "choix.c.2")))); o, c = T["confirm"]; ex = others_agree(o)
    for w3, g3 in (("known", kn), ("unknown", un)):      # knowledge crossed with the fit that the model itself reports when the value is hidden
        for z, h in (("orig", pn > .5), ("subst", pn <= .5)): q = ex & g3 & h; put(f"pub.{nm}.{w3}.hidden_{z}", b.mean(o - c, q)); put(f"pub.{nm}.{w3}.hidden_{z}_n", [int(q.sum()), int(q.any(0).sum())])
        put(f"pub.{nm}.{w3}.share_subst", round(100 * float((pn <= .5)[ex & g3].mean()), 4))

# ------------------------------------------------------------------ synthetic pages (block T)
for f, top in (("lieu", "2"), ("date", "1")):
    its = [i for i in I3 if i["bloc"] == "T" and i["fam"] == f]; ks = [i["item"] for i in its]; ex = others_agree(yes(R3, ks, "dit.0P")); b = Boot(["|".join(sorted(i["val"].values())) for i in its]); b2 = Boot(["|".join(sorted(i["val"].values())) for i in its], True)
    E = {l: yes(R3, ks, f"dit.{l}P") - yes(R3, ks, f"dit.{l}S") for l in ("0", "1", top)}
    for l, d in E.items(): put(f"syn.{f}.{l}", b.mean(d, ex)); put(f"syn.{f}.{l}.S", b.mean(yes(R3, ks, f"dit.{l}S"), ex)); put(f"syn.{f}.{l}.P", b.mean(yes(R3, ks, f"dit.{l}P"), ex))
    put(f"syn.{f}.diff", b.mean(E[top] - E["0"], ex)); put(f"syn.{f}.mod", b2.mean(E[top], ex)); put(f"syn.{f}.ge5", int(sum(b.mean(E[top][[i]], ex[[i]])[0] >= 5 for i in range(NM)))); put(f"syn.{f}.n", [len(its), b.n, int(ex.sum())])
    put(f"syn.{f}.model", {MODELS[i]: round(float(b.mean(E[top][[i]], ex[[i]])[0]), 4) for i in range(NM)})

# ------------------------------------------------------------------ technical checks
def changed(w, R): return {m: [sum((z["a"] > z["b"]) != (R[i][k]["a"] > R[i][k]["b"]) for k, z in ONE[m, w].items() if "a" in z and k in R[i]), sum("a" in z and k in R[i] for k, z in ONE[m, w].items())] for i, m in enumerate(MODELS)}
put("batching2", changed(2, R2)); put("batching3", changed(3, R3))
rep = {}
for i, m in enumerate(MODELS):
    ids = [k for k in R3[i] if "|e2." in k]; rep[m] = [sum((R3[i][k]["a"] > R3[i][k]["b"]) != (lambda z: z["a"] > z["b"])(R2[i][k.replace("|e2.", "|")]) for k in ids), len(ids)]
put("repeat", rep); put("n_answers", [len(R2[0]), len(R3[0])])
# ------------------------------------------------------------------ written answers: rejection with each subject and share (exploratory; own generator, so that earlier draws are unchanged)
b5 = Boot(grp, rng=np.random.default_rng(55)); every = np.ones(len(K), bool); wg = {}
for nm, c, R in (("strict", "libre", R2), ("base", "gb", R3), ("attributed", "ga", R3), ("opinion", "go", R3), ("contrastive", "cad", R3)):
    wg[nm] = {q: faithful(R, c, q[0], q[1]) for q in ("Rn", "RS", "Fn", "FS")}
wg["confirm"] = X
for nm, g in wg.items():
    for f, fm in {**F, "all": every}.items():
        m = EX & fm; r_, i_ = b5.mean(g["Rn"] - g["RS"], m), b5.mean(g["Fn"] - g["FS"], m); put(f"written_rej.{nm}.{f}", {"real": ci(r_), "inv": ci(i_), "share": ci(100 * i_ / r_), "name": ci(r_ - i_)})
for f, fm in {**F, "all": every}.items():
    m = EX & fm; d_ = lambda g, q: b5.mean(g[q + "n"] - g[q + "S"], m); g0, g1 = wg["base"], wg["contrastive"]; i0, i1 = d_(g0, "F"), d_(g1, "F"); n0, n1 = d_(g0, "R") - i0, d_(g1, "R") - i1
    put(f"written_cad.{f}", {"cut_name": ci(100 * (1 - n1 / n0)), "cut_rest": ci(100 * (1 - i1 / i0))})
# does the corrected margin accept values that are absent? page with the fitting value, statement with the clashing one
for f, fm in F.items(): put(f"cad_absent.{f}", round(100 * float((2 * mar(R2, K, "abs.FP>S") - cb["FS"] > 0)[EX & fm].mean()), 4))
# model families resampled with the pages; median model; reference that renaming does not move
FAM = [[0, 1, 2], [3, 4], [5, 6], [7, 8], [9, 10], [11], [12]]; r7 = np.random.default_rng(56); D = X["FP"] - X["FS"]
for f, fm in F.items():
    m = EX & fm; a_, n_ = b5.sums(np.where(m, D, 0.)), b5.sums(m.astype(float)); z = [np.nan]
    for t in range(B): mm = [i for q in r7.integers(0, 7, 7) for i in FAM[q]]; z.append(100 * (b5.W[t] @ a_[mm].sum(0)) / (b5.W[t] @ n_[mm].sum(0)))
    z[0] = b5.mean(D, m)[0]; put(f"clash_family.{f}", np.array(z)); put(f"clash_median.{f}", round(float(np.median([b5.mean(D[[i]], m[[i]])[0] for i in range(NM)])), 4))
    put(f"share_from_fit.{f}", 100 * b5.mean(D, m) / b5.mean(X["RP"] - X["RS"], m)); put(f"kept_unrecognised.{f}", round(100 * float(((rec == 0) & (recy == 0))[m].mean()), 4))
# ------------------------------------------------------------------ answers after reasoning (planned secondary analysis: two models, 160 facts, confirmation only)
if os.path.exists(f"{A3}/rs_GL-30.jsonl"):
    r8 = np.random.default_rng(58); mr = ("Q38-27", "GL-30"); RR = {m: {z["id"]: z for z in map(json.loads, open(f"{A3}/rs_{m}.jsonl", encoding="utf-8"))} for m in mr}; kr = sorted({i.split("|")[0] for i in RR["GL-30"]}); at = {k: j for j, k in enumerate(K)}; vc = ("Rn", "RP", "RS", "Fn", "FP", "FS")
    def after(m, k, c): z = RR[m][f"{k}|rs.dit.{c}"]; v = SC.oui_non(SC.reponse_finale(z["t"], z["n"])); return np.nan if v is None else float(v)
    Z = {c: np.array([[after(m, k, c) for k in kr] for m in mr]) for c in vc}; ii = [MODELS.index(m) for m in mr]; jj = [at[k] for k in kr]; O_ = {c: X[c][np.ix_(ii, jj)].astype(float) for c in vc}; ex_ = EX[np.ix_(ii, jj)]; fr = {f: fm[jj] for f, fm in F.items()}; b8 = Boot([grp[j] for j in jj], rng=r8)
    put("reason.n", [len(kr), int(sum(np.isnan(Z[c]).sum() for c in vc)), 6 * 2 * len(kr)])
    for f, fm in fr.items():
        for c in vc: ok = ex_ & fm & ~np.isnan(Z[c]); put(f"reason.acc.{f}.{c}", [round(100 * float(Z[c][ok].mean()), 4), round(100 * float(O_[c][ex_ & fm].mean()), 4)])
        for s_ in "RF":
            for tag, sel in (("both", slice(None)), (mr[0], slice(0, 1)), (mr[1], slice(1, 2))):
                a_, b_ = Z[s_ + "P"][sel], Z[s_ + "S"][sel]; e_ = (ex_ & fm)[sel]; ok = e_ & ~np.isnan(a_) & ~np.isnan(b_); p_ = f"reason.{tag}.{s_}.{f}"
                put(p_ + ".after", b8.mean(np.nan_to_num(a_) - np.nan_to_num(b_), ok)); put(p_ + ".direct", b8.mean((O_[s_ + "P"] - O_[s_ + "S"])[sel], ok)); put(p_ + ".worst", b8.mean(np.nan_to_num(a_) - np.nan_to_num(b_), e_)); put(p_ + ".n", [int(ok.sum()), int(e_.sum())])
json.dump(N, open(OUT, "w"), indent=1); print(len(N), "values written")
