#!/usr/bin/env bash
# Recomputes every number of the paper from the raw answers and compares it with the stored values (Python 3, numpy, scipy; about a minute).
set -eu; cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1; W="${1:-work}"; mkdir -p "$W/tables"; cp -r data "$W/"; find "$W/data" -name '*.gz' -exec gunzip -f {} +; D="$W/data"
python3 analysis/paper_numbers.py $D/round1/items $D/round1/answers $D/round2/items $D/round2/answers run/round2 $W/paper_numbers.json
cmp $W/paper_numbers.json analysis/paper_numbers.json && echo "main numbers: identical"
python3 analysis/exploratory_numbers.py $D/round1/items $D/round1/answers $D/round2/items $D/round2/answers run/round2 $D/earlier/items.jsonl $W/exploratory_numbers.json
cmp $W/exploratory_numbers.json analysis/exploratory_numbers.json && echo "exploratory numbers: identical"
python3 human_check/human_check.py $D/round1/items/items.jsonl $D/round1/answers $W/human_check.json > /dev/null
cmp $W/human_check.json human_check/human_check.json && echo "human check: identical"
python3 analysis/make_tables.py analysis/paper_numbers.json $W/tables analysis/exploratory_numbers.json
# The confirmatory tests, with the program written for the second plan
python3 - "$D" <<'P'
import json, sys
for r in ("round1", "round2"):
    for m, s in json.load(open(f"{sys.argv[1]}/{r}/model_status.json", encoding="utf-8")).items(): json.dump(s, open(f"{sys.argv[1]}/{r}/answers/etat_{m}.json", "w"))
P
python3 run/round2/e3_tests.py $D/round2/answers $D/round1/answers $D/round2/items > $W/confirmatory_tests.txt && echo "confirmatory tests: $W/confirmatory_tests.txt"
