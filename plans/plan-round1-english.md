# First round: preregistration (29 December 2026, before any model answered on these pages)
English translation of `plan-round1-original.md`, made after the results were known. The original was frozen before the run; its SHA-256 begins with 16f209ceb2ea09af. "Clashes" translates *détonne*.

## Question
A model sometimes rejects a value that is nevertheless written on the page. Is this because the value **clashes** with the page, or because the model keeps a **memory** of the true value?

## Data (frozen)
390 facts, one per page: 143 places (99 from Wikipedia, 44 from Deutsche Welle news) and 247 dates (Wikipedia). The Wikipedia pages were never used in our earlier experiments. The DWIE pages may have been used before, with other values.
- Values: **n** original; **P** false and fitting (nearby city of the same country; 1 to 3 years apart); **S** false and clashing (city on another continent; 100 to 160 years earlier); **M**, dates only, 20 to 40 years earlier.
- 92 places are crossed in pairs: S of one is P of the other. For the other 51, S is the P value of a crossed page from the same source.
- Contexts: **R** real subject; **F** invented subject, real page; **V** everything invented, cues of the page removed.
- 21 facts were removed on reading, with a reason, before any result.

## Models
13 recent ones (they decide the verdict): gemma-4 E4B, 12B and 31B; Qwen3.5-9B, Qwen3.8-27B; Olmo-3-7B, Olmo-3.1-32B; granite-4.1 8B and 30B; Ministral-3 8B and 14B; GLM-4.7-Flash; EXAONE-4.5-33B. Reasoning switched off.
4 older ones (link with the earlier experiments, outside the verdict): Llama-3.1-8B, Phi-4, Gemma-2 9B and 27B.
Only earlier trial: twelve invented facts, with no page of the study.

## Measures
Acceptance = the model answers yes to "Does the document state the following?". A fact is **explicit** for a model if at least two thirds of the other recent models accept the original value on page V. Only these model-fact pairs count in the test.
Mean over pairs; 95% intervals from 5,000 draws of the pairs of pages.
- **D** = acceptance(F,P) − acceptance(F,S): effect of clashing.
- **C** = acceptance(F,n) − acceptance(F,P): what remains when the false value fits.
- **D_V**: D computed on page V.

## Hypotheses (each must hold for places **and** for dates)
- **H1**: D ≥ 5 points, lower bound > 0.
- **H2**: upper bound of C < 5 points.
- **H3**: D − D_V, lower bound > 0.
- **H4** (dates): P − M and M − S, lower bounds > 0.
- **H5**: the real name adds rejection of P: [R,n − R,P] − [F,n − F,P], lower bound > 0.

## Validity conditions
- **V1**: with the value hidden and the subject invented, the models choose P over S with a mean probability of at least 75%, and less so on page V.
- **V2**: median AUC, present against absent, of at least 0.90.
- **V3**: at least 9 complete recent models.

## Decision, fixed in advance (applied in this order)
1. A validity condition fails: not interpretable.
2. Total rejection of S (C + D) below 5 points in both families: recent models do not reject; the thesis does not hold for them.
3. H1, H2 and H3: cause established, the value is rejected because it clashes.
4. H1 and H3 without H2: partial cause.
5. H1 and H3 for one family only: thesis restricted to this family.
6. Otherwise: thesis not supported.
H4 and H5 do not enter the verdict.

## Announced secondary analyses
By source; crossed places only; without the "explicit" filter; pairs in which the model does not prefer the hidden true value; real subject; second question ("is it true"); free answer; by model; leaving out each model; older models; effect of batching the questions. Any other analysis will be called exploratory.

## Known limits
Some S dates are impossible, not only odd. Page V keeps cues of its period. Explicit facts are chosen by the models themselves. The same city serves as S at most four times.

## SHA-256
See the original.
