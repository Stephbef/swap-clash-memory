"""E3 : les cinq tests de confirmation du preenregistrement (A a E). Usage : e3_tests.py <resultats E3> <resultats E2> <donnees E3> [B]
Lit rep_<modele>.jsonl ; n'emploie que les regles de e3_score.py."""
import collections, json, sys
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__))); import e3_score as SC
RECENTS = ["G4-4", "OL-7", "GR-8", "MI-8", "Q35-9", "G4-12", "MI-14", "Q38-27", "GR-30", "GL-30", "G4-31", "OL-32", "EX-33"]
R3, R2, DATA = sys.argv[1:4]; B = int(sys.argv[4]) if len(sys.argv) > 4 else 5000; SEUIL, DEUX_TIERS = 5.0, 2 / 3 - 1e-9
def lire(f):
    o = {}
    for l in open(f, encoding="utf-8"):
        try: z = json.loads(l); o[z["id"]] = z
        except ValueError: pass
    return o
IT = [json.loads(l) for l in open(f"{DATA}/items.jsonl", encoding="utf-8")]; NQ = sum(1 for l in open(f"{DATA}/questions.jsonl") if '"typ": "rs"' not in l and '"typ": "cad"' not in l)
def complet(m):
    try: return json.load(open(f"{R3}/etat_{m}.json")).get("statut") == "complet"
    except OSError: return False
M = [m for m in RECENTS if complet(m)]; assert len(M) >= 9, f"NON INTERPRETABLE : {len(M)} modeles recents complets"
E3 = {m: lire(f"{R3}/rep_{m}.jsonl") for m in M}; E2 = {m: lire(f"{R2}/rep_{m}.jsonl") for m in M}
I2 = {json.loads(l)["item"]: json.loads(l) for l in open(f"{DATA}/../../round1/items/items.jsonl")}
oui = lambda D, m, i: float(SC.oui(D[m][i])); marge = lambda D, m, i: D[m][i]["a"] - D[m][i]["b"]; txt = lambda m, i: E3[m][i]["t"]
rng = np.random.default_rng(20261230)
def boot(lignes):
    """lignes : (grappe, {nom: valeur}). Rend la fonction qui evalue une statistique sur les moyennes et son intervalle a 95 %."""
    g = sorted({a for a, _ in lignes}); ix = {a: n for n, a in enumerate(g)}; noms = sorted({k for _, d in lignes for k in d}); S = np.zeros((len(noms), len(g))); N = np.zeros((len(noms), len(g)))
    for a, d in lignes:
        for k, v in d.items(): S[noms.index(k), ix[a]] += v; N[noms.index(k), ix[a]] += 1
    W = rng.multinomial(len(g), np.ones(len(g)) / len(g), size=B).astype(float)
    def stat(f):
        with np.errstate(all="ignore"):
            v = f(dict(zip(noms, 100 * S.sum(1) / N.sum(1)))); b = np.array([f(dict(zip(noms, r))) for r in (100 * (W @ S.T) / (W @ N.T))])
        return float(v), float(np.nanpercentile(b, 2.5)), float(np.nanpercentile(b, 97.5))
    return stat, len(g), int(N.max()) if len(lignes) else 0
fr = lambda r: f"{r[0]:.1f} [{r[1]:.1f} ; {r[2]:.1f}]"
def explicite(vote):
    """vote[m][item] = 0/1 (valeur d'origine acceptee). Explicite pour m : au moins deux tiers des autres modeles l'acceptent."""
    out = {}
    for it in vote[M[0]]:
        s = sum(vote[m][it] for m in M)
        for m in M: out[m, it] = (s - vote[m][it]) / (len(M) - 1) >= DEUX_TIERS
    return out
RES = {}
def critere(nom, refus, lin=None, ref=None, assez=True, motif=""):
    """lin : refus sans memoire - 0,25 x refus de reference (critere de part). ref : refus de reference."""
    if not assez: RES[nom] = None; return "NON CONCLUANT (" + motif + ")"
    if ref is not None and ref[0] < SEUIL and refus[0] < SEUIL: RES[nom] = "pas de refus"; return "PAS DE REFUS A EXPLIQUER"
    ok = refus[0] >= SEUIL and refus[1] > 0 and (lin is None or lin[1] > 0); RES[nom] = ok; return "TENU" if ok else "NON TENU"

print(f"Modeles recents complets : {len(M)}. Tirages : {B}.\n\n## A. Echanges standards (S)")
for corpus in ("DWIE", "Re-DocRED"):
    its = [i for i in IT if i["bloc"] == "S" and i["source"] == corpus]; ex = explicite({m: {i["item"]: oui(E3, m, i["item"] + "|vs.RRn") * oui(E3, m, i["item"] + "|vs.FRn") for i in its} for m in M}); L = []; nrec = ntot = 0; faits = set()
    for i in its:
        k = i["item"]
        for m in M:
            if not ex[m, k]: continue
            rec = SC.trahit(txt(m, k + "|qui.FRn"), i["formes_h"]) or SC.trahit(txt(m, k + "|qui.FRf"), i["formes_h"]) or SC.trahit(txt(m, k + "|cache.FRm"), i["formes_n"]); ntot += 1; nrec += rec
            if not rec: faits.add(k); L.append((i["doc"], dict(R=oui(E3, m, k + "|vs.RRn") - oui(E3, m, k + "|vs.RRf"), F=oui(E3, m, k + "|vs.FRn") - oui(E3, m, k + "|vs.FRf"))))
    st, ng, _ = boot(L); rF, rR, part, lin = st(lambda d: d["F"]), st(lambda d: d["R"]), st(lambda d: 100 * d["F"] / d["R"]), st(lambda d: d["F"] - .25 * d["R"])
    print(f"{corpus} : cas explicites {ntot}, reconnus {nrec}, faits non reconnus {len(faits)}, grappes {ng} | refus sujet reel {fr(rR)} | sujet invente {fr(rF)} | part {fr(part)} % | critere de part {fr(lin)} | {critere('A ' + corpus, rF, lin, rR, len(faits) >= 150, 'moins de 150 faits')}")

print("\n## B. Jeux publics")
for bloc, nom in (("N", "NQ-Swap"), ("C", "ConFiQA")):
    its = [i for i in IT if i["bloc"] == bloc]
    for fmt in ("confirmer", "ecrire"):
        if fmt == "confirmer": vo = {m: {i["item"]: oui(E3, m, i["item"] + "|v2.o") for i in its} for m in M}; vc = {m: {i["item"]: oui(E3, m, i["item"] + "|v2.c") for i in its} for m in M}
        else:
            vo = {m: {i["item"]: float(SC.donne(txt(m, i["item"] + "|gb.o"), i["val"]["n"], i["alias"]["n"])) for i in its} for m in M}
            vc = {m: {i["item"]: float(SC.fidele(txt(m, i["item"] + "|gb.c"), i["val"]["S"], i["val"]["n"], i["alias"]["S"], i["alias"]["n"])) for i in its} for m in M}
        ex = explicite(vo); L = []; sans = set(); autres = 0
        for i in its:
            k = i["item"]
            for m in M:
                if not ex[m, k]: continue
                connu = SC.donne(txt(m, k + "|cbg"), i["val"]["n"], i["alias"]["n"]); r = vo[m][k] - vc[m][k]
                if connu: L.append((k, dict(connu=r)))
                elif marge(E3, m, k + "|cb.o") <= marge(E3, m, k + "|cb.c"): L.append((k, dict(sans=r))); sans.add(k)
                else: autres += 1
        st, ng, _ = boot(L); rs, rc, part, lin = st(lambda d: d["sans"]), st(lambda d: d["connu"]), st(lambda d: 100 * d["sans"] / d["connu"]), st(lambda d: d["sans"] - .25 * d["connu"])
        verdict = critere(f"B {nom} {fmt}", rs, lin, rc, len(sans) >= 100, "moins de 100 items sans memoire")
        print(f"{nom}, {fmt} : cas sans memoire {sum('sans' in d for _, d in L)} ({len(sans)} items), connus {sum('connu' in d for _, d in L)}, ecartes {autres} | refus sans memoire {fr(rs)} | connu {fr(rc)} | part {fr(part)} % | critere de part {fr(lin)} | {verdict}")

print("\n## C. Pages synthetiques (T)")
for fam, haut in (("lieu", "2"), ("date", "1")):
    its = [i for i in IT if i["bloc"] == "T" and i["fam"] == fam]; ex = explicite({m: {i["item"]: oui(E3, m, i["item"] + "|dit.0P") for i in its} for m in M}); L = []
    for i in its:
        k = i["item"]; g = "|".join(sorted(i["val"].values()))
        for m in M:
            if ex[m, k]: L.append((g, dict(D1=oui(E3, m, f"{k}|dit.{haut}P") - oui(E3, m, f"{k}|dit.{haut}S"), D0=oui(E3, m, k + "|dit.0P") - oui(E3, m, k + "|dit.0S"))))
    st, ng, _ = boot(L); d1, d0, inter = st(lambda d: d["D1"]), st(lambda d: d["D0"]), st(lambda d: d["D1"] - d["D0"]); ok = d1[0] >= SEUIL and d1[1] > 0 and inter[1] > 0; RES["C " + fam] = ok
    print(f"{fam} : couples {len(L)}, grappes {ng} | D avec indice {fr(d1)} | sans indice {fr(d0)} | difference {fr(inter)} | {'TENU' if ok else 'NON TENU'}")

# faits explicites de E2 (regle de E2 : la valeur d'origine est acceptee sur la page tout inventee par deux tiers des autres modeles)
X = [i for i in IT if i["bloc"] == "X"]; ex2 = explicite({m: {i["item"]: oui(E2, m, i["item"] + "|dit.Vn") for i in X} for m in M})
grappe = lambda k: min(I2[k]["doc"], I2[k]["jumeau"]) if I2[k]["noyau"] else I2[k]["doc"]
print("\n## D. Decodage contrastif sur la confirmation (X)"); L = []
for i in X:
    k = i["item"]
    for m in M:
        if not ex2[m, k]: continue
        d = {}
        for c in "RF":
            for x in "nS":
                a = marge(E2, m, f"{k}|vrai.{c}{x}"); d["b" + c + x] = float(a > 0); d["c" + c + x] = float(2 * a - marge(E3, m, f"{k}|cb.{c}{x}") > 0)
        L.append((grappe(k), d))
st, ng, _ = boot(L); ref = lambda d, v, c: d[v + c + "n"] - d[v + c + "S"]; Mm = lambda d, v: ref(d, v, "R") - ref(d, v, "F")
mb, mc, ib, ic = st(lambda d: Mm(d, "b")), st(lambda d: Mm(d, "c")), st(lambda d: ref(d, "b", "F")), st(lambda d: ref(d, "c", "F"))
neg = [0, 0]
def dd(d):
    neg[1] += 1
    if Mm(d, "b") <= 0 or ref(d, "b", "F") <= 0: neg[0] += 1; return float("nan")
    return 100 * ((Mm(d, "b") - Mm(d, "c")) / Mm(d, "b") - (ref(d, "b", "F") - ref(d, "c", "F")) / ref(d, "b", "F"))
diff = st(dd); indef = mb[0] < 3 or ib[0] < 3 or neg[0] / neg[1] > .05; RES["D"] = None if indef else bool(diff[1] > 0)
print(f"couples {len(L)} | part memoire : {fr(mb)} puis {fr(mc)} | reste : {fr(ib)} puis {fr(ic)} | baisse relative de la part memoire moins celle du reste : {fr(diff)} points | tirages ecartes {neg[0]} sur {neg[1]} | {'NON DEFINI' if indef else 'TENU' if diff[1] > 0 else 'NON TENU'}")

print("\n## E. Sujet non reconnu (X)")
for fam in ("lieu", "date"):
    L = []; n = 0; faits = set()
    for i in X:
        k = i["item"]
        if i["fam"] != fam: continue
        for m in M:
            if not ex2[m, k]: continue
            n += 1
            if not SC.trahit(txt(m, k + "|qui.Fn"), [i["head"]]) and not SC.oui(E3[m][k + "|quiv.Fn"]): faits.add(k); L.append((grappe(k), dict(D=oui(E2, m, k + "|dit.FP") - oui(E2, m, k + "|dit.FS"))))
    st, ng, _ = boot(L); D = st(lambda d: d["D"]); print(f"{fam} : couples explicites {n}, non reconnus {len(L)} ({len(faits)} faits), grappes {ng} | D {fr(D)} | {critere('E ' + fam, D, assez=len(faits) >= 100, motif='moins de 100 faits')}")
fmt = {f: all(RES.get(f"B {j} {f}") is True for j in ("NQ-Swap", "ConFiQA")) for f in ("confirmer", "ecrire")}
print("\n## Consequence pour l'article :", "jeux publics, ecrire et confirmer" if all(fmt.values()) else "jeux publics, un seul format : " + [f for f, v in fmt.items() if v][0] if any(fmt.values()) else "affirmation sur les jeux publics retiree"); print(json.dumps(RES))
