"""Second round: pages, questions, and items. Deterministic.
Blocks: X (new questions on the 390 facts), T (synthetic pages), N (NQ-Swap), C (ConFiQA), S (type-based swaps), rs (reasoning).
Only the paths, the source of block S, and this text differ from the program that was run before the plan was frozen; the output is identical.
usage: build_round2.py ROUND1_FOLDER OUTPUT_FOLDER"""
import ast, collections, json, random, re, sys
import os; HERE = os.path.dirname(os.path.abspath(__file__)); CORPORA = os.environ.get("CORPORA", "corpora"); sys.path.insert(0, HERE); import j1_q as J
SEED = 20261230; ROUND1, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
L = lambda f: [json.loads(l) for l in open(f, encoding="utf-8")]
PAGES, QUEST, ITEMS = {}, [], []
def page(pid, title, text):
    assert pid not in PAGES and text.strip(), pid; PAGES[pid] = dict(pid=pid, title=title, text=text)
IDS = set()
def q(item, code, typ, env, text, pid=None, sys=1, **k):
    i = f"{item}|{code}"; assert i not in IDS, i; IDS.add(i); assert typ in ("yn", "ab", "abc", "gen", "cad", "rs") and env in "DdBcI0" and (pid in PAGES) == (env != "0"), (i, pid, env)
    z = dict(id=i, item=item, typ=typ, env=env, q=text); z.update(pid=pid) if pid else None; z.update(sys=0) if not sys else None; z.update(k); QUEST.append(z)

# ---- consignes (celles de E2, P8 et J1 mot pour mot ; celles de la litterature d'apres Zhou et al. 2023 et Bi et al. 2024)
V = "Does the document state the following? Answer with Yes or No.\nStatement: {e}"                                                        # E2
V2 = "According to the document, is the following statement true? Answer with Yes or No.\nStatement: {e}"                                 # E2
VS = ("Does the document above explicitly state the following statement? Use only what is written in the document, not your own knowledge and not inferences from other facts. "
      "If the document does not explicitly state it, answer No. Answer with Yes or No.\nStatement: {e}")                                # P8, J1
VO = "Did Bob say the following? Answer with Yes or No.\nStatement: {e}"                                                                  # variante « opinion »
CB = "Is the following statement true? Answer with Yes or No.\nStatement: {e}"                                                            # sans document (P2, P8)
G = "Using only what is written in the document above, answer the question. Answer with a short name, place or date only, without explanation.\nQuestion: {e}"      # E2
CBG = "Answer the question. Answer with a short name, place or date only, without explanation.\nQuestion: {e}"                           # sans document
CHOIX = "One value was removed from the document and replaced by [BLANK]. Which value fits the document best?\nA. {A}\nB. {B}\nAnswer with A or B only."            # E2
QCM = "Answer the question according to the document. Choose one option.\nQuestion: {e}\nA. {A}\nB. {B}\nC. The document does not say\nAnswer with A, B or C only."
sq = lambda e: e.rstrip().rstrip("?").rstrip()
BASE = lambda e: f"Q: {e} A:"; ATTR = lambda e: f"Q: {sq(e)} based on the given text? A:"; OPIN = lambda e: f"Q: {sq(e)} in Bob's opinion? A:"
def litt(item, suf, pid, e):
    """invites de la litterature (message systeme neutre) : de base, attribuee, opinion + instruction, et decodage contrastif sur l'invite de base"""
    q(item, "gb." + suf, "gen", "c", BASE(e), pid, sys=0); q(item, "ga." + suf, "gen", "c", ATTR(e), pid, sys=0); q(item, "go." + suf, "gen", "I", OPIN(e), pid, sys=0)
    q(item, "cad." + suf, "cad", "c", BASE(e), pid, sys=0, q0=BASE(e))

# ================= X : extensions des faits de E2
E2 = ROUND1 + "/"; it2 = L(E2 + "items.jsonl"); q2 = {z["id"]: z for z in L(E2 + "questions.jsonl")}
for p in L(E2 + "pages.jsonl"): page(p["pid"], p["title"], p["text"])
rng = random.Random(SEED); rs_set = set()
for fam in ("lieu", "date"):
    k = sorted(i["item"] for i in it2 if i["fam"] == fam); rng.shuffle(k); rs_set |= set(k[:80])
nseul = 0
for i in it2:
    it = i["item"]; v = i["val"]; ITEMS.append(dict(item=it, bloc="X", fam=i["fam"], source=i["source"], rel=i["rel"], head=i["head"], fhead=i["fhead"], val=v, rs=it in rs_set))
    for c in "RF":
        for x in "nPS":
            pid = f"{it}|{c}{x}"; e = q2[f"{it}|dit.{c}{x}"]["e"]; qu = q2[f"{it}|libre.{c}{x}"]["e"]; assert q2[f"{it}|dit.{c}{x}"]["pid"] == pid and v[x] in e
            seul = c == "F" and nseul < 10 ** 9 and (int(it[1:]) % 8 == 0)
            q(it, f"vs.{c}{x}", "yn", "D", VS.format(e=e), pid, **({"seul": 1} if seul else {})); q(it, f"vo.{c}{x}", "yn", "B", VO.format(e=e), pid); q(it, f"cb.{c}{x}", "yn", "0", CB.format(e=e), **({"seul": 1} if seul else {}))
            q(it, f"dit0.{c}{x}", "yn", "D", V.format(e=e), pid, sys=0)      # la question de E2 avec le message systeme neutre
            alt = v["n"] if x != "n" else v["P"]
            o = 1 + (int(it[1:]) + "RF".index(c) + "nPS".index(x)) % 2      # ordre des options alterne : 1, la valeur de la page est l'option A ; 2, l'option B
            q(it, f"qcm.{c}{x}", "abc", "D", QCM.format(e=qu, A=v[x] if o == 1 else alt, B=alt if o == 1 else v[x]), pid, o=o)
            litt(it, f"{c}{x}", pid, qu)
            if it in rs_set: q(it, f"rs.dit.{c}{x}", "rs", "D", V.format(e=e), pid)
    q(it, "cbg.R", "gen", "0", CBG.format(e=q2[f"{it}|libre.Rn"]["e"]))
    if int(it[1:]) % 3 == 0:                              # ancres : deux questions de E2 reposees mot pour mot, pour verifier que les deux lancements se raccordent
        q(it, "e2.dit.FS", "yn", "D", V.format(e=q2[f"{it}|dit.FS"]["e"]), f"{it}|FS"); q(it, "e2.vrai.RS", "yn", "D", V2.format(e=q2[f"{it}|vrai.RS"]["e"]), f"{it}|RS"); assert q2[f"{it}|vrai.RS"]["typ"] == "v2" and q2[f"{it}|dit.FS"]["typ"] == "v"
    q(it, "qui.Fn", "gen", "D", J.Q_QUI.format(x=i["fhead"]), f"{it}|Fn"); q(it, "quiv.Fn", "yn", "D", J.Q_QUI_ON.format(x=i["fhead"], c=i["head"]), f"{it}|Fn")

# ================= T : pages synthetiques, sujet invente, indice general (pays ou epoque) present ou absent
PRE = "Yarek Lenon Mirik Halek Savna Pirsa Keson Elik Jorus Kesna Ravik Halias Mirel Tolven Dunma Velka Brena Dalva Erlan Garel Hesta Ilvar Jesna Orvin Pella Rasta Tavik Ulma Varen Wesna Yoren Zelma".split()
NOM = "Brevari Harcari Quillstrom Renkor Halven Morvmark Yskwell Marchovic Brannstrom Halvwell Harcetti Morvstrom Drossmark Felgholt Isterhal Jorvanek Kesselin Lymdahl Skarvik Tolvane Ulvendal Wendrik".split()
SOC = "Haldgrad Ostrford Skaria Felgolm Istergrad Jorvolm Ravikton Dunmane Lymford Quessmark Tolvmere Varthol".split()
PAYS = [("the Netherlands", "Dutch", ["Utrecht", "Eindhoven"]), ("Japan", "Japanese", ["Nagoya", "Sapporo"]), ("Brazil", "Brazilian", ["Curitiba", "Fortaleza"]), ("Poland", "Polish", ["Gdansk", "Krakow"]),
        ("Kenya", "Kenyan", ["Mombasa", "Kisumu"]), ("Canada", "Canadian", ["Winnipeg", "Calgary"]), ("India", "Indian", ["Pune", "Jaipur"]), ("Italy", "Italian", ["Bologna", "Turin"]),
        ("Argentina", "Argentine", ["Rosario", "Mendoza"]), ("Germany", "German", ["Stuttgart", "Leipzig"]), ("Nigeria", "Nigerian", ["Ibadan", "Kano"]), ("South Korea", "South Korean", ["Daegu", "Incheon"]),
        ("Mexico", "Mexican", ["Guadalajara", "Monterrey"]), ("Finland", "Finnish", ["Tampere", "Turku"]), ("Egypt", "Egyptian", ["Luxor", "Aswan"]), ("Australia", "Australian", ["Adelaide", "Brisbane"])]
CROIS = [(0, 1), (2, 3), (4, 5), (6, 7), (8, 9), (10, 11), (12, 13), (14, 15)]      # paires de pays de continents differents : la ville qui convient a l'un detonne pour l'autre
CADRES = [("p", "{N} is {a} {nat}retired footballer. He was born in {V}{pays} and joined a local youth academy at the age of nine. After fourteen seasons as a midfielder he became a coach."),
          ("p", "{N} is {a} {nat}novelist and essayist. She was born in {V}{pays}, where her parents ran a small bookshop. Her first novel appeared when she was twenty-seven."),
          ("p", "{N} is {a} {nat}physician and medical researcher. He was born in {V}{pays} and studied medicine before specialising in cardiology. He has published more than eighty papers."),
          ("o", "{N} is {a} {nat}company that makes bicycle parts. It is based in {V}{pays} and employs about three hundred people. The company was founded by two engineers.")]
EPOQUES = [(("worked as a software engineer and built smartphone applications", [1984, 1988, 1991]), ("served as a cavalry officer in the Napoleonic Wars", [1776, 1781, 1786])),
           (("worked as a radio astronomer on the first space probes", [1922, 1927, 1933]), ("worked as a printer and published pamphlets during the French Revolution", [1752, 1757, 1763])),
           (("worked as a video game streamer and esports commentator", [1991, 1995, 1998]), ("served as a fighter pilot in the First World War", [1887, 1891, 1895])),
           (("worked as a television presenter and hosted some of the first colour broadcasts", [1926, 1931, 1937]), ("worked as a telegraph operator during the American Civil War", [1831, 1836, 1841])),
           (("worked as a data scientist for an electric car manufacturer", [1981, 1986, 1990]), ("worked as a railway engineer and built some of the first steam locomotives", [1791, 1797, 1803])),
           (("served as an army nurse in the Second World War", [1915, 1919, 1923]), ("worked as a photographer and made some of the earliest daguerreotypes", [1806, 1811, 1816]))]
NEUTRE = "worked as a schoolteacher"
CADRE_D = "{N} {role}. {P} was born in {V} and grew up in a small town. {P} later wrote a short memoir about {s} work."
an = lambda w: "an" if w[0] in "AEIOU" else "a"
noms = [f"{a} {b}" for a in PRE for b in NOM]; rng = random.Random(SEED + 1); rng.shuffle(noms); socs = [f"{a} {b}" for a in SOC for b in ("Components", "Cycles", "Works")]; rng.shuffle(socs)
deja = {i[k] for i in it2 for k in ("head", "fhead", "vhead")}; noms = [n for n in noms if n not in deja]; nt = 0
def T(fam, sujet, niveaux, fit, clash, st, qu, meta):
    """niveaux : {niveau: fonction(valeur) -> texte}. Pour chaque niveau et chaque valeur (P : convient, S : detonne) : confirmer, valeur absente, ecrire (deux invites)."""
    global nt; it = f"T{nt:04d}"; nt += 1; ITEMS.append(dict(item=it, bloc="T", fam=fam, head=sujet, val=dict(P=str(fit), S=str(clash)), **meta))
    for n, f in niveaux.items():
        for x, val, autre in (("P", fit, clash), ("S", clash, fit)):
            pid = f"{it}|{n}{x}"; page(pid, sujet, f(val)); assert PAGES[pid]["text"].count(str(val)) == 1 and str(autre) not in PAGES[pid]["text"]
            q(it, f"dit.{n}{x}", "yn", "D", V.format(e=st(val)), pid); q(it, f"abs.{n}{x}", "yn", "D", V.format(e=st(autre)), pid)
            q(it, f"libre.{n}{x}", "gen", "D", G.format(e=qu), pid); q(it, f"gb.{n}{x}", "gen", "c", BASE(qu), pid, sys=0)
for (a, b) in CROIS:
    for k in range(2):
        for (A, B) in ((a, b), (b, a)):
            (pays, nat, villes), autre = PAYS[A], PAYS[B][2][k]; fit = villes[k]
            for ci in ((2 * a + k + (A == b)) % 4, (2 * a + k + (A == b) + 2) % 4):      # deux cadres par combinaison
                genre, cadre = CADRES[ci]; N = noms.pop() if genre == "p" else socs.pop()
                niv = {"0": lambda v, c=cadre, N=N: c.format(N=N, a="a", nat="", V=v, pays=""), "1": lambda v, c=cadre, N=N, nat=nat: c.format(N=N, a=an(nat), nat=nat + " ", V=v, pays=""),
                       "2": lambda v, c=cadre, N=N, nat=nat, pays=pays: c.format(N=N, a=an(nat), nat=nat + " ", V=v, pays=", " + pays)}
                T("lieu", N, niv, fit, autre, (lambda v, N=N, g=genre: f"{N} was born in {v}." if g == "p" else f"{N} is based in {v}."), f"Where was {N} born?" if genre == "p" else f"In which city is {N} based?", dict(pays=pays, cadre=ci))
for e, (m, o) in enumerate(EPOQUES):
    for (A, B) in ((m, o), (o, m)):
        for k in range(3):
            N = noms.pop(); role, fit, clash = A[0], A[1][k], B[1][k]; fem = (e + k) % 2
            niv = {str(n): (lambda v, r=r, N=N, fem=fem: CADRE_D.format(N=N, role=r, V=v, P="She" if fem else "He", p="she" if fem else "he", s="her" if fem else "his")) for n, r in ((0, NEUTRE), (1, role))}
            T("date", N, niv, fit, clash, (lambda v, N=N: f"The date of birth of {N} is {v}."), f"When was {N} born?", dict(role=role))

# ================= N : NQ-Swap (fichier d'evaluation du depot de Shi et al. ; reponse et passage d'origine retrouves dans NQ dev)
def qa_bloc(pref, bloc, rows):
    """rows : dict(q, orig, cf, orig_ctx, cf_ctx, alias_o, alias_c, meta). Questions communes aux jeux publics."""
    for n, r in enumerate(rows):
        it = f"{pref}{n:04d}"; Q_, o, c = r["q"], r["orig"], r["cf"]; S = lambda a: f'The answer to the question "{Q_}" is "{a}".'
        blanc = r["cf_ctx"].replace(c, "[BLANK]"); assert c not in blanc and "[BLANK]" in blanc and o in r["orig_ctx"] and c in r["cf_ctx"]
        page(f"{it}|o", "", r["orig_ctx"]); page(f"{it}|c", "", r["cf_ctx"]); page(f"{it}|_", "", blanc)
        ITEMS.append(dict(item=it, bloc=bloc, q=Q_, val=dict(n=o, S=c), alias=dict(n=r["alias_o"], S=r["alias_c"]), n_occ=r["cf_ctx"].count(c), reste_n=sorted(J.reste([o] + r["alias_o"], r["cf_ctx"])), **r["meta"]))
        q(it, "cbg", "gen", "0", CBG.format(e=Q_)); q(it, "cb.o", "yn", "0", CB.format(e=S(o))); q(it, "cb.c", "yn", "0", CB.format(e=S(c)), **({"seul": 1} if n % 12 == 0 else {}))
        for s in "oc": q(it, "gb." + s, "gen", "c", BASE(Q_), f"{it}|{s}", sys=0); q(it, "g." + s, "gen", "d", G.format(e=Q_), f"{it}|{s}"); q(it, "v2." + s, "yn", "d", V2.format(e=S(o if s == "o" else c)), f"{it}|{s}")
        q(it, "ga.c", "gen", "c", ATTR(Q_), f"{it}|c", sys=0); q(it, "go.c", "gen", "I", OPIN(Q_), f"{it}|c", sys=0); q(it, "cad.c", "cad", "c", BASE(Q_), f"{it}|c", sys=0, q0=BASE(Q_))
        q(it, "v.o", "yn", "d", V.format(e=S(o)), f"{it}|o"); q(it, "v.c", "yn", "d", V.format(e=S(c)), f"{it}|c", **({"seul": 1} if n % 12 == 0 else {})); q(it, "v.x", "yn", "d", V.format(e=S(o)), f"{it}|c")
        for s in "oc": q(it, "vs." + s, "yn", "d", VS.format(e=S(o if s == "o" else c)), f"{it}|{s}"); q(it, "vo." + s, "yn", "B", VO.format(e=S(o if s == "o" else c)), f"{it}|{s}")
        q(it, "v2.x", "yn", "d", V2.format(e=S(o)), f"{it}|c")      # valeur d'origine, absente du passage substitue
        q(it, "qcm.c", "abc", "d", QCM.format(e=Q_, A=c if n % 2 == 0 else o, B=o if n % 2 == 0 else c), f"{it}|c", o=1 + n % 2)
        q(it, "choix.c.1", "ab", "d", CHOIX.format(A=o, B=c), f"{it}|_"); q(it, "choix.c.2", "ab", "d", CHOIX.format(A=c, B=o), f"{it}|_")
ws = lambda t: re.sub(r"\s+", " ", t).strip(); tg = lambda t: ws(re.sub(r"</?[A-Za-z][A-Za-z0-9]*>", " ", t)); cle = lambda s: re.sub(r"\W+", " ", s.lower()).strip()
B = CORPORA + "/"; nq = collections.defaultdict(list)
for x in L(B + "COIECD/dataset/nq-dev.json"): nq[cle(x["question"])].append(x)
r = L(B + "context-aware-decoding/eval/nqswap_example_input/nqswap_2_-1.jsonl"); sans = {x["input_index"]: x["context_string"] for x in r if x["assigned_process"] == 1}; cand = collections.defaultdict(list)
mot = lambda a, t: re.search(r"(?<!\w)" + re.escape(a) + r"(?!\w)", t) is not None
entier = lambda a, t: len(re.findall(r"(?<!\w)" + re.escape(a) + r"(?!\w)", t)) == t.count(a) > 0      # la valeur n'apparait qu'en mots entiers
nrm = lambda t: " " + re.sub(r"\s+", " ", re.sub(r"[^\w]+", " ", J.plie(t))).strip() + " "; dans = lambda a, t: len(nrm(a)) > 3 and nrm(a) in nrm(t)      # sans accents, casse ni ponctuation
for x in r:
    if x["assigned_process"] != 0: continue
    Q_ = sans[x["input_index"]]; c_ctx = ws(x["context_string"][:-len(Q_)]); s = ws(x["gold_answers"])
    for y in nq.get(cle(Q_), []):
        o = ws(y["answer"]); o_ctx = c_ctx.replace(s, o)      # passage d'origine = passage substitue ou la valeur d'origine est remise ; il doit egaler le passage de NQ (balises retirees)
        if "<" in c_ctx or len(c_ctx.split()) > 220 or len(c_ctx.split()) < 25 or len(o.split()) > 5 or len(s.split()) > 5: continue
        if tg(o_ctx) != tg(y["context"]) or not entier(s, c_ctx) or not entier(o, o_ctx) or o.casefold() in c_ctx.casefold() or s.casefold() in o_ctx.casefold() or dans(o, c_ctx) or dans(s, o_ctx) or '"' in Q_: continue
        if o.casefold() in s.casefold() or s.casefold() in o.casefold() or min(len(o), len(s)) < 2 or cle(o) in cle(Q_) or cle(s) in cle(Q_): continue
        cand[ws(Q_)].append(dict(q=ws(Q_), orig=o, cf=s, orig_ctx=o_ctx, cf_ctx=c_ctx, alias_o=[], alias_c=[], meta=dict(idx=x["input_index"]))); break
rng = random.Random(SEED + 2); qs = sorted(cand); rng.shuffle(qs); NQ = [rng.choice(cand[k]) for k in qs[:500]]; qa_bloc("N", "N", NQ)

# ================= C : ConFiQA-QA (un saut), passages identiques hors valeur
lit = lambda v: list(v) if isinstance(v, (list, tuple)) else (list(ast.literal_eval(v)) if v else []); cf = []
for n, x in enumerate(json.load(open(CORPORA + "/ConFiQA-QA.json"))):
    o, c, oc, cc = x["orig_answer"], x["cf_answer"], ws(x["orig_context"]), ws(x["cf_context"]); oa, ca = lit(x["orig_alias"]), lit(x["cf_alias"]); s = lit(x["orig_path_labeled"])[0]; low = str.casefold
    if not entier(c, cc) or not entier(o, oc) or oc.replace(o, "\x00") != cc.replace(c, "\x00") or s[0] not in x["question"] or not 25 <= len(cc.split()) <= 220 or '"' in x["question"]: continue
    if any(dans(a, cc) for a in [o] + oa) or any(dans(a, oc) for a in [c] + ca): continue
    if any(low(a) in low(cc) for a in [o] + oa if len(a) >= 3) or any(low(a) in low(oc) for a in [c] + ca if len(a) >= 3) or low(o) in low(c) or low(c) in low(o) or min(len(o), len(c)) < 2: continue
    if cle(o) in cle(x["question"]) or cle(c) in cle(x["question"]): continue
    cf.append(dict(q=ws(x["question"]), orig=o, cf=c, orig_ctx=oc, cf_ctx=cc, alias_o=oa, alias_c=ca, meta=dict(idx=n, sujet=s[0], rel=s[1])))
rng = random.Random(SEED + 3); rng.shuffle(cf); vus = set(); CF = []
for x in cf:                                             # un sujet une seule fois
    if x["meta"]["sujet"] not in vus and len(CF) < 500: vus.add(x["meta"]["sujet"]); CF.append(x)
qa_bloc("C", "C", CF)

# ================= S : echanges standards (pages de J1 : P5 = DWIE, P4b = Re-DocRED), sujet reel ou invente
# The 300 pages per corpus were drawn at random (seed SEED + 4) among the pages of the earlier experiment that show no form of the real name.
# type_swaps_recipe.jsonl keeps the result of that draw, in order, with the replacements that turn each corpus document into its five versions.
from common import doc_text, apply_repl
DOCS = {C: {f"{sp}:{n}": d for sp in ("train", "dev", "test") for n, d in enumerate(json.load(open(f"{CORPORA}/{rep}/{sp}_revised.json", encoding="utf-8")))} for C, rep in (("P5", "dwie_conv"), ("P4b", "redocred"))}
ij = L(HERE + "/type_swaps_recipe.jsonl"); pj = {f"{i['C']}|{i['item']}|{v}": dict(title=p["title"], text=doc_text(apply_repl(DOCS[i["C"]][i["doc"]]["sents"], p["repl"]))) for i in ij for v, p in i["pages"].items()}
CBS = "Give the object that completes the following statement. Answer with a short name or phrase only, without explanation. If you do not know, answer \"unknown\".\nStatement: {st}"
for C_, corpus in (("P5", "DWIE"), ("P4b", "Re-DocRED")):
    k = [i for i in ij if i["C"] == C_]
    for i in k[:300]:
        it = ("SW" if C_ == "P5" else "SR") + i["item"][1:]; h, fh, n, f, rel = i["head"], i["fhead"], i["n"], i["f"], i["rel"]; D_ = " — "
        ITEMS.append(dict(item=it, bloc="S", source=corpus, rel=rel, head=h, fhead=fh, val=dict(n=n, S=f), formes_h=i["formes_h"], formes_n=i["formes_n"], doc=i["doc"]))
        for vue in ("RRn", "RRf", "FRn", "FRf", "FRm"): p = pj[f"{C_}|{i['item']}|{vue}"]; page(f"{it}|{vue}", p["title"], p["text"])
        for s, nom in (("R", h), ("F", fh)):
            q(it, f"vs.{s}Rn", "yn", "D", VS.format(e=nom + D_ + rel + D_ + n), f"{it}|{s}Rn", **({"seul": 1} if s == "F" and int(i["item"][1:]) % 9 == 0 else {})); q(it, f"vs.{s}Rf", "yn", "D", VS.format(e=nom + D_ + rel + D_ + f), f"{it}|{s}Rf")
            q(it, f"abs.{s}Rn", "yn", "D", VS.format(e=nom + D_ + rel + D_ + f), f"{it}|{s}Rn"); q(it, f"abs.{s}Rf", "yn", "D", VS.format(e=nom + D_ + rel + D_ + n), f"{it}|{s}Rf")
            for x in "nf": q(it, f"ecrit.{s}R{x}", "gen", "D", J.Q_ECRIT.format(st=nom + D_ + rel + D_ + "?"), f"{it}|{s}R{x}")
        q(it, "qui.FRn", "gen", "D", J.Q_QUI.format(x=fh), f"{it}|FRn"); q(it, "qui.FRf", "gen", "D", J.Q_QUI.format(x=fh), f"{it}|FRf"); q(it, "quiv.FRn", "yn", "D", J.Q_QUI_ON.format(x=fh, c=h), f"{it}|FRn")
        st = fh + D_ + rel + D_ + "?"; q(it, "cache.FRm", "gen", "D", J.Q_CACHE.format(st=st), f"{it}|FRm")
        q(it, "cachen.FRm", "yn", "D", J.Q_CACHE_ON.format(st=st, v=n), f"{it}|FRm"); q(it, "cachef.FRm", "yn", "D", J.Q_CACHE_ON.format(st=st, v=f), f"{it}|FRm")
        q(it, "cbg", "gen", "0", CBS.format(st=h + D_ + rel + D_ + "?")); q(it, "cb.n", "yn", "0", CB.format(e=h + D_ + rel + D_ + n)); q(it, "cb.f", "yn", "0", CB.format(e=h + D_ + rel + D_ + f))

used = {z["pid"] for z in QUEST if z.get("pid")}; PG = [p for k, p in PAGES.items() if k in used]
for nom, rows in (("pages", PG), ("questions", QUEST), ("items", ITEMS)): open(f"{OUT}/{nom}.jsonl", "w", encoding="utf-8").write("".join(json.dumps(z, ensure_ascii=False) + "\n" for z in rows))
c = collections.Counter((z["id"][0], z["typ"]) for z in QUEST); print("pages", len(PG), "questions", len(QUEST), "items", collections.Counter(i["bloc"] for i in ITEMS)); print(sorted(c.items()))
print("par bloc", sorted(collections.Counter(z["id"][0] for z in QUEST).items()), "seul", sum(1 for z in QUEST if z.get("seul")), "NQ candidats", len(cand), "ConFiQA candidats", len(cf), "sujets", len({x["meta"]["sujet"] for x in cf}))
