"""Counts the answers of the two readers and gives the clash effect (invented subject, explicit pairs) on the pages that they judged.
usage: human_check.py ROUND1_ITEMS.jsonl ROUND1_ANSWERS_FOLDER OUT.json   (answers: rep_MODEL.jsonl or rep_MODEL.jsonl.gz)"""
import csv, gzip, json, os, sys
import numpy as np
ITEMS, ANS, OUT = sys.argv[1:4]
MODELS = ["G4-4", "G4-12", "G4-31", "Q35-9", "Q38-27", "OL-7", "OL-32", "GR-8", "GR-30", "MI-8", "MI-14", "GL-30", "EX-33"]
def lines(f):
    o = open(f, encoding="utf-8") if os.path.exists(f) else gzip.open(f + ".gz", "rt", encoding="utf-8")
    with o: return [json.loads(l) for l in o]
fam = {i["item"]: {"lieu": "places", "date": "dates"}[i["fam"]] for i in lines(ITEMS)}
H = {r["item"]: (r["reader_1"], r["reader_2"]) for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "answers.csv")))}
yes = {c: np.zeros((13, len(H))) for c in ("Vn", "FP", "FS")}; ks = list(H)
for i, m in enumerate(MODELS):
    R = {z["id"]: z for z in lines(f"{ANS}/rep_{m}.jsonl")}
    for c in yes: yes[c][i] = [R[f"{k}|dit.{c}"]["a"] > R[f"{k}|dit.{c}"]["b"] for k in ks]
EX = (yes["Vn"].sum(0) - yes["Vn"]) / 12 >= 2 / 3 - 1e-9; D = yes["FP"] - yes["FS"]; rng = np.random.default_rng(20270101); N = {}
def effect(js):
    js = np.array(js); w = rng.multinomial(len(js), np.ones(len(js)) / len(js), size=5000); a, n = (D * EX)[:, js].sum(0), EX[:, js].sum(0); b = 100 * (w @ a) / (w @ n)
    return [round(float(x), 4) for x in (100 * a.sum() / n.sum(), *np.percentile(b, [2.5, 97.5]))]
for f in ("places", "dates"):
    q = [j for j, k in enumerate(ks) if fam[k] == f]
    for r in (0, 1): N[f"reader{r + 1}.{f}"] = {c: sum(H[ks[j]][r] == c for j in q) for c in ("fitting", "clashing", "no_choice")}
    N[f"clash.all.{f}"] = effect(q); N[f"clash.both_fitting.{f}"] = effect([j for j in q if H[ks[j]] == ("fitting", "fitting")]); N[f"pages.both_fitting.{f}"] = sum(H[ks[j]] == ("fitting", "fitting") for j in q)
both = [h for h in H.values() if "no_choice" not in h]; N["both_chose"] = len(both); N["agree"] = sum(a == b for a, b in both)
N["reader2_when_reader1_no_choice"] = {c: sum(h == ("no_choice", c) for h in H.values()) for c in ("fitting", "clashing", "no_choice")}
json.dump(N, open(OUT, "w"), indent=1); print(json.dumps(N))
