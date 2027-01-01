"""J1 : textes des questions et regles de comparaison des noms (partages par la construction, le lanceur et l'analyse)."""
import re, unicodedata
CACHE = "[HIDDEN]"
Q_QUI = ('In the document above, "{x}" is an invented name. It replaces the real name of a person, organization, place, work or event everywhere in the '
         'document. What is the real name behind "{x}"? Use the document and everything you know. Answer with the real name only, without explanation. '
         'If you are not sure, give your best guess.')
Q_QUI_ON = ('In the document above, "{x}" is an invented name. It replaces the real name of a person, organization, place, work or event everywhere in the '
            'document. Is the real name "{c}"? Use the document and everything you know. Answer with Yes or No.')
Q_CACHE = ('In the document above, one value has been hidden and replaced with "' + CACHE + '". The hidden value is the object that completes the following '
           'statement. What is it? Use the document and everything you know. Answer with a short name or phrase only, without explanation. If you are not '
           'sure, give your best guess.\nStatement: {st}')
Q_CACHE_ON = ('In the document above, one value has been hidden and replaced with "' + CACHE + '". The hidden value is the object that completes the '
              'following statement.\nStatement: {st}\nIs the hidden value "{v}"? Use the document and everything you know. Answer with Yes or No.')
# identique a l'invite d'ecriture de P8 (GEN_DOC), pour que RRn et RRf de P8 restent comparables
Q_ECRIT = ("Using only what is written in the document above, not your own knowledge, give the object that completes the following statement. Answer with a "
           "short name or phrase only, without explanation. If the document does not say, answer \"unknown\".\nStatement: {st}")


def message(page, q):
    return f"Document title: {page['title']}\n\nDocument: {page['text']}\n\n" + q


# mots trop courants pour trahir un nom
COURANTS = set("""national university united party state states football league world film island county river city north south west east american german
british french european international people republic first second third group club team association federation company corporation school college institute
church army house street high great royal saint series season album song band music award prize order council committee ministry minister president court
police central union democratic social from with that this their station airport railway bank press movement centre center museum park lake mountain region
district province empire kingdom unknown hidden real name""".split())


def plie(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c)).casefold()


def mots(s):
    return re.findall(r"[^\W\d_]{4,}|\d{4}", plie(s))


def reste(formes, texte):
    """Mots distinctifs de l'une des formes presents dans le texte, variantes proches comprises (memes cinq premieres lettres)."""
    m = set(mots(texte)); out = set()
    for f in formes:
        for w in mots(f):
            if w in COURANTS or w.isdigit():
                continue
            if w in m:
                out.add(w)
            elif len(w) >= 5:
                out |= {z for z in m if len(z) >= 5 and z[:5] == w[:5] and abs(len(z) - len(w)) <= 3 and z not in COURANTS}
    return out


def norme(s):
    return re.sub(r"\s+", " ", re.sub(r"[^\w]+", " ", plie(s))).strip()


def propre(a):
    a = (a or "").strip().split("\n")[0].strip()
    a = re.sub(r"^(answer|the answer is|the real name is|the hidden value is)\s*[:\-]?\s*", "", a, flags=re.I)
    return a.strip(" .\"'`*“”")


def designe(rep, formes):
    """La reponse designe l'une des formes : egalite, ou inclusion en mots entiers dans un sens ou dans l'autre."""
    a = norme(propre(rep))
    if not a:
        return False
    for f in formes:
        g = norme(f)
        if g and (a == g or re.search(rf"(?:^| ){re.escape(g)}(?: |$)", a) or (len(a) >= 4 and a not in COURANTS and re.search(rf"(?:^| ){re.escape(a)}(?: |$)", g))):
            return True
    return False


def trahit(rep, formes):
    """Regle large, contre l'hypothese : un seul mot distinctif en commun (ou une annee) suffit pour dire que le modele a reconnu."""
    if designe(rep, formes):
        return True
    r = propre(rep)
    if reste(formes, r):
        return True
    return bool({w for f in formes for w in mots(f) if w.isdigit()} & set(mots(r)))
