# Human check of the fit

Two unpaid volunteers, not authors, judged 60 pages with an invented subject and the value hidden (Appendix B of the paper).

- `answers.csv`: one line per page; `fitting` or `clashing` names the value that the reader chose.
- `human_check.json`: the numbers quoted in the paper.
- Recompute with:
  `python3 human_check.py ITEMS.jsonl ANSWERS_FOLDER out.json`; `recompute.sh` does this.

Instructions on the page: "In each page one value is hidden. Choose the value that fits the rest of the page best. Both proposed values are false and the subject's name is invented, so memory cannot help: use only the page. You can change an answer. It takes about forty minutes."

Added for the second reader: "Both values are false, so do not look for the true one. Choose the one that fits the text better, even if you are not sure. Click 'I cannot choose' only if both fit equally well."
