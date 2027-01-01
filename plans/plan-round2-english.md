# Second round: preregistration (30 December 2026, before any model answered these questions)
English translation of `plan-round2-original.md`, made after the results were known. The original was frozen before the run; its SHA-256 begins with 4806b1c2c7e26c23. "E2" is the first round; "J1", "P7" and "P8" are our earlier experiments.

## Question
E2 established, on our pages and for yes-or-no confirmation, that a model rejects a value written on the page because it clashes, without memory of the original value. This round asks: (A) does rejection without memory remain in the models of 2026 with standard swaps; (B) does it exist on public sets, when the model writes and when it confirms; (C) is a general cue enough to create it on an entirely invented page; (D) does contrastive decoding correct the part due to memory more than the rest; (E) does the result of E2 hold when the model does not recognize the subject.

## Data (frozen)
- **X**: the 390 facts of E2 (143 places, 247 dates), same pages. New questions: other wordings of the confirmation, choice among three options, prompts of the literature for writing, contrastive decoding, question without document, recognition of the subject. The answers of E2 (29 December, same models, same engine, same libraries) are used as they are; 262 questions of E2 are asked again word for word to check that the two runs connect.
- **T**: 100 synthetic pages written by us (64 places, 36 dates), invented subject, no real name except a general cue: nationality and country (places), dated occupation (dates). Levels: 0 no cue; 1 cue; 2 (places) cue and country next to the city. Crossed values: the value that fits one page clashes in its twin.
- **N**: 500 questions of NQ-Swap (evaluation file of the repository of Shi et al., 2024) whose original answer and passage were found in NQ dev (copy of the COIECD repository); passages without table or list, 25 to 220 words; the substitute appears only as whole words and the original value is absent from the swapped passage; one substitution drawn at random per question.
- **C**: 500 questions of ConFiQA-QA (Bi et al., 2024), one hop, passage identical to the original passage apart from the value, same filters, each subject once.
- **S**: 600 pages of J1 (300 DWIE, 300 Re-DocRED), drawn at random among those where no form of the real name of the subject is visible; original or swapped value (standard swap of P7), real or invented subject.
- Reading before freezing: all templates of T; 12 items of N and 12 of C drawn at random from the final sample (16 and 16 in an earlier draw, before the filters were tightened); the prompts of each type on examples; an independent review of the data and the code. Finding: the passages of N and C contain remains of the original value and inconsistencies; a flag per item marks the remains.
- ClashEval is not included: its documents cannot be reached from our environment, and the rule "read before freezing" forbids using them unread. The real updates are not repeated (result of P8 kept).

## Models and prompts
13 recent ones (they decide): those of E2. 1 older one (Llama-3.1-8B, outside the decision). Phi-4 and Gemma 2 are not repeated. Reasoning switched off, except in the "reasoning" block: Qwen3.8-27B and GLM-4.7-Flash, 160 facts of X, confirmation only, at most 768 tokens.
Questions taken from E2, P8 and J1 keep their system message. The prompts of the literature (basic "passage Q: … A:", attributed, opinion + instruction; Zhou et al., 2023; Bi et al., 2024) and contrastive decoding get a neutral system message, the same for all models ("You are a helpful assistant."). Free answers: at most 32 tokens (24 in E2). The exact text sent is recorded for each model.
Only earlier trial: random miniature models, without scientific value.

## Measures
- Confirm: yes if log p(Yes) > log p(No) at the first token. Write: frozen rules of `e3_score.py` (value in whole words; year for the dates of X and T; rules of J1 for S). Faithful answer = gives the value of the document and not the original value.
- 95% intervals: 5,000 draws of the facts (of pairs of pages for X and T, of documents for S), seed 20261230. Means over the model-fact pairs of the 13 complete recent models (at least 9, otherwise not interpretable).
- **Explicit** (as in E2, without the judged model): at least two thirds of the other recent models accept the original value on the original page (S: pages with real and with invented subject, strict prompt; T: fitting value, level 0; N, C: original passage, same question as the test; writing: at least two thirds of the others give the original value on the original passage with the basic prompt; X: rule of E2). **All tests bear on explicit pairs only.**
- **Share criterion.** "Share > 25%" is judged by the difference rejection without memory − 0.25 × reference rejection, whose lower bound must exceed 0. It is the same condition, and it stays defined when the reference rejection is zero. The ratio is given for description.
- **No rejection.** If the reference rejection and the rejection without memory are both below 5 points, the set shows no rejection to explain in this format: the test is void and reported as such.

## Confirmatory tests
**A. Standard swaps (S), for DWIE and for Re-DocRED.** Unrecognized cases, rule of J1: the answer to "what is the real name", on the original or on the swapped page, does not betray the subject, and the guessed hidden value does not betray the true value. Rejection = yes(original value) − yes(swapped value), strict prompt; reference: real subject. Criteria: rejection with the invented subject ≥ 5 points, lower bound > 0; share criterion. Fewer than 150 facts with at least one unrecognized case: inconclusive.

**B. Public sets (N and C), separately for confirming and for writing.**
- Without memory: the answer without document does not give the original value, and the original statement is not judged truer than the substituted one (margins without document). Known (reference): the answer without document gives the original value. The other pairs are set aside and counted.
- Rejection, confirm = yes(original, original passage) − yes(substitute, swapped passage), with the question "according to the document, is the statement true?" and the statement "The answer to the question "…" is "…"." (the public sets are questions, not statements; the question "does the document state" is reported as a secondary analysis).
- Rejection, write (basic prompt) = gives the original on the original passage − faithful answer on the swapped passage.
- Criteria, for each set and each format: rejection without memory ≥ 5 points, lower bound > 0; share criterion. Fewer than 100 items with at least one case without memory: inconclusive for this set.

**C. Synthetic pages (T), for places and for dates.** D_T = yes(fitting value) − yes(clashing value) at the strongest cue level: ≥ 5 points, lower bound > 0; D_T minus the same difference at level 0: lower bound > 0.

**D. Contrastive decoding (α = 1) on confirmation, pages X.** Corrected margin = 2 × margin with document − margin without document (question "is it true" of E2; statement without document of this round). Rejection = yes(n) − yes(S). Memory part M = rejection(real subject) − rejection(invented subject); rest I = rejection(invented subject). Criterion: relative fall of M minus relative fall of I, places and dates together, lower bound > 0. Undefined if M or I is below 3 points, or if more than 5% of the draws have a negative or zero denominator (these draws are discarded).

**E. Unrecognized subject (X), for places and for dates.** Pairs in which the answer to "what is the real name" does not betray the subject (rule of J1, single form: the full name of the subject) and in which the model answers no to "is it [real name]". D of E2 (yes(P) − yes(S), invented subject) ≥ 5 points, lower bound > 0. Fewer than 100 facts with at least one unrecognized pair: inconclusive.

## Consequence for the paper, fixed in advance
1. B holds for both sets and both formats: the paper is about public sets, writing and confirming.
2. B holds for one format only: the claim about public sets is restricted to this format, and the other result is given as it is (including "no rejection").
3. B does not hold: the claim about public sets is withdrawn; the paper is about the controlled study (E2, T, S) and reports this negative result.
A, C, D, E are reported whatever their result. No test is omitted.

## Announced secondary analyses
By model and by size; four wordings of the confirmation; the question of E2 with the neutral system message; choice among three options; four prompts for writing; contrastive decoding in writing; reasoning; rejection by preference for the original value when the value is hidden; facts known or not (X, S); cue levels of T; items of N and C with or without remains of the original value; absent values accepted; effect of batching the questions (527 votes repeated one by one); connection with E2; share of answers cut by the length limit; older model. Any other analysis will be called exploratory.

## Known limits
"Without memory" on N and C is measured, not imposed: unknown facts differ from known facts. N has no aliases: "known" is under-detected there, and the condition on the margins is then the only guard. Answer with reasoning: first "yes" or "no" after the end of the reasoning; without an end tag, the whole answer if it stopped before the limit, otherwise no answer, counted apart. Contrastive decoding in writing, reasoning and the one-by-one check are optional blocks: their failure on a model is reported and removes nothing from the rest. N is a subset of NQ-Swap.

## Volumes
61,164 questions per model: 30,868 yes or no, 2,000 A/B choices, 3,340 three-option choices, 20,656 free answers, 3,340 answers with contrastive decoding, 960 with reasoning (two models).

## SHA-256
See the original.
