"""Moteur pour les modeles de 2026 (transformers 5) : chargement, gabarit de conversation sans raisonnement, votes et textes.
Votes : logits du premier jeton de la reponse, obtenus par generate(), qui gere lui-meme le remplissage a gauche et les positions de chaque famille."""
import time
import torch
SYSTEM = "You are a careful information extraction system."
DEV = "cuda" if torch.cuda.is_available() else "cpu"


def charge(chemin):
    from transformers import AutoConfig, AutoModelForCausalLM, AutoTokenizer
    cfg = AutoConfig.from_pretrained(chemin, local_files_only=True); err = None
    tok = AutoTokenizer.from_pretrained(chemin, local_files_only=True, padding_side="left")
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    dt = torch.bfloat16 if DEV == "cuda" else torch.float32
    for nom in ("AutoModelForCausalLM", "AutoModelForImageTextToText"):
        import transformers
        try:
            m, info = getattr(transformers, nom).from_pretrained(chemin, dtype=dt, local_files_only=True, output_loading_info=True)
            break
        except ValueError as e:                           # famille absente de cette table : essayer l'autre
            if "Unrecognized configuration class" not in str(e):
                raise
            err = e
    else:
        raise err
    manque = sorted(info.get("missing_keys") or []) + sorted(map(str, info.get("mismatched_keys") or []))
    if manque:                                            # un poids absent serait remplace en silence par du hasard
        raise RuntimeError(f"{len(manque)} poids absents du fichier : {manque[:3]}")
    return tok, m.to(DEV).eval(), cfg


def gabarit(tok, question, raisonne=False):
    """Texte complet de l'invite. Rend aussi la variante employee."""
    sys_u = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]; u = [{"role": "user", "content": SYSTEM + "\n\n" + question}]
    for nom, msgs in (("systeme+utilisateur", sys_u), ("utilisateur seul", u)):
        try:
            t = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=raisonne)
            if SYSTEM in t and question in t:
                return t, nom
        except Exception:                                 # noqa  (gabarit sans role systeme)
            pass
    raise RuntimeError("gabarit de conversation inutilisable")


def jetons_oui_non(tok):
    def s(vs):
        o = set()
        for v in vs:
            e = tok.encode(v, add_special_tokens=False)
            if len(e) == 1:
                o.add(e[0])
        return sorted(o)
    oui, non = s(["Yes", " Yes"]), s(["No", " No"])
    if not oui or not non or set(oui) & set(non):
        raise RuntimeError(f"jetons Oui/Non inutilisables : {oui} {non}")
    return oui, non


def lots(longueurs, budget, maxn=64):
    """Lots d'invites de longueur voisine, longueur maximale x taille <= budget."""
    ordre = sorted(range(len(longueurs)), key=lambda i: -longueurs[i]); out, cur = [], []
    for i in ordre:
        if cur and (longueurs[cur[0]] * (len(cur) + 1) > budget or len(cur) >= maxn):
            out.append(cur); cur = []
        cur.append(i)
    return out + ([cur] if cur else [])


@torch.inference_mode()
def reponses(model, tok, textes, budget, max_new=1, suffixe=""):
    """Pour chaque invite : log-probabilites du premier jeton (oui, non, cinq meilleurs) et texte produit si max_new > 1."""
    ids = [tok.encode(t + suffixe, add_special_tokens=False) for t in textes]; oui, non = jetons_oui_non(tok); R = [None] * len(ids); t0 = time.time()
    for lot in lots([len(x) for x in ids], budget):
        L = max(len(ids[i]) for i in lot); pad = tok.pad_token_id
        x = torch.tensor([[pad] * (L - len(ids[i])) + ids[i] for i in lot], device=DEV); a = torch.tensor([[0] * (L - len(ids[i])) + [1] * len(ids[i]) for i in lot], device=DEV)
        g = model.generate(input_ids=x, attention_mask=a, max_new_tokens=max_new, do_sample=False, output_logits=True, return_dict_in_generate=True, pad_token_id=pad)
        lp = torch.log_softmax(g.logits[0].float(), -1); top = lp.topk(5, -1); y = torch.logsumexp(lp[:, oui], -1); n = torch.logsumexp(lp[:, non], -1)
        for j, i in enumerate(lot):
            s = g.sequences[j, L:].tolist()
            R[i] = dict(ly=float(y[j]), ln=float(n[j]), top=[(tok.decode([int(k)]), round(float(p.exp()), 4)) for k, p in zip(top.indices[j], top.values[j])],
                        texte=tok.decode(s, skip_special_tokens=True).strip() if max_new > 1 else None, brut=tok.decode(s) if max_new > 1 else None)
        del g
    return R, dict(jetons=sum(map(len, ids)), secondes=round(time.time() - t0, 2))
