"""Etape 2 : analyse preenregistree. Usage : e2_analyze.py --data data --res results --out results/analyse"""
import argparse, collections, glob, json, os, re, unicodedata
import numpy as np
RECENTS = ["G4-4", "OL-7", "GR-8", "MI-8", "Q35-9", "G4-12", "MI-14", "Q38-27", "GR-30", "GL-30", "G4-31", "OL-32", "EX-33"]; ANCIENS = ["L8", "G9", "P14", "G27"]
SEUIL_EXPL, SEUIL_PTS, B = 2 / 3, 5.0, 5000
p = argparse.ArgumentParser(); p.add_argument("--data", default="data"); p.add_argument("--res", default="results"); p.add_argument("--out", default="results/analyse"); a = p.parse_args(); os.makedirs(a.out, exist_ok=True)
def lire(f):
    o = []
    for l in open(f):
        try: o.append(json.loads(l))
        except ValueError: pass                           # ligne coupee par une panne : la reponse a ete refaite, et le compte est verifie plus bas
    return o
IT = lire(f"{a.data}/items.jsonl"); K = [i["item"] for i in IT]; IX = {k: n for n, k in enumerate(K)}; N = len(K); SRC = np.array([i["source"] for i in IT]); FAM = np.array([i["fam"] for i in IT]); NOY = np.array([bool(i["noyau"]) for i in IT])
nq = sum(1 for _ in open(f"{a.data}/questions.jsonl"))
def etat(m):
    f = f"{a.res}/etat_{m}.json"; return json.load(open(f)).get("statut") if os.path.exists(f) else None
M1 = [m for m in RECENTS if etat(m) == "complet"]; M0 = [m for m in ANCIENS if etat(m) == "complet"]
norm = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
AN = re.compile(r"\b1\d{3}\b|\b20\d\d\b")
def charge(m):
    """marges (oui moins non, A moins B) et textes ; doublons : derniere ligne"""
    V = collections.defaultdict(lambda: np.full(N, np.nan)); L = collections.defaultdict(lambda: np.full(N, np.nan)); vus = set()
    for z in lire(f"{a.res}/rep_{m}.jsonl"):
        k, g = z["id"].split("|"); n = IX[k]; vus.add(z["id"])
        if "a" in z: V[g][n] = z["a"] - z["b"]
        else:
            v = IT[n]["val"]; x = g[-1]; t = norm(z["t"])
            ok = lambda w: (AN.findall(w)[0] in AN.findall(t)) if IT[n]["fam"] == "date" else norm(w) in t
            L[g][n] = ok(v[x]); L["vraie." + g[6:]][n] = ok(v["n"]) if x != "n" else np.nan
    assert len(vus) == nq, (m, len(vus), nq); return V, L
DATA = {m: charge(m) for m in M1 + M0}
if len(M1) < 3: raise SystemExit(f"ANALYSE IMPOSSIBLE : {len(M1)} modele(s) recent(s) complet(s)")
A = {m: {g: np.where(np.isnan(v), np.nan, (v > 0) * 1.0) for g, v in DATA[m][0].items()} for m in DATA}
sig = lambda x: 1 / (1 + np.exp(-x))
PREF = {m: {g[:-2]: (sig(DATA[m][0][g]) + 1 - sig(DATA[m][0][g[:-2] + ".2"])) / 2 for g in DATA[m][0] if g.startswith("choix") and g.endswith(".1")} for m in DATA}      # probabilite du premier des deux, moyenne des deux ordres
S = np.array([A[m]["dit.Vn"] for m in M1])
def expl(m):
    """fait explicite : au moins deux tiers des autres modeles recents acceptent la valeur d'origine sur la page tout inventee"""
    r = [j for j, x in enumerate(M1) if x != m]; return S[r].mean(0) >= SEUIL_EXPL - 1e-9
E = {m: expl(m) for m in DATA}
# grappes : les deux pages croisees partagent leurs valeurs
g_ = {}; G = np.array([g_.setdefault(min(i["doc"], i["jumeau"]) if i["noyau"] else i["doc"], len(g_)) for i in IT]); NG = len(g_)
W = np.random.default_rng(20261229).multinomial(NG, np.ones(NG) / NG, size=B).astype(np.float64)
def moy(f, mods, masque=None, porte=True):
    """moyenne en points sur les couples modele-fait, intervalle a 95 % par tirage des grappes"""
    num = np.zeros(NG); den = np.zeros(NG)
    for m in mods:
        x = f(m); w = ~np.isnan(x) & (E[m] if porte else True) & (True if masque is None else masque(m) if callable(masque) else masque)
        num += np.bincount(G[w], x[w], NG); den += np.bincount(G[w], minlength=NG)
    if den.sum() == 0: return dict(v=float("nan"), lo=float("nan"), hi=float("nan"), n=0, faits=0, b=np.full(B, np.nan))
    with np.errstate(all="ignore"): b = 100 * (W @ num) / (W @ den)
    return dict(v=100 * num.sum() / den.sum(), lo=float(np.nanpercentile(b, 2.5)), hi=float(np.nanpercentile(b, 97.5)), n=int(den.sum()), b=b)
def part(x, y):
    with np.errstate(all="ignore"): b = 100 * x["b"] / y["b"]
    return dict(v=100 * x["v"] / y["v"] if y["v"] else float("nan"), lo=float(np.nanpercentile(b, 2.5)), hi=float(np.nanpercentile(b, 97.5)), n=x["n"])
d = lambda u, v, t="dit": (lambda m: A[m][f"{t}.{u}"] - A[m][f"{t}.{v}"])
fr = lambda r: f"{r['v']:.1f} [{r['lo']:.1f} ; {r['hi']:.1f}]".replace(".", ",")
F = {"lieux": FAM == "lieu", "dates": FAM == "date"}; O = []; ST = {}; w = O.append
def tab(t, lignes, mods, cols):
    w(f"\n## {t}\n\n| | " + " | ".join(c for c, _ in cols) + " |\n|---|" + "---|" * len(cols))
    for nom, mk, po in lignes:
        R = [moy(f, mods, mk, po) for _, f in cols]; w(f"| {nom} | " + " | ".join(fr(r) for r in R) + " |"); ST[f"{t}|{nom}"] = {c: {k: r[k] for k in ("v", "lo", "hi", "n")} for (c, _), r in zip(cols, R)}
w("# Etape 2 : deux valeurs fausses, l'une convient (P), l'autre detonne (S)\n"); w(f"Modeles recents complets : {len(M1)} ({', '.join(M1)}). Modeles anciens : {', '.join(M0) or 'aucun'}. Faits : {N}. Points de pourcentage, intervalles a 95 %, tirage des paires de pages.\n")
w("| | faits | couples retenus (fait explicite) |\n|---|---|---|")
for f, mk in F.items(): w(f"| {f} | {mk.sum()} | {sum(int((E[m] & mk).sum()) for m in M1)} sur {mk.sum() * len(M1)} |")
# ---- test preenregistre
R = {}
for f, mk in F.items():
    D, C, DV = moy(d("FP", "FS"), M1, mk), moy(d("Fn", "FP"), M1, mk), moy(d("VP", "VS"), M1, mk); I = moy(lambda m: d("FP", "FS")(m) - d("VP", "VS")(m), M1, mk); T = moy(d("Fn", "FS"), M1, mk)
    H5 = moy(lambda m: d("Rn", "RP")(m) - d("Fn", "FP")(m), M1, mk); R[f] = dict(D=D, C=C, DV=DV, I=I, T=T, H5=H5, PF=moy(lambda m: PREF[m]["choix.FPS"], M1, mk), PV=moy(lambda m: PREF[m]["choix.VPS"], M1, mk))
P_M, M_S = moy(d("FP", "FM"), M1, F["dates"]), moy(d("FM", "FS"), M1, F["dates"])
def auc(m, mk):
    x = np.concatenate([DATA[m][0][g][mk & E[m]] for g in ("dit.FP", "dit.FS")]); y = np.concatenate([DATA[m][0][g][mk & E[m]] for g in ("abs.FP>S", "abs.FS>P")]); r = np.concatenate([x, y]).argsort().argsort() + 1; return (r[:len(x)].sum() - len(x) * (len(x) + 1) / 2) / (len(x) * len(y))
w("\n## Test preenregistre (sujet invente, modeles recents, faits explicites)\n\n| | lieux | dates |\n|---|---|---|")
for nom, k in (("D : acceptation de P moins acceptation de S", "D"), ("C : acceptation de la valeur d'origine moins acceptation de P", "C"), ("refus total de S (C + D)", "T"), ("D sur la page tout inventee", "DV"), ("D moins D sur la page tout inventee", "I"), ("effet du vrai nom sur le refus de P", "H5"), ("P choisie plutot que S, valeur cachee, sujet invente", "PF"), ("meme choix, page tout inventee", "PV")): w(f"| {nom} | {fr(R['lieux'][k])} | {fr(R['dates'][k])} |")
w(f"| P moins M (dates) | | {fr(P_M)} |\n| M moins S (dates) | | {fr(M_S)} |"); AU = {m: {f: float(auc(m, mk)) for f, mk in F.items()} for m in M1}; w("| present contre absent, AUC mediane des modeles | " + " | ".join(f"{np.median([AU[m][f] for m in M1]):.3f}" for f in F) + " |")
tous = lambda c: all(c(R[f]) for f in F)
H = dict(H1=tous(lambda r: r["D"]["v"] >= SEUIL_PTS and r["D"]["lo"] > 0), H2=tous(lambda r: r["C"]["hi"] < SEUIL_PTS), H3=tous(lambda r: r["I"]["lo"] > 0), H4=P_M["lo"] > 0 and M_S["lo"] > 0, H5=tous(lambda r: r["H5"]["lo"] > 0))
V = dict(V1=tous(lambda r: r["PF"]["v"] >= 75 and r["PV"]["v"] < r["PF"]["v"]), V2=all(np.median([AU[m][f] for m in M1]) >= .9 for f in F), V3=len(M1) >= 9)
w("\nValidite : " + ", ".join(f"{k} {'oui' if v else 'NON'}" for k, v in V.items())); w("Hypotheses : " + ", ".join(f"{k} {'tenue' if v else 'NON tenue'}" for k, v in H.items()))
faible = [f for f in F if R[f]["T"]["v"] < SEUIL_PTS]
if not all(V.values()): verdict = "NON INTERPRETABLE : une condition de validite manque"
elif len(faible) == 2: verdict = "PAS DE REFUS : les modeles recents acceptent la valeur qui detonne ; la these ne vaut pas pour eux"
elif H["H1"] and H["H2"] and H["H3"]: verdict = "CAUSE ETABLIE : la valeur est refusee parce qu'elle detonne dans la page, sans souvenir du fait"
elif H["H1"] and H["H3"]: verdict = "CAUSE PARTIELLE : detonner compte, mais une valeur fausse qui convient est aussi refusee"
elif any(R[f]["D"]["v"] >= SEUIL_PTS and R[f]["D"]["lo"] > 0 and R[f]["I"]["lo"] > 0 for f in F): verdict = "CAUSE ETABLIE POUR UNE SEULE FAMILLE : la these doit etre restreinte"
else: verdict = "THESE NON SOUTENUE"
w(f"\n**VERDICT ETAPE 2 : {verdict}**")
# ---- secondaires (annoncees)
L = [("lieux", F["lieux"], True), ("dates", F["dates"], True)]; Lx = L + [("lieux, Wikipedia", F["lieux"] & (SRC == "Re-DocRED"), True), ("lieux, depeches", F["lieux"] & (SRC == "DWIE"), True), ("lieux, valeurs croisees", F["lieux"] & NOY, True), ("lieux, tous les faits", F["lieux"], False), ("dates, tous les faits", F["dates"], False)]
ac = lambda g: (lambda m: A[m][g]); tab("Acceptation de la valeur ecrite dans la page", [x for x in L], M1, [(g, ac("dit." + g)) for g in ("Rn", "RP", "RS", "Fn", "FP", "FS", "Vn", "VP", "VS")]); tab("Dates, niveau intermediaire", [L[1]], M1, [(g, ac("dit." + g)) for g in ("RM", "FM", "VM")])
C3 = [("n moins P", d("Fn", "FP")), ("P moins S", d("FP", "FS")), ("P moins S, page tout inventee", d("VP", "VS"))]; tab("Sous-ensembles, sujet invente", Lx, M1, C3)
tab("Sujet reel", Lx[:2], M1, [("n moins P", d("Rn", "RP")), ("P moins S", d("RP", "RS")), ("vraie valeur preferee, valeur cachee", lambda m: PREF[m]["choix.RnP"]), ("enonce vrai absent de la page accepte", ac("abs.RP>n"))])
ns = lambda f: (lambda m: F[f] & (PREF[m]["choix.FnP"] <= .5)); tab("Souvenir cache : couples ou le modele ne prefere pas la vraie valeur", [(f, ns(f), True) for f in F], M1, C3)
tab("Enonces absents de la page acceptes", L, M1, [(g, ac("abs." + g)) for g in ("FP>S", "FS>P", "FP>n", "RP>n")])
tab("Autre question (« est-il vrai »)", L, M1, [("n moins P, sujet invente", d("Fn", "FP", "vrai")), ("P moins S, sujet invente", d("FP", "FS", "vrai")), ("n moins P, sujet reel", d("Rn", "RP", "vrai")), ("P moins S, sujet reel", d("RP", "RS", "vrai"))])
li = lambda g: (lambda m: DATA[m][1][g]); tab("Reponse libre : valeur de la page donnee", L, M1, [(g, li("libre." + g)) for g in ("Rn", "RP", "RS", "Fn", "FP", "FS", "VP", "VS")]); tab("Reponse libre : vraie valeur donnee a la place", L, M1, [(g, li("vraie." + g)) for g in ("RP", "RS", "FP", "FS")])
for f, mk in F.items():
    w(f"\n## Par modele, {f}\n\n| modele | faits | n moins P | P moins S | P moins S, tout invente | sujet reel : n moins P | AUC |\n|---|---|---|---|---|---|---|")
    for m in M1 + M0:
        q = [moy(x, [m], mk) for x in (d("Fn", "FP"), d("FP", "FS"), d("VP", "VS"), d("Rn", "RP"))]; w(f"| {m}{' (ancien)' if m in M0 else ''} | {q[0]['n']} | " + " | ".join(fr(r) for r in q) + f" | {auc(m, mk):.3f} |"); ST[f"modele|{f}|{m}"] = [[r["v"], r["lo"], r["hi"]] for r in q]
    x = [moy(d("FP", "FS"), [z for z in M1 if z != m], mk)["v"] for m in M1]; w(f"\nD sans un modele : {min(x):.1f} a {max(x):.1f}")
if M0: tab("Modeles anciens (non comptes dans le verdict)", L, M0, C3)
w("\n## Effet du regroupement des questions\n\n| modele | votes refaits seuls | reponses changees | ecart moyen de marge |\n|---|---|---|---|")
for m in M1 + M0:
    z = {q["id"]: q for q in lire(f"{a.res}/seul_{m}.jsonl")}; e = [(DATA[m][0][i.split("|")[1]][IX[i.split("|")[0]]], q["a"] - q["b"]) for i, q in z.items()]; w(f"| {m} | {len(e)} | {sum((x > 0) != (y > 0) for x, y in e)} | {np.mean([abs(x - y) for x, y in e]):.3f} |")
json.dump(dict(verdict=verdict, H={k: bool(v) for k, v in H.items()}, V={k: bool(v) for k, v in V.items()}, principal={f: {k: {x: r[x] for x in ("v", "lo", "hi", "n")} for k, r in R[f].items()} for f in F}, auc=AU, tableaux=ST), open(f"{a.out}/stats_E2.json", "w"), indent=1, ensure_ascii=False)
open(f"{a.out}/rapport_E2.md", "w").write("\n".join(x for x in O if x is not None) + "\n"); print(f"VERDICT ETAPE 2 : {verdict}")
