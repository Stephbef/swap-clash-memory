# Swapped values, clash, and memory

Code, frozen plans, questions, and model answers for an anonymous submission. The paper asks whether language models reject a value that was swapped into a document because they remember the original fact, or because the new value clashes with the page.

## Recompute the numbers of the paper

```
pip install numpy scipy matplotlib
bash recompute.sh
```

This takes a few minutes on a laptop, without a GPU. It recomputes every number from the raw answers, compares the result with the stored values (`analysis/*.json`), writes the tables, and runs the confirmatory tests of the second plan.

## Contents

| Folder | Content |
|---|---|
| `plans/` | The two preregistered plans: original text, whose SHA-256 is quoted in the paper, and English translation |
| `build/` | Construction of every page and question from the source corpora |
| `run/` | Programs that asked the questions, and the scoring rules |
| `data/` | Facts, questions, and all model answers (see `data/README.md`) |
| `human_check/` | Answers of two people who judged which value fits 60 pages |
| `analysis/` | Numbers, tables, and figure of the paper; `stated_contradictions.json` holds the marks of Section 4 |

## Rebuild the pages

We do not redistribute the passages. `build/build_all.sh CORPORA OUT` rebuilds them and checks the result against the SHA-256 values of the frozen plans. `CORPORA` must contain:

| Path | Source |
|---|---|
| `redocred/{train,dev,test}_revised.json` | Re-DocRED (Tan et al., 2022) |
| `dwie/DW_*.json` | DWIE with downloaded content (Zaporojets et al., 2021) |
| `COIECD/dataset/nq-dev.json` | repository of Yuan et al. (2024) |
| `context-aware-decoding/eval/nqswap_example_input/nqswap_2_-1.jsonl` | repository of Shi et al. (2024) |
| `ConFiQA-QA.json` | ConFiQA (Bi et al., 2025) |

Package versions used: geonamescache 3.0.2, gender-guesser 0.4.0, Unidecode 1.4.0, Faker 40.83.0, countryinfo 1.1.0.

## Ask the models again

`run/round1/e2_run.py` and `run/round2/e3_run.py` read the pages and questions built above and the list of models in `models.json` (local folders of the public checkpoints). They need PyTorch 2.7.1, Transformers 5.20.2, and a GPU with 80 GB of memory for the larger models.

```
python run/round2/e3_run.py --modeles G4-4 --liste run/round2/models.json --data OUT/round2 --res RESULTS
```

The files named in the plans by their SHA-256 are kept exactly as they were run, so their comments are in the original language.

## Notes

The swapped and invented statements are false. They serve only to test models. An AI assistant was used to write this code, as the paper states. A license will be added with the public version.
