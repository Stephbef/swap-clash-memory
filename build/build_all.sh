#!/usr/bin/env bash
# Rebuilds every page and question from the source corpora, and checks them against the SHA-256 values of the frozen plans.
# usage: build_all.sh CORPORA_FOLDER OUTPUT_FOLDER
set -eu; B="$(cd "$(dirname "$0")" && pwd)"; export CORPORA="$(cd "${1:-corpora}" && pwd)"; O="${2:-out}"; mkdir -p "$O"; O="$(cd "$O" && pwd)"; export OUT="$O/round1" PYTHONDONTWRITEBYTECODE=1
[ -f "$CORPORA/dwie_conv/train_revised.json" ] || python3 "$B/dwie_to_docred.py" "$CORPORA/dwie" "$CORPORA/dwie_conv" > /dev/null
python3 "$B/build_pages_round1.py" > "$O/round1.log"; python3 "$B/build_questions_round1.py"
python3 "$B/build_round2.py" "$O/round1" "$O/round2" > "$O/round2.log"
cd "$O"; sha256sum -c "$B/frozen.sha256"
