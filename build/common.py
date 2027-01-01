"""Small helpers shared by the construction scripts: invented names, replacement of spans in tokenized pages."""
import collections, hashlib, json, os, random, re, unicodedata

M1 = ["Glass", "Winter", "Paper", "Silver", "Hollow", "Amber", "Quiet", "Northern", "Crimson", "Salt"]


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def adjective(name, plural):
    """Gentile fictif : Norlandia -> Norlandian(s) ; Varthel -> Varthelian(s)."""
    if name.endswith("ia") or name.endswith("a"):
        adj = name + "n"
    elif name.endswith("e"):
        adj = name[:-1] + "ian"
    else:
        adj = name + "ian"
    return adj + ("s" if plural else "")


def apply_repl(sents, repl):
    """repl : liste de [phrase, debut, fin, nom], empans disjoints par construction."""
    out = [list(s) for s in sents]
    by = collections.defaultdict(list)
    for sid, a, b, name in repl:
        by[sid].append((a, b, name))
    for sid, lst in by.items():
        last_a = None
        for a, b, name in sorted(lst, reverse=True):
            assert last_a is None or b <= last_a, "empans chevauchants"
            out[sid][a:b] = name.split(); last_a = a
    return out


def doc_text(sents):
    return " ".join(" ".join(s) for s in sents)


A = ["Mir", "Tob", "El", "Od", "Len", "Var", "Kes", "Bran", "Hal", "Ren", "Ost", "Alm", "Dor", "Fen", "Yar", "Ulm", "Sav", "Ned", "Pir", "Jor"]


B = ["a", "ias", "sa", "ile", "na", "ek", "on", "ik", "el", "ora", "in", "us"]


L1 = ["Halv", "Renk", "Brann", "March", "Okaf", "Velt", "Dross", "Kiel", "Morv", "Tarn", "Quill", "Brev", "Stenn", "Lod", "Harc", "Ysk"]


L2 = ["orsen", "nick", "etti", "or", "ane", "en", "mark", "ovic", "well", "ari", "by", "ac", "ou", "strom"]


P1 = ["Varth", "Quess", "Alm", "Ostr", "Norl", "Kess", "Brev", "Dunm", "Felg", "Hald", "Ister", "Jorv", "Lym", "Morv", "Pell", "Rav", "Skar", "Tolv", "Ulv", "Wend"]


P2 = ["olm", "ant", "era", "avia", "andia", "el", "ik", "ora", "ane", "holt", "mere", "ford", "grad", "ia", "ton", "stad"]


ORG = ["Group", "Institute", "Company", "Society", "Union", "Works", "Press", "Council"]


M2 = ["Orchard", "Ledger", "Harbour", "Latch", "Meridian", "Lantern", "Causeway", "Almanac", "Vesper", "Tide"]


def fict(typ, surface, rng):
    """Nom fictif plausible pour le type ; None si la valeur ne peut pas etre changee (date ou nombre sans chiffre)."""
    if typ == "PER":
        return f"{rng.choice(A)}{rng.choice(B)} {rng.choice(L1)}{rng.choice(L2)}"
    if typ == "LOC":
        return f"{rng.choice(P1)}{rng.choice(P2)}"
    if typ == "ORG":
        return f"{rng.choice(P1)}{rng.choice(P2)} {rng.choice(ORG)}"
    if typ == "MISC":
        return f"The {rng.choice(M1)} {rng.choice(M2)}" if len(surface.split()) >= 2 else f"{rng.choice(P1)}{rng.choice(P2)}"
    shift = rng.choice([-1, 1]) * rng.randint(7, 60)
    def num(m):
        s = m.group(0)
        if len(s) == 4 and 1000 <= int(s) <= 2100:
            return str(int(s) + shift)
        new = s
        for _ in range(20):
            new = str(rng.randint(1, 9)) + "".join(str(rng.randint(0, 9)) for _ in s[1:])
            if new != s and (len(s) > 2 or int(new) <= 28):
                break
        return new
    out = re.sub(r"\d+", num, surface)
    out = re.sub(r"\b(" + "|".join(MONTHS) + r")\b", lambda m: rng.choice([x for x in MONTHS if x != m.group(0)]), out)
    return out if out != surface else None
