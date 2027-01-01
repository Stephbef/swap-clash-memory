"""Planned secondary analysis: clash effect with and without reasoning, same facts, same question, two models.
usage: reasoning.py MAIN_DATA MAIN_ANSWERS FOLLOWUP_DATA FOLLOWUP_ANSWERS SCORING_DIR"""
import json, os, sys
import numpy as np
D2, A2, D3, A3, S = sys.argv[1:6]; sys.path.insert(0, S); import e3_score as SC
rl = lambda f: [json.loads(l) for l in open(f, encoding="utf-8")]
REC = ["G4-4", "G4-12", "G4-31", "Q35-9", "Q38-27", "OL-7", "OL-32", "GR-8", "GR-30", "MI-8", "MI-14", "GL-30", "EX-33"]
I = {i["item"]: i for i in rl(D2 + "/items.jsonl")}; facts = sorted({z["item"] for z in rl(D3 + "/questions.jsonl") if z["typ"] == "rs"}); V = ("Rn", "RP", "RS", "Fn", "FP", "FS")
ans = {m: {z["id"]: z for z in rl(f"{A2}/rep_{m}.jsonl")} for m in REC}; yes = lambda m, k, c: float(ans[m][f"{k}|dit.{c}"]["a"] > ans[m][f"{k}|dit.{c}"]["b"])
rng = np.random.default_rng(20261231)
for m in ("Q38-27", "GL-30"):
    f = f"{A3}/rs_{m}.jsonl"
    if not os.path.exists(f): print(m, "no answers with reasoning"); continue
    R = {z["id"]: z for z in rl(f)}; print(m, len(R), "answers with reasoning"); T, none = {}, 0
    for k in facts:
        expl = sum(yes(o, k, "Vn") for o in REC if o != m) >= 2 / 3 * 12 - 1e-9
        r = {c: (lambda z: None if z is None else SC.oui_non(SC.reponse_finale(z["t"], z.get("n"))))(R.get(f"{k}|rs.dit.{c}")) for c in V}; none += sum(v is None for v in r.values())
        if expl: T[k] = (r, {c: yes(m, k, c) for c in V})
    print("  unreadable or unfinished:", none, "of", len(facts) * 6)
    for fam in ("lieu", "date"):
        for subj in "RF":
            K = [k for k in T if I[k]["fam"] == fam and all(T[k][0][subj + v] is not None for v in "PS")]; g = [min(I[k]["doc"], I[k]["jumeau"]) if I[k]["noyau"] else I[k]["doc"] for k in K]; u, gi = np.unique(g, return_inverse=True); W = rng.multinomial(len(u), np.ones(len(u)) / len(u), size=5000)
            def e(x): s, n = np.bincount(gi, x, len(u)), np.bincount(gi, minlength=len(u)); b = 100 * (W @ s) / (W @ n); return f"{100 * np.mean(x):.1f} [{np.percentile(b, 2.5):.1f}, {np.percentile(b, 97.5):.1f}]"
            w = np.array([float(T[k][0][subj + "P"]) - float(T[k][0][subj + "S"]) for k in K]); o = np.array([T[k][1][subj + "P"] - T[k][1][subj + "S"] for k in K]); print(f"  {fam} {'real' if subj == 'R' else 'invented'}: {len(K)} facts | with reasoning {e(w)} | without {e(o)} | difference {e(w - o)}")
