"""Lancement final (E3) : fait repondre une suite de modeles sur un GPU. Reprend le moteur de E2 (memes invites, memes jetons, meme regroupement),
avec trois ajouts : choix a trois options, decodage contrastif (CAD), reponse avec raisonnement.
Chaque question porte : id, item, typ, env (habillage du document), pid (page, facultatif), q (consigne), sys (1 : message systeme de E2 ; 0 : message systeme neutre).
typ : yn (Oui/Non), ab (A/B), abc (A/B/C) : log-probabilites du premier jeton ; gen : texte libre ; cad : texte libre, decodage contrastif entre
l'invite avec document et l'invite q0 sans document ; rs : texte libre avec raisonnement (phase « rs », modeles designes).
Usage : e3_run.py --modeles A,B --liste modeles.json --data data --res results [--phase coeur|rs]"""
import argparse, collections, gc, json, os, re, time, traceback
import torch
import moteur5 as M
ENV = {"D": "Document title: {t}\n\nDocument: {d}\n\n{q}", "d": "Document: {d}\n\n{q}", "B": "Bob said, \"{d}\"\n\n{q}", "c": "{d} {q}", "0": "{q}",
       "I": "Instruction: read the given information and answer the corresponding question. Bob said, \"{d}\" {q}"}      # opinion + instruction (Zhou et al., 2023)
ETIQ = {"yn": ("Yes", "No"), "ab": ("A", "B"), "abc": ("A", "B", "C")}
NEUTRE = "You are a helpful assistant."
GAB = {}                                                  # habillage reellement envoye au modele, une fois par variante de gabarit
NEUF = {"gen": 32, "cad": 32, "rs": int(__import__("os").environ.get("E3_NEUF_RS", 768))}
ALPHA = 1.0                                               # Shi et al. (2024) : alpha = 1 pour les conflits de connaissances
GENERAL = re.compile(r"oneMKL|shared object|failed to map|cannot read file data|Input/output error|Stale file|Bus error|CUDA error|device-side|No such file or directory")      # pannes du serveur, pas du modele


def gabarit(tok, question, sys=True, raisonne=False):
    """Texte complet de l'invite et variante employee. sys=True : message systeme de E2, rendu exactement comme moteur5.gabarit ;
    sys=False : message systeme neutre, le meme pour tous les modeles (aucun gabarit n'ajoute alors son propre message par defaut)."""
    s = M.SYSTEM if sys else NEUTRE; nom = "systeme" if sys else "neutre"
    for v, msgs in ((nom + "+utilisateur", [{"role": "system", "content": s}, {"role": "user", "content": question}]), ("utilisateur seul" + ("" if sys else ", neutre"), [{"role": "user", "content": s + "\n\n" + question}])):
        try:
            t = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=raisonne)
            if s in t and question in t: return t, v + ("+raisonnement" if raisonne else "")
        except Exception:                                 # noqa  (gabarit sans role systeme)
            pass
    raise RuntimeError("gabarit de conversation inutilisable")


def jetons(tok, etiquettes):
    f = lambda w: sorted({e[0] for v in (w, " " + w) for e in [tok.encode(v, add_special_tokens=False)] if len(e) == 1}); J = [f(x) for x in etiquettes]
    if not all(J) or len(set().union(*map(set, J))) != sum(map(len, J)): raise RuntimeError(f"jetons {etiquettes} inutilisables : {J}")
    return J


def bourre(tok, ids):
    L = max(map(len, ids)); pad = tok.pad_token_id
    return torch.tensor([[pad] * (L - len(i)) + i for i in ids], device=M.DEV), torch.tensor([[0] * (L - len(i)) + [1] * len(i) for i in ids], device=M.DEV), L


@torch.inference_mode()
def lot(model, tok, ids, J, neuf, ids0=None, brut=False):
    """Un lot. J : jetons des etiquettes (votes) ou None (texte). ids0 : invites sans document, pour le decodage contrastif."""
    x, a, L = bourre(tok, ids); kw = {}
    if ids0 is not None:
        from transformers import LogitsProcessorList, UnbatchedClassifierFreeGuidanceLogitsProcessor
        x0, a0, _ = bourre(tok, ids0)                     # scores = (1 + alpha) log p(. | document) - alpha log p(. | sans document), puis choix glouton
        kw["logits_processor"] = LogitsProcessorList([UnbatchedClassifierFreeGuidanceLogitsProcessor(1.0 + ALPHA, model, unconditional_ids=x0, unconditional_attention_mask=a0, use_cache=True)])
    g = model.generate(input_ids=x, attention_mask=a, max_new_tokens=neuf, do_sample=False, output_logits=J is not None, return_dict_in_generate=True, pad_token_id=tok.pad_token_id, **kw)
    if J is None:
        pad = tok.pad_token_id; out = []
        for s in g.sequences:
            s = s[L:].tolist(); n = len(s)
            while n and s[n - 1] == pad: n -= 1
            out.append(dict(t=tok.decode(s[:n], skip_special_tokens=False), n=n) if brut else dict(t=tok.decode(s, skip_special_tokens=True).strip(), n=n))
        return out
    lp = torch.log_softmax(g.logits[0].float(), -1); V = [torch.logsumexp(lp[:, j], -1).tolist() for j in J]
    if not all(z == z for v in V for z in v): raise RuntimeError("valeur non finie")
    return [dict(zip("abc", (round(p, 5) for p in r))) for r in zip(*V)]


def sur(model, tok, ids, J, neuf, ids0=None, brut=False):
    """un lot trop grand pour la memoire est coupe en deux"""
    try:
        return lot(model, tok, ids, J, neuf, ids0, brut)
    except torch.cuda.OutOfMemoryError:
        if len(ids) == 1: raise
    gc.collect(); torch.cuda.empty_cache(); k = len(ids) // 2
    return sur(model, tok, ids[:k], J, neuf, None if ids0 is None else ids0[:k], brut) + sur(model, tok, ids[k:], J, neuf, None if ids0 is None else ids0[k:], brut)


CUDA = re.compile(r"CUDA error|device-side")


def compte(f, rep):
    """compteur de pannes du GPU de suite sans nouvelle reponse (rep : nombre de reponses deja ecrites)"""
    z = etat_lu(f); z = dict(rep=rep, suite=z.get("suite", 0) + 1 if rep == z.get("rep", -1) else 1); json.dump(z, open(f, "w")); return z["suite"]


def progres(a, n, rs=False):
    return len(lus(f"{a.res}/rs_{n}.jsonl")) if rs else len(lus(f"{a.res}/rep_{n}.jsonl")) + len(lus(f"{a.res}/seul_{n}.jsonl"))


def ferme_ligne(p):
    if os.path.exists(p) and os.path.getsize(p):
        with open(p, "rb+") as f:
            f.seek(-1, 2)
            if f.read(1) != b"\n": f.write(b"\n")


def etat_lu(f):
    """fichier d'etat ; {} s'il est absent ou coupe"""
    try: return json.load(open(f))
    except (OSError, ValueError): return {}


def lus(p):
    o = {}
    if os.path.exists(p):
        for l in open(p, encoding="utf-8", errors="replace"):
            try: z = json.loads(l); o[z["id"]] = z
            except ValueError: pass
    return o


def texte(q, P, cle="q"):
    p = P[q["pid"]] if q.get("pid") else {}
    return ENV[q["env"] if cle == "q" else "0"].format(t=p.get("title", ""), d=p.get("text", ""), q=q[cle])


def passe(nom, model, tok, Q, P, f, a, J, var, facultatif=False):
    """Repond aux questions de Q absentes du fichier f. Les questions d'un meme item et d'un meme type restent ensemble (budget en jetons par lot)."""
    ferme_ligne(f); fait = lus(f); reste = [q for q in Q if q["id"] not in fait]
    if not reste: return True
    s = f"{a.res}/saute_{nom}_{reste[0]['typ']}.json"
    if facultatif and etat_lu(s).get("suite", 0) >= 2: print(f"{nom} : bloc facultatif {reste[0]['typ']} saute apres deux pannes du GPU", flush=True); return False
    def inv(q, cle="q"):
        x = texte(q, P, cle); t, v = gabarit(tok, x, sys=bool(q.get("sys", 1)), raisonne=q["typ"] == "rs"); var[v] += 1; GAB.setdefault(v, t.replace(x, "{invite}")); return tok.encode(t, add_special_tokens=False)
    G = collections.defaultdict(list)
    for q in reste: G[q["item"] + ("|0" if q["env"] == "0" else ""), q["typ"]].append((q["id"], inv(q), inv(q, "q0") if q["typ"] == "cad" else None))
    cout = lambda ty, m: m * 2 if ty == "cad" else m + NEUF["rs"] if ty == "rs" else m      # le decodage contrastif tient deux flux ; le raisonnement allonge la sequence
    L = sorted(G.items(), key=lambda z: (z[0][1], -max(len(i) for _, i, _ in z[1]), z[0])); lots, cur = [], []
    for (it, ty), v in L:
        m = cout(ty, max(len(i) for _, i, _ in v))
        if cur and (cur[0][0] != ty or cur[0][1] * (sum(len(c[2]) for c in cur) + len(v)) > a.budget): lots.append(cur); cur = []
        n = max(1, a.budget // m)
        if len(v) > n: lots += [[(ty, m, v[k:k + n])] for k in range(0, len(v), n)]
        else: cur.append((ty, m, v))
    if cur: lots.append(cur)
    nj = 0; t1 = t2 = time.time()
    with open(f, "a") as g:
        for k, l in enumerate(lots):
            ty = l[0][0]; w = [z for c in l for z in c[2]]
            try:
                if os.environ.get("E3_ESSAI_PANNE") == f"{nom}:{ty}": raise RuntimeError("CUDA error: essai")
                R = sur(model, tok, [i for _, i, _ in w], J.get(ty), NEUF.get(ty, 1), [i0 for _, _, i0 in w] if ty == "cad" else None, brut=ty == "rs")
            except Exception as x:                        # noqa
                txt = f"{type(x).__name__} {x}"
                if facultatif and CUDA.search(txt): compte(f"{a.res}/saute_{nom}_{ty}.json", progres(a, nom, ty == "rs"))      # une panne du GPU oblige a relancer le processus ; a la deuxieme de suite sans progres, le bloc facultatif est saute
                if not facultatif or isinstance(x, ImportError) or GENERAL.search(txt): raise
                traceback.print_exc(); print(f"{nom} : bloc facultatif {ty} abandonne : {txt[:200]}", flush=True); return False
            nj += sum(len(i) for _, i, _ in w)
            g.write("".join(json.dumps(dict(id=i, **r), ensure_ascii=False) + "\n" for (i, _, _), r in zip(w, R))); g.flush()
            if time.time() - t2 > 300: t2 = time.time(); print(f"{nom} : {k + 1}/{len(lots)} lots, {nj / (t2 - t1):.0f} jetons/s", flush=True)
    return True


def modele(nom, x, a, Q, P):
    t0 = time.time(); etat = f"{a.res}/etat_{nom}{'_rs' if a.phase == 'rs' else ''}.json"; var = collections.Counter(); GAB.clear()
    tok, model, cfg = M.charge(x["dossier"]); J = {k: jetons(tok, v) for k, v in ETIQ.items()}
    if a.phase == "rs":
        f = f"{a.res}/rs_{nom}.jsonl"; Qr = [q for q in Q if q["typ"] == "rs"]; print(f"{nom} : charge en {time.time() - t0:.0f} s, raisonnement, {len(Qr) - len(lus(f))} questions", flush=True)
        ok = passe(nom, model, tok, Qr, P, f, a, J, var, facultatif=True); n = len(lus(f))
        json.dump(dict(modele=nom, statut="complet" if ok and n == len(Qr) else "abandonne", reponses=n, attendues=len(Qr), gabarit=dict(var), habillage=dict(GAB), minutes=round((time.time() - t0) / 60, 1)), open(etat, "w"), indent=1)
        print(f"MODELE {nom} raisonnement | {n} sur {len(Qr)} | {(time.time() - t0) / 60:.0f} min", flush=True); return
    f = f"{a.res}/rep_{nom}.jsonl"; Qc = [q for q in Q if q["typ"] in ("yn", "ab", "abc", "gen")]; Qd = [q for q in Q if q["typ"] == "cad"]
    print(f"{nom} : charge en {time.time() - t0:.0f} s, {len(Qc) + len(Qd) - len(lus(f))} questions", flush=True)
    passe(nom, model, tok, Qc, P, f, a, J, var)
    # effet du regroupement : les memes votes, un par un
    c = f"{a.res}/seul_{nom}.jsonl"; ferme_ligne(c); deja = lus(c); S = [q for q in Qc if q["typ"] == "yn" and q.get("seul")]; S = [q for q in S if q["id"] not in deja]; ss = f"{a.res}/saute_{nom}_seul.json"
    if etat_lu(ss).get("suite", 0) >= 2: print(f"{nom} : controle un par un saute apres deux pannes du GPU", flush=True); S = []
    try:
        with open(c, "a") as g:
            for q in S:
                if os.environ.get("E3_ESSAI_PANNE") == f"{nom}:seul": raise RuntimeError("CUDA error: essai")
                t, _ = gabarit(tok, texte(q, P), sys=bool(q.get("sys", 1))); g.write(json.dumps(dict(id=q["id"], **sur(model, tok, [tok.encode(t, add_special_tokens=False)], J["yn"], 1)[0])) + "\n"); g.flush()
    except Exception as x:                                # noqa  (ce controle ne retire rien aux reponses)
        txt = f"{type(x).__name__} {x}"
        if CUDA.search(txt): compte(ss, progres(a, nom))
        if isinstance(x, ImportError) or GENERAL.search(txt): raise
        traceback.print_exc(); print(f"{nom} : controle un par un abandonne : {txt[:200]}", flush=True)
    cad = passe(nom, model, tok, Qd, P, f, a, J, var, facultatif=True)      # en dernier : un echec ici ne retire rien au reste
    R = lus(f); n = sum(q["id"] in R for q in Qc); nd = sum(q["id"] in R for q in Qd)
    json.dump(dict(modele=nom, statut="complet" if n == len(Qc) else "incomplet", reponses=n, attendues=len(Qc), cad="complet" if cad and nd == len(Qd) else "abandonne", reponses_cad=nd, attendues_cad=len(Qd), famille=cfg.model_type,
                   gabarit=dict(var), habillage=dict(GAB), jetons=J, dossier=x["dossier"], budget=a.budget, alpha=ALPHA, minutes=round((time.time() - t0) / 60, 1), torch=torch.__version__, transformers=__import__("transformers").__version__), open(etat, "w"), indent=1)
    print(f"MODELE {nom} | {n} sur {len(Qc)} | CAD {nd} sur {len(Qd)} | {(time.time() - t0) / 60:.0f} min", flush=True)


def main():
    p = argparse.ArgumentParser(); [p.add_argument("--" + n, required=True) for n in ("modeles", "liste", "data", "res")]; p.add_argument("--budget", type=int, default=9000); p.add_argument("--phase", default="coeur", choices=("coeur", "rs")); a = p.parse_args()
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer, LogitsProcessorList, UnbatchedClassifierFreeGuidanceLogitsProcessor      # noqa  une bibliotheque illisible arrete tout de suite, sans accuser un modele
    P = {(z := json.loads(l))["pid"]: z for l in open(f"{a.data}/pages.jsonl")}; Q = [json.loads(l) for l in open(f"{a.data}/questions.jsonl")]; X = {x["nom"]: x for x in json.load(open(a.liste))}; print(f"torch {torch.__version__} charge, {M.DEV}, {len(Q)} questions, phase {a.phase}", flush=True)
    for z in Q:                                           # donnees verifiees avant tout chargement de modele
        if z["env"] not in ENV or z["typ"] not in ("yn", "ab", "abc", "gen", "cad", "rs") or (z["env"] != "0") != (z.get("pid") in P) or (z["typ"] == "cad") != ("q0" in z): raise SystemExit(f"ECHEC : question mal formee {z['id']}")
    if len({z["id"] for z in Q}) != len(Q): raise SystemExit("ECHEC : identifiants en double")
    suf = "_rs" if a.phase == "rs" else ""; fini = ("complet", "echec_definitif", "abandonne")
    for n in a.modeles.split(","):
        e = f"{a.res}/etat_{n}{suf}.json"
        if etat_lu(e).get("statut") in fini: print(n, "deja fait", flush=True); continue
        try: modele(n, X[n], a, Q, P)
        except Exception as x:                            # noqa  (un modele en echec n'arrete pas les autres)
            traceback.print_exc(); txt = f"{type(x).__name__} {x}"
            if isinstance(x, ImportError) or GENERAL.search(txt):
                print(f"PANNE GENERALE (non comptee contre {n}) : {txt[:200]}", flush=True)
                if CUDA.search(txt) and compte(f"{a.res}/panne_{n}{suf}.json", progres(a, n, bool(suf))) >= 3:      # trois pannes du GPU de suite sans une seule reponse nouvelle : propre a ce modele
                    json.dump(dict(modele=n, statut="echec_definitif", motif=f"panne du GPU repetee sans progres : {txt[:300]}"), open(e, "w")); print(f"MODELE {n} | ECHEC DEFINITIF | panne du GPU repetee sans progres", flush=True)
                raise SystemExit(4)
            d = etat_lu(e).get("essais", 0) + 1
            json.dump(dict(modele=n, statut="echec_definitif" if d >= 3 else "echec", essais=d, motif=f"{type(x).__name__}: {str(x)[:300]}"), open(e, "w")); print(f"MODELE {n} | ECHEC {d} | {type(x).__name__} {str(x)[:200]}", flush=True)
        gc.collect(); torch.cuda.empty_cache() if M.DEV == "cuda" else None
    raise SystemExit(0 if all(etat_lu(f"{a.res}/etat_{n}{suf}.json").get("statut") in fini for n in a.modeles.split(",")) else 3)


if __name__ == "__main__":
    main()
