"""First round: one fact per page, with its original value (n), a false value that fits (P), one that clashes (S), and for dates an intermediate one (M).
Contexts: R real subject, F invented subject, V everything invented and the cues of the page removed.
Places: S of a page is P of another page (crossed in pairs). Dates: P shifts the year by 1 to 3, S by 100 to 160 years.
Only the paths and this text differ from the program that was run before the plan was frozen; the output is identical (see frozen.sha256)."""
import collections, hashlib, json, random, re, sys, unicodedata
import geonamescache, gender_guesser.detector as gg
from unidecode import unidecode
from faker import Faker
from countryinfo import CountryInfo
import os; HERE = os.path.dirname(os.path.abspath(__file__)); CORPORA = os.environ.get("CORPORA", "corpora"); OUT = os.environ.get("OUT", "out/round1"); os.makedirs(OUT, exist_ok=True); sys.path.insert(0, HERE)
from common import fict, MONTHS, M1 as M1_, adjective
from j1_q import reste, COURANTS
FAMILLES = ("lieu", "date"); PLAFOND = {"P577": 90, "P569": 90, "P571": 90, "P570": 90}
SEED = 20261229; st = collections.Counter()
rng = lambda *k: random.Random(int(hashlib.md5("|".join(map(str, (SEED,) + k)).encode()).hexdigest(), 16))
LIEU = {"P19": "{h} was born in {t}.", "P20": "{h} died in {t}.", "P159": "The headquarters of {h} are in {t}.", "P740": "{h} was formed in {t}.",
        "P551": "{h} lived in {t}.", "P276": "{h} is located in {t}.", "P131": "{h} is located in {t}.",
        "based_in2": "{h} is based in {t}.", "in2": "{h} is located in {t}.", "event_in2": "{h} took place in {t}."}
PERS = {"P676": "{t} wrote the lyrics of {h}.", "P50": "{t} is the author of {h}.", "P57": "{t} directed {h}.", "P175": "{h} was performed by {t}.", "P161": "{t} is a member of the cast of {h}.",
        "P26": "{t} is or was the spouse of {h}.", "P170": "{h} was created by {t}.", "P112": "{h} was founded by {t}.", "P162": "{h} was produced by {t}.",
        "P58": "{t} wrote the screenplay of {h}.", "P86": "{t} composed the music of {h}."}
DATE = {"P569": "The date of birth of {h} is {t}.", "P570": "The date of death of {h} is {t}.", "P577": "The publication or release date of {h} is {t}.",
        "P571": "The founding or creation date of {h} is {t}."}
FAM = {**{r: "lieu" for r in LIEU}, **{r: "personne" for r in PERS}, **{r: "date" for r in DATE}}; PHR = {**LIEU, **PERS, **DATE}
PETITES = collections.defaultdict(list)
for v in geonamescache.GeonamesCache(min_city_population=1000).get_cities().values(): PETITES[unidecode(v["name"]).lower()].append(v)
gc = geonamescache.GeonamesCache(min_city_population=15000); PAYS = gc.get_countries(); VILLES = collections.defaultdict(list); NOMV = collections.defaultdict(list)
for v in gc.get_cities().values():
    if re.fullmatch(r"[^\W\d_]+(?:[ '\-][^\W\d_]+){0,2}", v["name"]) and len(v["name"]) >= 4:
        VILLES[v["countrycode"]].append(v); NOMV[unidecode(v["name"]).lower()].append(v)
import math
CUE = {"P19": r"\bborn\b|\bnative\b|\(", "P569": r"\bborn\b|\(|\bbirth", "P20": r"\bdied\b|\bdeath\b|\bkilled\b|assassinat|\(", "P570": r"\bdied\b|\bdeath\b|\bkilled\b|\bexecuted\b|\(",
       "P571": r"\b(?:found|establish|form(?:ed|ation)|creat|open|built|build|launch|incorporat|start|began|begin|constitut|organi[sz]ed|inaugurat|introduc|construct|complet|brought online)\w*",
       "P577": r"\b(?:releas|publish|issu|premier|debut|aired|broadcast)\w*|\b(?:film|album|single|novel|song|book|series|EP|movie|play|cartoon|hit)\b|\(",
       "P159": r"headquarter|\bbased\b|head office", "P740": r"\bformed\b|\bformation\b|\bfrom\b|\bfounded\b", "P551": r"\blived?\b|\bliving\b|resid|\bmoved\b|settled", "P276": r"\bin\b|\bat\b", "P131": r"\bin\b|\bat\b|,|\bof\b"}
OUTILS = set("The Of In And A I II III Jr Sr St De La Le Der El Al For On To At An New Los Las Les Du Van Von Di Da It This LLC Inc Co Ltd".split())
def _km(a, b): return 111.2 * math.hypot(a["latitude"] - b["latitude"], (a["longitude"] - b["longitude"]) * math.cos(math.radians(a["latitude"])))
for _c, _L in VILLES.items():                             # quartiers et banlieues : tout lieu a moins de 20 km d'une ville plus grande du meme pays
    _L.sort(key=lambda v: -v["population"]); _g = []
    for v in _L[:1500]:
        if all(_km(v, w) > 20 for w in _g): _g.append(v)
    VILLES[_c] = _g
AMBIGU = {"Quebec", "New York", "Washington", "Luxembourg", "Mexico", "Victoria", "Tokyo", "Shinagawa", "Oklahoma", "Kansas", "Lugano", "Salzburg", "Geneva", "Utrecht", "Groningen", "Panama", "Singapore", "Surrey", "Enfield", "Orange", "Delhi", "Daphne", "Georgia", "Nevada"}
US = {k: v["name"] for k, v in gc.get_us_states().items()}
ALIAS = {"united states": "US", "u.s.": "US", "us": "US", "usa": "US", "united states of america": "US", "american": "US", "england": "GB", "scotland": "GB", "wales": "GB", "uk": "GB", "british": "GB",
         "english": "GB", "united kingdom": "GB", "northern ireland": "GB", "great britain": "GB", "people 's republic of china": "CN", "china": "CN", "russia": "RU", "soviet union": "RU", "czech republic": "CZ",
         "south korea": "KR", "the netherlands": "NL", "netherlands": "NL"}
DEMO = {}
for c, p in PAYS.items():
    ALIAS[p["name"].lower()] = c
    try:
        d = CountryInfo(c).demonym()
        if d and len(d) > 3: DEMO[d] = c; ALIAS.setdefault(d.lower(), c)
    except Exception: pass
DEMO.update({"English": "GB", "Scottish": "GB", "Welsh": "GB", "Spanish": "ES", "Danish": "DK", "Turkish": "TR", "Swedish": "SE", "Finnish": "FI", "Polish": "PL", "Soviet": "RU", "European": "EU", "Asian": "AS", "African": "AF", "Bavarian": "DE", "Catalan": "ES",
             "Arab": "SA", "Arabic": "SA", "Jewish": "IL", "Hindi": "IN", "Tamil": "IN", "Telugu": "IN", "Malayalam": "IN", "Bengali": "IN", "Latin": "IT", "Greek": "GR", "Mandarin": "CN", "Cantonese": "CN", "Filipino": "PH", "Britain": "GB", "America": "US"})
FAK = {"DE": "de_DE", "AT": "de_AT", "FR": "fr_FR", "IT": "it_IT", "ES": "es_ES", "MX": "es_MX", "AR": "es_AR", "CO": "es_CO", "CL": "es_CL", "PT": "pt_PT", "BR": "pt_BR", "NL": "nl_NL", "DK": "da_DK", "SE": "sv_SE", "NO": "no_NO", "FI": "fi_FI",
       "PL": "pl_PL", "CZ": "cs_CZ", "HU": "hu_HU", "RO": "ro_RO", "HR": "hr_HR", "TR": "tr_TR", "RU": "ru_RU", "UA": "uk_UA", "BG": "bg_BG", "US": "en_US", "GB": "en_GB", "CA": "en_CA", "AU": "en_AU", "IE": "en_IE", "NZ": "en_NZ"}
MAIN = {"JP": ("Kenji Takeshi Hiroshi Shigeru Masaru Koji Makoto Noboru Tatsuya Yasuo", "Yumiko Keiko Haruka Naoko Michiko Akemi Sayuri Tomoko Ayako Emi", "Kuramoto Hasebe Shiozawa Oginuma Terashima Kawabe Morinaga Nakatsuji Isobe Uchiumi"),
        "IN": ("Rajesh Anil Suresh Prakash Dinesh Mohan Ashok Vijay Ramesh Naresh", "Sunita Meena Lakshmi Kavita Anjali Radha Shobha Usha Geeta Rekha", "Deshmukh Kulkarni Venkatesan Chaudhuri Bhargava Ranganathan Pillai Saxena Joshi Hegde"),
        "KR": ("Min-jae Sung-ho Dong-hyun Jin-woo Sang-min Tae-yong", "Ji-hye Eun-ju Mi-sook Soo-jin Hye-rim Yoon-hee", "Baek Noh Seo Yoo Ahn Bae Gwak Moon"),
        "CN": ("Weiming Jianguo Zhiqiang Haoran Yongfeng Guodong", "Xiuying Meiling Lihua Yanping Xiaoyan Fenglan", "Deng Shao Fang Qiu Lu Xie Tang Pan")}
GROUPE = {**dict.fromkeys("US GB CA AU IE NZ".split(), "anglophone"), **dict.fromkeys("ES MX AR CO CL PT BR IT".split(), "roman"), "FR": "francais", **dict.fromkeys("DE AT NL DK SE NO FI".split(), "germanique"),
          **dict.fromkeys("PL CZ HU RO HR RU UA BG".split(), "est"), "TR": "turc", "JP": "asie de l'est", "KR": "asie de l'est", "CN": "asie de l'est", "IN": "inde"}
D = gg.Detector(case_sensitive=False); _f = {}


COURANTS_ANGLO = set("""Smith Johnson Williams Brown Jones Garcia Miller Davis Rodriguez Martinez Hernandez Lopez Gonzalez Wilson Anderson Thomas Taylor Moore Jackson Martin Lee Perez Thompson White
Harris Sanchez Clark Ramirez Lewis Robinson Walker Young Allen King Wright Scott Torres Nguyen Hill Flores Green Adams Nelson Baker Hall Rivera Campbell Mitchell Carter Roberts Phillips Evans Turner Parker Collins
Edwards Stewart Morris Murphy Cook Rogers Morgan Cooper Peterson Reed Bailey Bell Kelly Howard Ward Cox Richardson Wood Watson Brooks Bennett Gray James Hughes Price Myers Long Foster Ross Jordan Hamilton Owen
Graham Sullivan Wallace Woods Cole West Owens Reynolds Fisher Ellis Harrison Gibson Mcdonald Cruz Marshall Ortiz Gomez Murray Freeman Wells Webb Simpson Stevens Tucker Porter Hunter Hicks Crawford Henry Boyd Mason
Kennedy Warren Dixon Ramos Reyes Burns Gordon Shaw Holmes Rice Robertson Hunt Black Daniels Palmer Mills Nichols Grant Knight Ferguson Rose Stone Hawkins Dunn Perkins Hudson Spencer Gardner Stephens Payne Pierce
Berry Matthews Arnold Wagner Willis Ray Watkins Olson Carroll Duncan Snyder Hart Cunningham Bradley Lane Andrews Ruiz Harper Fox Riley Armstrong Carpenter Weaver Greene Lawrence Elliott Chavez Sims Austin Peters
Kelley Franklin Lawson Davies Forbes Gilbert Hodge""".split())
REELS = {"Eric Blair", "Stephen Ryan", "Daniel Mann", "Michael Kemp", "Erik Larson"}


def charge_reels(docs):
    """tous les couples de mots a majuscule des deux corpus : aucun nom invente ne doit y figurer"""
    import glob
    T = [detok(" ".join(" ".join(x) for x in d["sents"])) for d in docs] + [json.load(open(f))["content"] for f in glob.glob(f"{CORPORA}/dwie/*.json")]
    for x in T: REELS.update(re.findall(r"(?=\b([A-Z][\w’'-]+ [A-Z][\w’'-]+))", x))


def nom_personne(pays, genre, r):
    for _ in range(80):
        q = _nom(pays, genre, r)
        if q is None: return None
        if " ".join(q) not in REELS and q[1] not in COURANTS_ANGLO: return q
    return None


def _nom(pays, genre, r):
    if pays in MAIN:
        m, f, s = (x.split() for x in MAIN[pays]); return r.choice(m if genre == "m" else f), r.choice(s)
    fk = _f.setdefault(pays, Faker(FAK[pays])); fk.seed_instance(r.randint(0, 10**9))
    for _ in range(60):
        a = fk.first_name_male() if genre == "m" else fk.first_name_female(); b = getattr(fk, "last_name_male" if genre == "m" else "last_name_female", fk.last_name)()
        if pays in ("RU", "UA", "BG"): a, b = unidecode(a).replace("'", ""), unidecode(b).replace("'", "")
        if re.fullmatch(r"[^\W\d_]{3,}", a) and re.fullmatch(r"[^\W\d_]{4,}", b): return a, b
    return None


def detok(s):
    s = re.sub(r"\s+", " ", s); s = re.sub(r" ([,.;:!?%)\]}])", r"\1", s); s = re.sub(r"([(\[{]) ", r"\1", s); s = re.sub(r" ('s|'re|'ve|'ll|'d|'m|n't|')(?=[\s,.;:)]|$)", r"\1", s)
    s = re.sub(r"\$ (?=\d)", "$", s); s = re.sub(r"(\w) - (\w)", r"\1-\2", s); s = re.sub(r"(\d) ?– ?(\d)", r"\1–\2", s); s = re.sub(r" / ", "/", s)
    s = re.sub(r"&(\w);", r"&\1", s)
    for _ in range(3): s = re.sub(r"\((?:[\s,;:/–-]|or|and)*\)", "", s); s = re.sub(r"\((?:\s*[,;:])+\s*", "(", s); s = re.sub(r",(?:\s*,)+", ",", s); s = re.sub(r"[,;]\s*\)", ")", s)
    s = re.sub(r"\s+", " ", s); s = re.sub(r" ([,.;:])", r"\1", s)
    s = re.sub(r'" ([^"]*?) ?"', r'"\1"', s); s = re.sub(r"\b([A-Z])\. (?=[A-Z]\.)", r"\1.", s); return s.strip()


ARTICLE = lambda x: re.sub(r"\bThe the\b", "The", re.sub(r"\b(the|a|an) The (?=[A-Z])", "The ", re.sub(r"\ban (?=[BCDFGHJ-NP-TV-Z][a-z])", "a ", re.sub(r"\ba (?=[AEIO][a-z])", "an ", x))))


def wsub(f, n, s): return re.sub(rf"(?<![\w]){re.escape(f)}(?![\w])", lambda m: n, s)


class Page:
    def __init__(s, d):
        s.d = d; s.V = d["vertexSet"]; s.sents = d["sents"]; s.t = [collections.Counter(m["type"] for m in v).most_common(1)[0][0] for v in s.V]
        s.noms = [max((m["name"] for m in v), key=len) for v in s.V]; s.formes = [sorted({m["name"] for m in v}, key=lambda z: (-len(z), z)) for v in s.V]

    def rendu(s, rempl):
        """rempl : {indice d'entite: fonction(forme de surface) -> nouvelle forme}"""
        T = [list(x) for x in s.sents]; pris = set(); L = []
        for k, f in rempl.items():
            for m in s.V[k]: L.append((m["sent_id"], *m["pos"], k, m["name"], f))
        for sid, a, b, k, nom, f in sorted(L, key=lambda x: (x[0], x[1] - x[2], x[1], x[3])):
            if any((sid, i) in pris for i in range(a, b)): continue
            pris |= {(sid, i) for i in range(a, b)}; T[sid][a:b] = [f(nom)] + [""] * (b - a - 1)
        G = s.d.get("colle")
        if G:                                             # DWIE : espacement du texte d'origine ; un jeton absorbe par une mention remplacee ne compte pas
            ph = []
            for y, g in zip(T, G):
                z = ""
                for k, w in enumerate(y):
                    if w: z += ("" if not z or g[k] else " ") + w
                ph.append(z)
            x = " ".join(ph); t = s.d["title"]
        else: x = " ".join(" ".join(w for w in y if w) for y in T); t = s.d["title"]
        extra = sorted({(g, f(g)) for k, f in rempl.items() for g in s.formes[k] if len(g) >= 4 and not g.islower() and not g.isdigit()}, key=lambda z: (-len(z[0]), z))
        for g, n in extra: x = wsub(g, n, x)
        for g, n in extra: t = wsub(detok(g), n, wsub(g, n, t))
        if not G: t, x = detok(t), detok(x)
        if rempl: t, x = (re.sub(r"\b(?:the|a|an) The (?=(?:" + "|".join(M1_) + r")\b)", "The ", re.sub(r"\bThe The (?=(?:" + "|".join(M1_) + r")\b)", "The ", z)) for z in (t, x))
        for n in sorted({f(g) for k, f in rempl.items() for g in s.formes[k]}):
            if len(n) >= 4 and n in x: x = re.sub(re.escape(n) + r" \(\s*" + re.escape(n) + r"\s*\)", lambda m: n, x)
        return t, x


def pays_de(P, k):
    """pays de l'entite k d'apres les relations de la page"""
    c = collections.Counter()
    for l in P.d["labels"]:
        if l["h"] == k and l["r"] in ("P17", "P27", "P495"):
            for g in P.formes[l["t"]]:
                if g.lower() in ALIAS: c[ALIAS[g.lower()]] += 1; break
    return c.most_common(1)[0][0] if c else None


def pays_page(P, h):
    c = pays_de(P, h)
    if c: return c
    z = collections.Counter(ALIAS[g.lower()] for k in range(len(P.V)) for g in P.formes[k][:1] if g.lower() in ALIAS)
    return z.most_common(1)[0][0] if z and (len(z) == 1 or z.most_common(2)[0][1] > z.most_common(2)[1][1]) else None


def genre_nom(n):
    g = D.get_gender(n.split()[0]); return "m" if "male" == g or g == "mostly_male" else "f" if "female" in g else None


def genre_page(P, nom):
    x = " " + " ".join(" ".join(y) for y in P.sents).lower() + " "; m = len(re.findall(r" (he|his|him) ", x)); f = len(re.findall(r" (she|her|hers) ", x))
    return genre_nom(nom) or ("m" if m > 2 * f else "f" if f > 2 * m else None)


def f_personne(ancien, nouveau):
    a = ancien.split(); p, n = nouveau
    def f(s):
        w = s.split()
        if len(w) == 1 and len(a) > 1: return n if s == a[-1] else p if s == a[0] else n
        return f"{p} {n}"
    return f


def f_const(new): return lambda s: new


ANNEE = re.compile(r"\b1\d{3}\b|\b20[0-2]\d\b")


def candidats(P, used):
    """faits de la page utilisables : une phrase contient le sujet et la valeur, la valeur a au plus deux mentions, aucun autre fait ne depend d'elle"""
    out = []
    for l in P.d["labels"]:
        r, h, t = l["r"], l["h"], l["t"]
        if r not in FAM or h == t: continue
        fam = FAM[r]; H, T = P.V[h], P.V[t]; ty = P.t[t]
        if ty != {"lieu": "LOC", "personne": "PER", "date": "TIME"}[fam]: continue
        meme = {m["sent_id"] for m in H if len(m["name"]) >= 3} & {m["sent_id"] for m in T}; ev = set(l.get("evidence") or [])
        if not meme or (ev and not ev & meme): st[fam, "ecarte : sujet et valeur dans des phrases separees"] += 1; continue
        if not any(re.search(CUE[r], " ".join(P.sents[k]), 0 if r == "P577" else re.I) for k in meme if r in CUE) and r in CUE: st[fam, "ecarte : la phrase ne dit pas la relation"] += 1; continue
        if len(T) > (4 if fam == "lieu" else 2): st[fam, "ecarte : valeur citee plus de deux fois"] += 1; continue
        if P.t[h] in ("TIME", "NUM") or P.noms[h].lower() in ALIAS or P.noms[h] in DEMO: continue
        memes = [x for x in P.d["labels"] if x["r"] == r and x["h"] == h and x["t"] != t]
        if r == "P131":                                   # les contenants de la valeur (pays, region) ne sont pas d'autres reponses
            sous = {x["t"] for x in P.d["labels"] if x["h"] == t and x["r"] in ("P131", "P17", "P361")}
            if any(x["h"] in {y["t"] for y in memes} and x["t"] == t for x in P.d["labels"] if x["r"] in ("P131", "P361")): continue
            memes = [x for x in memes if x["t"] not in sous and P.noms[x["t"]].lower() not in ALIAS]
        if memes and fam != "personne": st[fam, "ecarte : plusieurs valeurs pour la relation"] += 1; continue
        out.append((fam, r, h, t))
    return sorted(out, key=lambda x: (x[0] != "lieu", x))


REGIONS_OK = set("US DE FR IT ES IN CA AU BR JP MX NL CH AT PL CN SE NO FI PT CZ HU RO TR AR CL CO RU BE".split())


def lieu(P, r, h, t):
    n = P.noms[t]; c = pays_de(P, t) or (max(PETITES[unidecode(n).lower()], key=lambda v: v["population"])["countrycode"] if P.d["id"].startswith("dwie") and PETITES.get(unidecode(n).lower()) else pays_page(P, h)); cand = [v for v in PETITES.get(unidecode(n).lower(), []) if v["countrycode"] == c]
    if not cand or not c: st["lieu", "ecarte : ville ou pays inconnu"] += 1; return None
    tout = " ".join(" ".join(y) for y in P.sents) + " " + P.d["title"]
    if n in AMBIGU or tout.count(n) != len(P.V[t]) or re.search(rf"(?:canton|province|county|district|region|state|prefecture|borough|diocese|university|battle|treaty) of (?:the )?{re.escape(n)}\b|{re.escape(n)} (?:canton|province|county|district|region|prefecture|metropolitan)", tout, re.I):
        st["lieu", "ecarte : nom de region ou nom repris ailleurs"] += 1; return None
    if re.search(rf"\bnear {re.escape(n)}\b", tout) or (r in ("P131", "P276") and n == PAYS[c]["capital"] and P.t[h] != "ORG"): st["lieu", "ecarte : 'pres de' ou monument de capitale"] += 1; return None
    v = max(cand, key=lambda v: v["population"]); parents = {P.noms[l["t"]] for l in P.d["labels"] if l["h"] == t and l["r"] in ("P131", "P361", "P706")}
    parents = {p for p in parents if p.lower() not in ALIAS}; m = re.search(re.escape(n) + r"(?: ,|,) ([A-Z]\w+(?: [A-Z]\w+)?)", tout)
    if m and m[1].lower() not in ALIAS: parents.add(m[1])
    etats = [k for k, x in US.items() if x in parents] if c == "US" else []
    if parents and (c not in REGIONS_OK or any("County" in p for p in parents) or (c == "US" and not etats)): st["lieu", "ecarte : region nommee, non controlable"] += 1; return None
    if etats:
        cand = [z for z in cand if z["admin1code"] in etats]
        if not cand: st["lieu", "ecarte : etat incoherent"] += 1; return None
        v = max(cand, key=lambda z: z["population"])
    elif max(PETITES[unidecode(n).lower()], key=lambda z: z["population"])["countrycode"] != c: st["lieu", "ecarte : homonyme plus connu dans un autre pays"] += 1; return None
    elif c == "US" and v["population"] < 100000: st["lieu", "ecarte : petite ville americaine sans etat"] += 1; return None
    if re.search(r"\bcapital\b", tout) or any(x["h"] == t and x["r"] not in ("P17", "P131", "P30", "P27", "P361", "P1376", "P706", "P206", "in2") for x in P.d["labels"]): st["lieu", "ecarte : la page dit autre chose de la valeur"] += 1; return None
    Q = [z for z in VILLES[c] if z["name"] not in tout and unidecode(z["name"]) == z["name"] and v["population"] / 5 <= z["population"] <= max(v["population"] * 5, 80000)
         and (not (parents or c == "GB") or z["admin1code"] == v["admin1code"]) and not z["name"].startswith("City of") and len(NOMV[z["name"].lower()]) == 1 and z["name"] not in AMBIGU and not re.search(r"\d|(?:Circoscrizione|Circoiscrizione|Sector|District|Borough|zefendi|sehir)", z["name"])]
    if c == "US" and not etats: Q = [z for z in Q if _km(z, v) <= 400]
    if len(Q) < 3: st["lieu", "ecarte : pas de ville comparable"] += 1; return None
    z = rng(P.d["id"], "P").choice(sorted(sorted(Q, key=lambda z: _km(z, v))[:4], key=lambda z: z["geonameid"]))
    return dict(P=z["name"], pays=c, zone=PAYS[c]["continentcode"], popP=z["population"], popn=v["population"], n=n, cle="lieu")


METIER = {"P175": "musique", "P86": "musique", "P676": "musique", "P50": "livre", "P57": "ecran", "P58": "ecran"}; VIVIER = {}
MOTS = {"musique": r"\b(album|song|single|band|songs|albums)\b", "livre": r"\b(novel|book|novels|books|author|writer|poem|play|stories)\b", "ecran": r"\b(film|films|movie|television|directed)\b"}


def mediane(P):
    y = sorted(int(z) for z in ANNEE.findall(" ".join(" ".join(x) for x in P.sents))); return y[len(y) // 2] if y else None


def vivier(docs):
    """personnes reelles du corpus : (nom, genre, metier) -> annee et pays de leurs pages ; une personne connue sous deux metiers est ecartee"""
    m = collections.defaultdict(set); info = {}
    for d in docs:
        P = Page(d); a = mediane(P)
        for l in d["labels"]:
            if l["r"] in METIER and P.t[l["t"]] == "PER":
                n = P.noms[l["t"]]
                if re.fullmatch(r"[^\W\d_][\w.'’-]+(?: [\w.'’-]+){1,2}", n) and genre_nom(n):
                    m[n].add(METIER[l["r"]]); info.setdefault(n, (a, pays_de(P, l["t"]) or pays_page(P, l["h"]), d["id"]))
            elif l["r"] in ("P161", "P162", "P170", "P6", "P35") and P.t[l["t"]] == "PER": m[P.noms[l["t"]]].add("autre")
    for n, x in m.items():
        if len(x) == 1 and "autre" not in x and n in info: VIVIER.setdefault((next(iter(x)), genre_nom(n)), []).append((n, *info[n]))


def personne(P, r, h, t):
    n = P.noms[t]; w = n.split(); met = METIER.get(r); tout = " ".join(" ".join(y) for y in P.sents) + " " + P.d["title"]
    if not met or not 2 <= len(w) <= 3 or P.t[h] != "MISC" or not re.search(MOTS[met], tout): return None
    g = genre_nom(n); a = mediane(P); c = pays_de(P, t) or pays_page(P, h)
    if not g or not a: st["personne", "ecarte : genre ou epoque inconnus"] += 1; return None
    Q = [q for q in VIVIER[met, g] if q[3] != P.d["id"] and q[1] and abs(q[1] - a) <= 15 and not any(x in tout for x in q[0].split() if len(x) > 3) and n not in q[0]]
    Q = [q for q in Q if q[2] == c and c] if len([q for q in Q if q[2] == c and c]) >= 5 else Q
    if len(Q) < 5: st["personne", "ecarte : pas de personne comparable"] += 1; return None
    q = rng(P.d["id"], "P").choice(sorted(Q)); x = q[0].split()
    return dict(P=q[0], Pq=(" ".join(x[:-1]), x[-1]), pays=c, zone="musique" if met == "musique" else "recit", metier=met, n=n, cle="personne" + g, epoque=a)


def date(P, r, h, t):
    if len(P.formes[t]) > 1: st["date", "ecarte : date ecrite sous plusieurs formes"] += 1; return None
    n = P.noms[t]; y = ANNEE.findall(n); T = " ".join(" ".join(x) for x in P.sents) + " " + P.d["title"]
    if len(y) != 1 or T.count(y[0]) != len(P.V[t]): st["date", "ecarte : annee absente ou repetee"] += 1; return None
    if re.search(r"\baged?\b|\bages? of|years? old|-year|anniversary|centenary|century", T): st["date", "ecarte : age ou anniversaire dans la page"] += 1; return None
    a = int(y[0]); autres = {int(z) for z in ANNEE.findall(T)} - {a}; R = rng(P.d["id"], "P"); pas = [-3, -2, -1, 1, 2, 3]; R.shuffle(pas)
    for p in pas:
        lo, hi = min(a, a + p), max(a, a + p)
        if a + p <= 2020 and not any(lo <= z <= hi for z in autres): break
    else: st["date", "ecarte : pas d'annee voisine libre"] += 1; return None
    s = -R.randint(100, 160); mi = -R.randint(20, 40)
    for _ in range(200):                                  # aucune valeur fausse ne coincide avec une autre annee de la page, decalee ou non
        ctx = autres | {z + s // 2 for z in autres}
        if not {a, a + mi, a + s, a + p} & ctx: break
        s = -R.randint(100, 160); mi = -R.randint(20, 40)
    else: st["date", "ecarte : pas d'annee fausse libre"] += 1; return None
    if a < 1700: return None
    return dict(P=n.replace(y[0], str(a + p)), S=n.replace(y[0], str(a + s)), M=n.replace(y[0], str(a + mi)), dP=p, dM=mi, dS=s, annee=a, pays=pays_page(P, h), n=n, cle="date")


def fuite(P, h, i, x):
    """nom court (moins de quatre lettres) ou prenom d'usage du vrai sujet encore visible"""
    formes = list(P.formes[h]); t = re.sub(r"\s*\(.*", "", P.d["title"])
    if P.t[h] == "PER" and t.split()[-1:] == i["head"].split()[-1:]: formes.append(t)
    for f in formes:
        for w in re.findall(r"[^\W\d_]+", f):
            if len(w) >= 2 and w[0].isupper() and w not in OUTILS and not reste([w], i["fhead"]) and w not in i["fhead"].split() and (len(w) < 4 or f == t) and re.search(rf"(?<!\w){re.escape(w)}(?!\w)", x): return True
    N = re.escape(i["fhead"]); dern = re.escape(i["fhead"].split()[-1]) if P.t[h] == "PER" else N; y = x.split(" ¶ ")[1]
    if re.search(rf"(?:known(?: professionally| simply| commonly| also)? (?:simply )?as|stylized as|n[ée]e|called|titled|nom de guerre|ring name|named|or|as|and|formerly|,|\() ?[\"']?{N}[\"']?", y.split(". ")[0][len(i["fhead"]):]) or re.search(rf"(?:known|born|n[ée]e|nom de guerre)(?: \w+){{0,3}} (?:{N}|{dern})\b", y[len(i["fhead"]):]) or re.search(rf"{N} (?:or|and) {N}|{N} {N}", x): return True
    if P.t[h] == "PER":
        p, n = i["fhead"].split()[0], i["fhead"].split()[-1]; anciens = {q for k in range(len(P.V)) if k != h for q in P.formes[k]}
        for m in re.finditer(rf"(?<![.\w] )(?<!¶ )\b([A-Z][\w'’-]+|[A-Z]\.) {re.escape(n)}\b", x):
            if m[1] != p and m[1] not in PREFIXES and f"{m[1]} {i['head'].split()[-1]}" not in anciens: return True
    return False


PREFIXES = set("The In As For After Before When While President Dr Sir Lord Mr Mrs Although Since At By On With From Later Today Governor General Captain Senator Professor Prince King Queen Major Colonel Bishop Dame Lady Judge Justice Minister Under During Despite However Because Although If Like That This Then".split())


EXCLUS = json.load(open(HERE + "/exclus_lecture.json"))


def main():
    docs = []
    for sp in ("train", "dev", "test"):
        for k, d in enumerate(json.load(open(f"{CORPORA}/redocred/{sp}_revised.json"))): d["id"] = f"{sp}:{k}"; docs.append(d)
    for sp in ("train", "test"):                          # deuxieme source : DWIE (depeches de Deutsche Welle), lieux seulement
        for k, d in enumerate(json.load(open(f"{CORPORA}/dwie_conv/{sp}_revised.json"))):
            d["id"] = "dwie:" + d["dwie_id"]; d["labels"] = [dict(l, r={"in0": "P17", "based_in0": "P17", "citizen_of": "P27", "in1": "P361", "based_in1": "P361"}.get(l["r"], l["r"])) for l in d["labels"]]; docs.append(d)
    pris = set(json.load(open(HERE + "/earlier_documents.json"))); titres = {d["title"] for d in docs if d["id"] in pris}
    C = collections.defaultdict(list); charge_reels(docs); faits = set()
    for d in docs:
        if d["id"] in pris or d["title"] in titres: continue
        st["pages neuves"] += 1; P = Page(d); vus = set()
        for fam, r, h, t in candidats(P, None):
            if vus or fam not in FAMILLES: continue           # un seul fait par page, lieux d'abord
            i = {"lieu": lieu, "personne": personne, "date": date}[fam](P, r, h, t)
            if not i: continue
            hn = P.noms[h]; ty = P.t[h]; R = rng(d["id"], "sujet")
            if f"{d['id']}|{r}" in EXCLUS: st[fam, "ecarte a la lecture"] += 1; continue
            if (hn, r) in faits: st[fam, "ecarte : fait deja pris sur une autre page"] += 1; continue
            if ty == "PER":
                c = pays_page(P, h); g = genre_page(P, hn)
                if c not in GROUPE or not g or len(hn.split()) < 2: st[fam, "ecarte : nom de sujet non assortissable"] += 1; continue
                q = nom_personne(c, g, R)
                if not q or i["P"].split()[-1] == q[1]: continue
                i.update(fhead=" ".join(q), fq=q)
            else: i.update(fhead=fict(ty, hn, R))
            i["head"] = hn
            if not i["fhead"]: continue
            fs = f_personne(hn, i["fq"]) if "fq" in i else f_const(i["fhead"])
            ti, x = P.rendu({h: fs})
            if fuite(P, h, i, ti + " ¶ " + x): st[fam, "ecarte : nom court ou autre prenom du sujet encore visible"] += 1; continue
            if reste(P.formes[h], ti + " " + x): st[fam, "ecarte : un mot du vrai nom reste dans la page"] += 1; continue
            fv = f_personne(i["n"], i["Pq"]) if fam == "personne" else f_const(i["P"])
            ti, x = P.rendu({h: fs, t: fv})
            if reste(P.formes[t], ti + " " + x) and fam != "date": st[fam, "ecarte : un mot de la valeur d'origine reste dans la page"] += 1; continue
            i.update(doc=d["id"], fam=fam, rel=r, h=h, t=t, head=hn, type_h=ty); C[fam].append((i, P)); vus.add(fam); faits.add((hn, r)); st[fam, "candidats", i["doc"][:4] == "dwie", i.get("zone")] += 1
    # croisement : S d'une page = P d'une autre page, d'une autre region
    R = rng("plafond"); R.shuffle(C["date"]); vu = collections.Counter(); g = []
    for i, P in C["date"]:
        vu[i["rel"]] += 1
        if vu[i["rel"]] <= PLAFOND[i["rel"]]: g.append((i, P))
    C["date"] = g
    for fam in ("lieu", "personne"):
        R = rng("croise", fam); L = C[fam][:]; R.shuffle(L); garde = []; reste_ = collections.defaultdict(list)
        for i, P in L: reste_[i["cle"] + ("|dwie" if i["doc"].startswith("dwie") else ""), i["zone"]].append((i, P))
        for cle in sorted({k[0] for k in reste_}):
            while True:
                Z = sorted([k for k in reste_ if k[0] == cle and reste_[k]], key=lambda k: (-len(reste_[k]), k))
                if len(Z) < 2: break
                a, Pa = reste_[Z[0]].pop(); q = R.choice(Z[1:]) if len(Z) > 2 else Z[1]; b, Pb = reste_[q].pop()
                ta, tb = (" ".join(" ".join(y) for y in X.sents) for X in (Pa, Pb))
                if b["P"].split()[-1] in ta or a["P"].split()[-1] in tb: continue
                for u, v in ((a, b), (b, a)): u.update(S=v["P"], Sq=v.get("Pq"), zoneS=v["zone"], paysS=v["pays"], jumeau=v["doc"])
                garde += [(a, Pa), (b, Pb)]; st[fam, "croises"] += 2
        for u, _ in garde: u["noyau"] = True
        # extension : pages restantes ; S = valeur P d'une page du noyau, meme source, autre continent, la moins reprise d'abord
        repris = collections.Counter(); noy = [u for u, _ in garde]
        for k in sorted(reste_):
            for i, P in reste_[k]:
                tx = " ".join(" ".join(y) for y in P.sents); src = i["doc"].startswith("dwie")
                Q = [u for u in noy if u["zone"] != i["zone"] and u["doc"].startswith("dwie") == src and u["cle"] == i["cle"] and u["P"].split()[-1] not in tx]
                if not Q: st[fam, "ecarte : pas de valeur lointaine"] += 1; continue
                R.shuffle(Q); v = min(Q, key=lambda u: repris[u["P"]]); repris[v["P"]] += 1
                i.update(S=v["P"], zoneS=v["zone"], paysS=v["pays"], noyau=False); garde.append((i, P)); st[fam, "extension"] += 1
        C[fam] = garde
    pages, items, docp = [], [], collections.Counter()
    for fam in ("lieu", "personne", "date"):
        for i, P in C[fam]:
            if fam == "date": i.update({k: detok(i[k]) for k in "PMS"})
            d = P.d; h, t = i["h"], i["t"]; fs = f_personne(i["head"], i["fq"]) if "fq" in i else f_const(i["fhead"])
            val = {"n": None, "P": f_personne(i["n"], i["Pq"]) if fam == "personne" else f_const(i["P"]), "S": f_personne(i["n"], i["Sq"]) if fam == "personne" else f_const(i["S"])}
            if fam == "date": val["M"] = f_const(i["M"])
            NIV = "nPMS" if fam == "date" else "nPS"
            cle_ = "W" if i["doc"].startswith("dwie") else fam[0].upper(); iid = f"{cle_}{docp[cle_]:04d}"; docp[cle_] += 1; i["source"] = "DWIE" if cle_ == "W" else "Re-DocRED"; i["item"] = iid
            # tout invente
            R = rng(d["id"], "tout"); V = {}; noms = {}; gap = i["dS"] // 2 if fam == "date" else 0
            for k in range(len(P.V)):
                if k == t: continue
                ty = P.t[k]
                if ty in ("TIME", "NUM"):
                    if fam == "date" and ty == "TIME": V[k] = lambda s: ANNEE.sub(lambda m: str(int(m[0]) + gap), s)
                    elif ty == "TIME": V[k] = lambda s: s
                    continue
                n = fict(ty, P.noms[k], R); noms[k] = n
                if ty == "PER": V[k] = f_personne(P.noms[k], n.split())
                elif ty == "LOC" and any(g in DEMO or g.lower() in ("american", "british") for g in P.formes[k]): V[k] = lambda s, n=n: adjective(n, s.endswith("s") and s not in DEMO) if s in DEMO or s.rstrip("s") in DEMO else n
                else: V[k] = f_const(n)
            i["vhead"] = noms.get(h)
            if not i["vhead"]: continue
            gent = {}
            def purge(s):
                for g in sorted(DEMO, key=len, reverse=True):
                    if re.search(rf"\b{g}s?\b", s): s = re.sub(rf"\b{g}(s?)\b", lambda m: gent.setdefault(g, adjective(fict("LOC", "x", R), False)) + m[1], s)
                return s
            for s, base in (("R", {}), ("F", {h: fs}), ("V", V)):
                for v in NIV:
                    M = dict(base)
                    if v != "n": M[t] = val[v]
                    ti, x = P.rendu(M)
                    if s == "V": ti, x = ARTICLE(purge(ti)), ARTICLE(purge(x))
                    pages.append(dict(pid=f"{iid}|{s}{v}", title=ti, text=x))
            H = {"R": detok(i["head"]), "F": i["fhead"], "V": i["vhead"]}; n = detok(i["n"])
            i["rhead"] = H["R"]
            i["enonces"] = {f"{s}{v}": PHR[i["rel"]].format(h=H[s], t={"n": n, "P": i["P"], "S": i["S"], "M": i.get("M")}[v]) for s in "RFV" for v in NIV}
            i["mots"] = len(pages[-1]["text"].split()); items.append({k: v for k, v in i.items() if k not in ("Pq", "Sq", "fq")})
    # controles
    T = {p["pid"]: p for p in pages}; bad = set()
    for i in items:
        for s in "RFV":
            for v in "nPS":
                p = T[f"{i['item']}|{s}{v}"]; w = {"n": detok(i["n"]), "P": i["P"], "S": i["S"]}
                pres = w[v].split()[-1] in p["text"]; hs = {"R": detok(i["head"]), "F": i["fhead"], "V": i["vhead"]}[s]
                if not pres: bad.add((i["item"], "valeur absente " + s + v))
                if hs not in p["text"]: bad.add((i["item"], "sujet absent " + s + v))
    ko = {b[0] for b in bad}; st["ecartes au controle final"] = len(ko)
    items = [i for i in items if i["item"] not in ko and i.get("jumeau") not in {j["doc"] for j in items if j["item"] in ko}]; ok = {i["item"] for i in items}; pages = [p for p in pages if p["pid"].split("|")[0] in ok]
    json.dump(items, open(OUT + "/items_raw.json", "w"), ensure_ascii=False, indent=0); open(OUT + "/pages_raw.jsonl", "w").write("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pages))
    for k, v in sorted(st.items(), key=str): print(k, v)
    print(sorted(bad)[:12]); print(len(items), collections.Counter((i["fam"], i["rel"]) for i in items)); print(collections.Counter(i.get("zone") for i in items))


main()
