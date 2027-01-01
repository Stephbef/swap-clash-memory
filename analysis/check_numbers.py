"""Every decimal number and every interval in the text must exist in paper_numbers.json or in exploratory_numbers.json (or in the short list of values from earlier experiments and settings)."""
import json, re, sys
N = [json.load(open("analysis/paper_numbers.json")), json.load(open("analysis/exploratory_numbers.json")), json.load(open("human_check/human_check.json"))]; V, I = set(), set()
def walk(x):
    if isinstance(x, dict): [walk(v) for v in x.values()]
    elif isinstance(x, list):
        if len(x) == 3 and all(isinstance(v, float) for v in x): I.add((round(x[1], 1) + 0.0, round(x[2], 1) + 0.0)); I.add((float(round(x[1])), float(round(x[2]))))
        [walk(v) for v in x]
    elif isinstance(x, (int, float)): V.add(abs(round(float(x), 1)))
walk(N)
EARLIER = {"2.3 [1.4,3.1]", "28.9 [26.5,31.4]", "23.8 [21.8,25.9]", "13.7 [11.4,15.9]", "11.7 [9.4,14.1]", "55.5", "68.5"}
ev = {re.split(r" ", e)[0] for e in EARLIER}; ei = {tuple(map(float, e.split("[")[1][:-1].split(","))) for e in EARLIER if "[" in e}; SETTINGS = {"3.5", "3.8", "3.1", "4.1", "4.5", "4.7", "2.5", "2.7", "5.20", "1.5", "0.4", "7.1"}
bad = 0
for f in ("paper/main.tex", "paper/appendix.tex"):
    t = open(f).read(); t = re.sub(r"(?m)(?<!\\)%.*$", "", t); t = re.sub(r"\\(?:label|ref|cite\w*|input|includegraphics|setlength|hspace|rule|vspace|begin|end|definecolor)(?:\[[^\]]*\])*(?:\{[^{}]*\})*", " ", t); t = re.sub(r"p\{[\d.]+cm\}", " ", t); t = t.replace("$-$", "-").replace("$", "")
    for a, b in re.findall(r"\\ci\{([^{}]*)\}\{([^{}]*)\}", t):
        k = (float(a), float(b))
        if k not in I and k not in ei: bad += 1; print(f, "INTERVAL not found:", k)
    u = re.sub(r"\\ci\{[^{}]*\}\{[^{}]*\}", " ", t)
    for m in re.finditer(r"(?<![\w.])-?(\d+\.\d+)(?![\w.]*\d)", u):
        if round(float(m[1]), 1) not in V and m[1] not in ev and m[1] not in SETTINGS: bad += 1; print(f, "VALUE not found:", m[0], "|", u[max(0, m.start() - 60):m.end() + 30].replace("\n", " "))
print("numbers checked, problems:", bad)
