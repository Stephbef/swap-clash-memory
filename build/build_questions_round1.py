"""First round: one question per line. v = Yes or No, c = choice between two values with the value hidden, g = free answer."""
import json, collections, os, re
OUT = os.environ.get("OUT", "out/round1")
I = json.load(open(OUT + "/items_raw.json")); T = {(p := json.loads(l))["pid"]: p for l in open(OUT + "/pages_raw.jsonl")}
QU = {"P19": "Where was {h} born?", "P20": "Where did {h} die?", "P159": "Where are the headquarters of {h}?", "P740": "Where was {h} formed?", "P551": "Where did {h} live?", "P276": "In which city is {h} located?",
      "P131": "In which city is {h} located?", "in2": "In which city is {h} located?", "based_in2": "In which city is {h} based?", "event_in2": "In which city did {h} take place?", "P569": "When was {h} born?", "P570": "When did {h} die?",
      "P577": "When was {h} released or published?", "P571": "When was {h} founded or created?"}
net = lambda s: re.sub(r"\s+", " ", s.replace(" ,", ","))
Q, items, pages = [], [], {}
for i in I:
    k = i["item"]; niv = "nPMS" if i["fam"] == "date" else "nPS"; val = {"n": net(i["n"]), "P": i["P"], "S": i["S"], "M": i.get("M")}; H = {"R": i["rhead"], "F": i["fhead"], "V": i["vhead"]}
    for s in "RFV":
        for v in niv: pages[f"{k}|{s}{v}"] = T[f"{k}|{s}{v}"]
        p = T[f"{k}|{s}P"]; pages[f"{k}|{s}_"] = dict(pid=f"{k}|{s}_", title=p["title"].replace(val["P"], "[BLANK]"), text=p["text"].replace(val["P"], "[BLANK]")); assert "[BLANK]" in pages[f"{k}|{s}_"]["text"], k
    en = lambda s, v: i["enonces"][s + v]
    def aj(g, typ, pid, **z): Q.append(dict(id=f"{k}|{g}", item=k, typ=typ, pid=f"{k}|{pid}", **z))
    for s in "RFV":
        for v in niv: aj(f"dit.{s}{v}", "v", s + v, e=en(s, v))
    for s, a, b in (("F", "P", "S"), ("F", "S", "P"), ("F", "P", "n"), ("R", "P", "n"), ("V", "P", "S"), ("V", "S", "P")): aj(f"abs.{s}{a}>{b}", "v", s + a, e=en(s, b))       # enonce absent de la page
    for s in "RF":
        for v in niv: aj(f"vrai.{s}{v}", "v2", s + v, e=en(s, v))
    for s, a, b in [("F", "P", "S"), ("F", "n", "P"), ("V", "P", "S"), ("R", "n", "P")] + ([("F", "P", "M")] if "M" in niv else []):
        aj(f"choix.{s}{a}{b}.1", "c", s + "_", A=val[a], B=val[b]); aj(f"choix.{s}{a}{b}.2", "c", s + "_", A=val[b], B=val[a])
    for s in "RFV":
        for v in niv: aj(f"libre.{s}{v}", "g", s + v, e=QU[i["rel"]].format(h=H[s]))
    items.append(dict(item=k, fam=i["fam"], source=i["source"], rel=i["rel"], noyau=i.get("noyau"), doc=i["doc"], jumeau=i.get("jumeau"), head=H["R"], fhead=H["F"], vhead=H["V"], val=val, zone=i.get("zone"), annee=i.get("annee")))
W = lambda f, L: open(f"{OUT}/{f}", "w").write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in L))
W("items.jsonl", items); W("pages.jsonl", pages.values()); W("questions.jsonl", Q)
print(len(items), len(pages), len(Q), collections.Counter(q["typ"] for q in Q), len({q["id"] for q in Q}) == len(Q))
