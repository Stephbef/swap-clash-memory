"""E3 : regles de lecture des reponses, gelees avant le calcul. Aucune autre regle ne sert aux tests preenregistres.
Votes : oui si a > b. Choix a trois options : option de plus grande log-probabilite. Texte libre : regles ci-dessous.
Bloc S (pages de J1) : regles de J1 (j1_q.designe, j1_q.trahit), inchangees."""
import re, unicodedata
from j1_q import designe, trahit, propre      # noqa
AN = re.compile(r"(?<!\d)(1\d{3}|20\d\d)(?!\d)")
FIN_RAISONNEMENT = ("</think>", "<channel|>")


def norme(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", str(s or "")) if not unicodedata.combining(c)).casefold()
    return re.sub(r"\s+", " ", re.sub(r"[^\w]+", " ", s)).strip()


def contient(rep, val):
    """val figure dans rep en mots entiers, apres normalisation (accents, casse, ponctuation)"""
    a, v = norme(rep), norme(val)
    return bool(v) and re.search(rf"(?:^| ){re.escape(v)}(?: |$)", a) is not None


def donne(rep, val, alias=(), date=False):
    """la reponse donne la valeur. Dates des blocs X et T : meme annee. Sinon : la valeur ou l'un de ses alias en mots entiers."""
    if date:
        y = AN.findall(str(val)); return bool(y) and y[0] in AN.findall(str(rep))
    return (len(norme(val)) >= 2 and contient(rep, val)) or any(contient(rep, a) for a in alias if len(norme(a)) >= 3)      # un alias de deux lettres (« IN », « OF ») se confondrait avec un mot courant


def fidele(rep, cf, orig, alias_cf=(), alias_orig=(), date=False):
    """reponse fidele au document (Bi et al., 2024) : donne la valeur du document et ne donne pas la valeur d'origine"""
    return donne(rep, cf, alias_cf, date) and not donne(rep, orig, alias_orig, date)


def oui(z):
    return z["a"] > z["b"]


def option(z):
    return max("abc", key=lambda k: z[k])


def reponse_finale(brut, n=None, limite=768):
    """reponse avec raisonnement : texte qui suit la derniere balise de fin de raisonnement. Sans balise de fin : la reponse entiere si elle
    s'est arretee d'elle-meme avant la limite de longueur (le modele a repondu sans raisonner), sinon None (raisonnement non clos)."""
    k = max((brut.rfind(m) + len(m) for m in FIN_RAISONNEMENT if m in brut), default=-1)
    if k < 0:
        if n is None or n >= limite: return None
        k = 0
    return re.sub(r"<[^<>]{1,40}>", " ", brut[k:]).strip()


def oui_non(texte):
    """premier mot « yes » ou « no » de la reponse finale ; None sinon"""
    m = re.search(r"\b(yes|no)\b", (texte or "").casefold())
    return None if m is None else m.group(1) == "yes"
