# Questions and model answers

- `round1/` (390 facts), `round2/` (four sets), `earlier/` (items of an earlier experiment, needed for one check).
- `items/items.jsonl`: one fact per line. `val.n` original value, `val.P` false value that fits, `val.S` false value that clashes, `val.M` intermediate date; `head` real name, `fhead` invented name; `fam`: `lieu` (place) or `date`. In round 2, `bloc`: X main set, T synthetic pages, N NQ-Swap, C ConFiQA, S type-based swaps.
- `items/questions.jsonl.gz`: the exact questions. `pid` names the page: first letter R (real subject), F (invented), V (no cues); second letter the value on the page.
- `answers/rep_MODEL.jsonl.gz`: `a` and `b` are the log-probabilities of Yes and No (or of the options); `t` is a written answer. `seul_MODEL.jsonl.gz`: questions repeated one by one. `rs_MODEL.jsonl.gz`: answers with reasoning.
- `model_status.json`: chat template, library versions, number of answers, running time.

The passages are not included, because we do not redistribute texts from the corpora and benchmarks. Questions and answers can contain short strings from them.

The swapped and invented statements are false. They must not be used as facts about the people and places that they name.
