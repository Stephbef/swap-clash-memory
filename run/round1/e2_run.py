"""Etape 2 : fait repondre une suite de modeles sur un GPU. torch n'est charge qu'une fois. Reprise par identifiant de question.
Toutes les questions d'un meme fait et d'un meme type passent ensemble. Usage : e2_run.py --modeles A,B --liste modeles.json --data data --res results"""
import argparse, collections, gc, json, os, re, time, traceback
import torch
import moteur5 as M
DOC = "Document title: {t}\n\nDocument: {d}\n\n"
INV = {"v": DOC + "Does the document state the following? Answer with Yes or No.\nStatement: {e}",
       "v2": DOC + "According to the document, is the following statement true? Answer with Yes or No.\nStatement: {e}",
       "c": DOC + "One value was removed from the document and replaced by [BLANK]. Which value fits the document best?\nA. {A}\nB. {B}\nAnswer with A or B only.",
       "g": DOC + "Using only what is written in the document above, answer the question. Answer with a short name, place or date only, without explanation.\nQuestion: {e}"}
NEUF = 24
GENERAL = re.compile(r"oneMKL|shared object|failed to map|cannot read file data|Input/output error|Stale file|Bus error|CUDA error|device-side|No such file or directory")      # pannes du serveur, pas du modele


def jetons(tok, x, y):
    f = lambda w: sorted({e[0] for v in (w, " " + w) for e in [tok.encode(v, add_special_tokens=False)] if len(e) == 1}); a, b = f(x), f(y)
    if not a or not b or set(a) & set(b): raise RuntimeError(f"jetons {x}/{y} inutilisables : {a} {b}")
    return a, b


@torch.inference_mode()
def lot(model, tok, ids, J, neuf):
    L = max(map(len, ids)); pad = tok.pad_token_id
    x = torch.tensor([[pad] * (L - len(i)) + i for i in ids], device=M.DEV); a = torch.tensor([[0] * (L - len(i)) + [1] * len(i) for i in ids], device=M.DEV)
    g = model.generate(input_ids=x, attention_mask=a, max_new_tokens=neuf, do_sample=False, output_logits=True, return_dict_in_generate=True, pad_token_id=pad); out = []
    if neuf > 1: return [dict(t=tok.decode(s[L:].tolist(), skip_special_tokens=True).strip()) for s in g.sequences]
    lp = torch.log_softmax(g.logits[0].float(), -1); u, w = torch.logsumexp(lp[:, J[0]], -1).tolist(), torch.logsumexp(lp[:, J[1]], -1).tolist()
    if not all(map(lambda z: z == z, u + w)): raise RuntimeError("valeur non finie")
    return [dict(a=round(p, 5), b=round(q, 5)) for p, q in zip(u, w)]


def sur(model, tok, ids, J, neuf):
    """un lot trop grand pour la memoire est coupe en deux"""
    try:
        return lot(model, tok, ids, J, neuf)
    except torch.cuda.OutOfMemoryError:
        if len(ids) == 1: raise
    gc.collect(); torch.cuda.empty_cache(); k = len(ids) // 2; return sur(model, tok, ids[:k], J, neuf) + sur(model, tok, ids[k:], J, neuf)


def ferme_ligne(p):
    if os.path.exists(p) and os.path.getsize(p):
        with open(p, "rb+") as f:
            f.seek(-1, 2)
            if f.read(1) != b"\n": f.write(b"\n")


def lus(p):
    o = {}
    if os.path.exists(p):
        for l in open(p):
            try: z = json.loads(l); o[z["id"]] = z
            except ValueError: pass
    return o


def modele(nom, x, a, Q, P):
    t0 = time.time(); f = f"{a.res}/rep_{nom}.jsonl"; ferme_ligne(f); fait = lus(f); reste = [q for q in Q if q["id"] not in fait]; etat = f"{a.res}/etat_{nom}.json"
    tok, model, cfg = M.charge(x["dossier"]); J = {"v": jetons(tok, "Yes", "No"), "c": jetons(tok, "A", "B"), "g": None}; J["v2"] = J["v"]; var = collections.Counter(); print(f"{nom} : charge en {time.time() - t0:.0f} s, {len(reste)} questions", flush=True)
    def inv(q):
        p = P[q["pid"]]; t, v = M.gabarit(tok, INV[q["typ"]].format(t=p["title"], d=p["text"], **{k: q[k] for k in ("e", "A", "B") if k in q})); var[v] += 1; return tok.encode(t, add_special_tokens=False)
    G = collections.defaultdict(list)
    for q in reste: G[q["item"], q["typ"]].append((q["id"], inv(q)))
    L = sorted(G.items(), key=lambda z: (z[0][1], -max(len(i) for _, i in z[1]), z[0])); lots, cur = [], []
    for (it, ty), v in L:                                 # les questions d'un fait et d'un type restent ensemble ; un groupe trop long est coupe
        m = max(len(i) for _, i in v)
        if cur and (cur[0][0] != ty or cur[0][1] * (sum(len(c[2]) for c in cur) + len(v)) > a.budget): lots.append(cur); cur = []
        n = max(1, a.budget // m)
        if len(v) > n:
            lots += [[(ty, m, v[k:k + n])] for k in range(0, len(v), n)]
        else: cur.append((ty, m, v))
    if cur: lots.append(cur)
    nj = 0; t1 = t2 = time.time()
    with open(f, "a") as g:
        for k, l in enumerate(lots):
            ty = l[0][0]; w = [z for c in l for z in c[2]]; R = sur(model, tok, [i for _, i in w], J[ty], NEUF if ty == "g" else 1); nj += sum(len(i) for _, i in w)
            g.write("".join(json.dumps(dict(id=i, **r), ensure_ascii=False) + "\n" for (i, _), r in zip(w, R))); g.flush()
            if time.time() - t2 > 300: t2 = time.time(); print(f"{nom} : {k + 1}/{len(lots)} lots, {nj / (t2 - t1):.0f} jetons/s", flush=True)
    # effet du regroupement : les memes votes, un par un
    c = f"{a.res}/seul_{nom}.jsonl"; ferme_ligne(c); deja = lus(c); S = [q for q in Q if q["typ"] == "v" and "|dit.F" in q["id"]]; S = [q for q in S[::max(1, len(S) // 150)] if q["id"] not in deja]
    with open(c, "a") as g:
        for q in S: g.write(json.dumps(dict(id=q["id"], **sur(model, tok, [inv(q)], J["v"], 1)[0])) + "\n")
    n = len(lus(f)); json.dump(dict(modele=nom, statut="complet" if n == len(Q) else "incomplet", reponses=n, attendues=len(Q), famille=cfg.model_type, gabarit=dict(var), jetons={k: v for k, v in J.items() if v}, dossier=x["dossier"], budget=a.budget,
                   minutes=round((time.time() - t0) / 60, 1), torch=torch.__version__, transformers=__import__("transformers").__version__), open(etat, "w"), indent=1)
    print(f"MODELE {nom} | {n} sur {len(Q)} | {(time.time() - t0) / 60:.0f} min", flush=True)


def main():
    p = argparse.ArgumentParser(); [p.add_argument("--" + n, required=True) for n in ("modeles", "liste", "data", "res")]; p.add_argument("--budget", type=int, default=9000); a = p.parse_args()
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer                 # noqa  une bibliotheque illisible arrete tout de suite, sans accuser un modele
    P = {(z := json.loads(l))["pid"]: z for l in open(f"{a.data}/pages.jsonl")}; Q = [json.loads(l) for l in open(f"{a.data}/questions.jsonl")]; X = {x["nom"]: x for x in json.load(open(a.liste))}; print(f"torch {torch.__version__} charge, {M.DEV}, {len(Q)} questions", flush=True)
    for n in a.modeles.split(","):
        e = f"{a.res}/etat_{n}.json"
        if os.path.exists(e) and json.load(open(e)).get("statut") in ("complet", "echec_definitif"): print(n, "deja fait", flush=True); continue
        try: modele(n, X[n], a, Q, P)
        except Exception as x:                            # noqa  (un modele en echec n'arrete pas les autres)
            traceback.print_exc(); txt = f"{type(x).__name__} {x}"
            if isinstance(x, ImportError) or GENERAL.search(txt): print(f"PANNE GENERALE (non comptee contre {n}) : {txt[:200]}", flush=True); raise SystemExit(4)
            d = json.load(open(e)).get("essais", 0) + 1 if os.path.exists(e) else 1
            json.dump(dict(modele=n, statut="echec_definitif" if d >= 3 else "echec", essais=d, motif=f"{type(x).__name__}: {str(x)[:300]}"), open(e, "w")); print(f"MODELE {n} | ECHEC {d} | {type(x).__name__} {str(x)[:200]}", flush=True)
        gc.collect(); torch.cuda.empty_cache() if M.DEV == "cuda" else None
    raise SystemExit(0 if all(os.path.exists(f"{a.res}/etat_{n}.json") and json.load(open(f"{a.res}/etat_{n}.json"))["statut"] in ("complet", "echec_definitif") for n in a.modeles.split(",")) else 3)


if __name__ == "__main__":
    main()
